using System.IO.Compression;
using System.Numerics;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;
using ForzaTools.Shared;
public static class WindowMirrorPass {
static int Id(BundleBlob b)=>(int)b.Metadatas.OfType<IdentifierMetadata>().Single().Id;
static string Shader(MaterialBlob m)=>m.Bundle?.Blobs.OfType<MaterialResourceBlob>().FirstOrDefault()?.Path.Replace('/','\\').ToLowerInvariant()??"";
static int AddBitangent(Bundle b){
 var layouts=b.Blobs.OfType<VertexLayoutBlob>().ToDictionary(Id);var buffers=b.Blobs.OfType<VertexBufferBlob>().ToDictionary(Id);var plans=new Dictionary<int,(int stride,int normal,int tangent)>();var changedLayouts=new List<(VertexLayoutBlob,int,D3D12_INPUT_LAYOUT_DESC)>();
 foreach(var l in layouts.Values){var normal=l.Elements.SingleOrDefault(e=>l.SemanticNames[e.SemanticNameIndex]=="NORMAL"&&e.SemanticIndex==0);var tangent=l.Elements.SingleOrDefault(e=>l.SemanticNames[e.SemanticNameIndex]=="TANGENT"&&e.SemanticIndex==1);if(normal==null||tangent==null||l.Elements.Any(e=>l.SemanticNames[e.SemanticNameIndex]=="TANGENT"&&e.SemanticIndex==4))continue;
 if(normal.InputSlot!=1||tangent.InputSlot!=1||(int)normal.Format!=10||(int)tangent.Format!=10)throw new InvalidDataException("Unrecognized tangent basis");
 var offsets=new Dictionary<D3D12_INPUT_LAYOUT_DESC,int>();var cursor=new Dictionary<short,int>();foreach(var e in l.Elements){int size=(int)e.Format switch{6=>12,10=>8,35=>4,_=>throw new InvalidDataException("Unhandled converted layout")};int at=e.AlignedByteOffset<0?cursor.GetValueOrDefault(e.InputSlot):e.AlignedByteOffset;offsets[e]=at;cursor[e.InputSlot]=at+size;}
 int stride=-1;foreach(var m in b.Blobs.OfType<MeshBlob>().Where(m=>m.VertexLayoutIndex==Id(l))){var use=m.VertexBuffers.Single(v=>v.InputSlot==1);var h=buffers[use.Index].Header;if(stride<0)stride=h.Stride;if(stride!=h.Stride||use.Stride!=h.Stride||use.Offset%h.Stride!=0)throw new InvalidDataException("Mixed tangent stream layout");var plan=(stride,offsets[normal],offsets[tangent]);if(plans.TryGetValue(use.Index,out var old)&&old!=plan)throw new InvalidDataException("Shared tangent stream disagreement");plans[use.Index]=plan;}
 if(stride>0)changedLayouts.Add((l,stride,tangent));
 }
 foreach(var pair in plans){var h=buffers[pair.Key].Header;var old=h.GetRawData();var p=pair.Value;if(old.Length!=h.Length*p.stride)throw new InvalidDataException("Tangent stream size mismatch");int ns=p.stride+8;var data=new byte[h.Length*ns];for(int i=0;i<h.Length;i++){old.AsSpan(i*p.stride,p.stride).CopyTo(data.AsSpan(i*ns,p.stride));Vector3 V(int off)=>new((float)BitConverter.UInt16BitsToHalf(BitConverter.ToUInt16(old,i*p.stride+off)),(float)BitConverter.UInt16BitsToHalf(BitConverter.ToUInt16(old,i*p.stride+off+2)),(float)BitConverter.UInt16BitsToHalf(BitConverter.ToUInt16(old,i*p.stride+off+4)));var n=V(p.normal);var t=V(p.tangent);var v=-Vector3.Cross(n,t);float sign=(float)BitConverter.UInt16BitsToHalf(BitConverter.ToUInt16(old,i*p.stride+p.tangent+6));if(sign<0)v=-v;if(v.LengthSquared()>1e-10f)v=Vector3.Normalize(v);if(!float.IsFinite(v.X)||!float.IsFinite(v.Y)||!float.IsFinite(v.Z))throw new InvalidDataException("Nonfinite bitangent");float[] a={v.X,v.Y,v.Z,sign<0?1:-1};for(int k=0;k<4;k++)BitConverter.TryWriteBytes(data.AsSpan(i*ns+p.stride+k*2,2),BitConverter.HalfToUInt16Bits((Half)a[k]));}h.SetRawData(data,h.Length,checked((ushort)ns));h.SubElementCount++;foreach(var m in b.Blobs.OfType<MeshBlob>())foreach(var use in m.VertexBuffers.Where(u=>u.Index==pair.Key)){use.Offset=checked(use.Offset/(uint)p.stride*(uint)ns);use.Stride=(uint)ns;}}
 foreach(var (l,stride,t) in changedLayouts){l.Elements.Add(new D3D12_INPUT_LAYOUT_DESC{SemanticNameIndex=t.SemanticNameIndex,SemanticIndex=4,InputSlot=1,InputSlotClass=t.InputSlotClass,Format=t.Format,AlignedByteOffset=stride,InstanceDataStepRate=t.InstanceDataStepRate});l.PackedFormats.Add((DXGI_FORMAT)9);}
 return plans.Count;
}
public static void Build(string sourceZip,string nativeZip,string root,string output){
 if(Directory.Exists(output))throw new IOException("Output exists");Directory.CreateDirectory(output);using var src=ZipFile.OpenRead(sourceZip);using var native=ZipFile.OpenRead(nativeZip);var templates=new Dictionary<string,MaterialBlob>();
 foreach(var e in native.Entries.Where(e=>e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase))){var b=VisualRefinement.Entry(native,e.FullName);foreach(var m in b.Blobs.OfType<MaterialBlob>())templates.TryAdd(Shader(m),m);}
 MaterialBlob Template(string ending)=>templates.Single(x=>x.Key.EndsWith(ending)).Value;
 var rows=new List<object>();foreach(var e in src.Entries.Where(e=>e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase))){string rel=e.FullName.Replace('/',Path.DirectorySeparatorChar);bool window=rel.Contains("windows",StringComparison.OrdinalIgnoreCase);var source=VisualRefinement.Entry(src,e.FullName);var mirror=source.Blobs.OfType<MaterialBlob>().Where(m=>Shader(m).Contains("\\specialcase\\mirror_")).ToArray();if(!window&&mirror.Length==0)continue;string path=Path.Combine(root,rel);if(!File.Exists(path))continue;Bundle b;using(var f=File.OpenRead(path))b=VisualRefinement.Read(f);var changes=new List<object>();
 foreach(var m in mirror){string role=rel.Contains("wingMirrorL_",StringComparison.OrdinalIgnoreCase)?"left":rel.Contains("wingMirrorR_",StringComparison.OrdinalIgnoreCase)?"right":"center";short id=MaterialBindings.Id(m);int at=b.Blobs.FindIndex(x=>x is MaterialBlob v&&MaterialBindings.Id(v)==id);b.Blobs[at]=MaterialBindings.CloneWithId(Template("\\mirror"+role+".materialbin"),id);foreach(var draw in b.Blobs.OfType<MeshBlob>().Where(x=>x.MaterialId==id)){draw.IsOpaque=true;draw.IsTransparent=false;draw.IsDecal=false;draw.BucketOrder=0;}changes.Add(new{material=id,mirror=role});}
 int streams=AddBitangent(b);if(window)changes.Add(new{nativeMissingAttribute="TANGENT4",rebuiltStreams=streams});MaterialBindings.Validate(b);var dest=Path.Combine(output,rel);Directory.CreateDirectory(Path.GetDirectoryName(dest));using(var f=new FileStream(dest,FileMode.CreateNew))b.SerializeConverted(f);using(var f=File.OpenRead(dest))MaterialBindings.Validate(VisualRefinement.Read(f));rows.Add(new{model=rel,changes});}
 File.WriteAllText(Path.Combine(output,"report.json"),JsonSerializer.Serialize(new{status="staged_runtime_unproven",models=rows},new JsonSerializerOptions{WriteIndented=true}));
}
}

