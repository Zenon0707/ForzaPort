using System.IO.Compression;
using System.Numerics;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;
using ForzaTools.Shared;
public static class CorrectionPass {
static int Id(BundleBlob b)=>(int)b.Metadatas.OfType<IdentifierMetadata>().Single().Id;
static string Shader(MaterialBlob m)=>(m.Bundle?.Blobs.OfType<MaterialResourceBlob>().SingleOrDefault()?.Path??"").Replace('/','\\').ToLowerInvariant();
static Bundle Read(string p){using var f=File.OpenRead(p);return VisualRefinement.Read(f);}
static void Save(Bundle b,string p){MaterialBindings.Validate(b);Directory.CreateDirectory(Path.GetDirectoryName(p)!);using(var f=File.Create(p))b.SerializeConverted(f);MaterialBindings.Validate(Read(p));}
static int Uv4(Bundle b){
var buffers=b.Blobs.OfType<VertexBufferBlob>().ToDictionary(Id);var plans=new Dictionary<int,(int stride,int uv)>();var layouts=new List<(VertexLayoutBlob l,int stride,D3D12_INPUT_LAYOUT_DESC uv)>();
foreach(var l in b.Blobs.OfType<VertexLayoutBlob>()){
 if(l.Elements.Any(e=>l.SemanticNames[e.SemanticNameIndex]=="TEXCOORD"&&e.SemanticIndex==4))continue;
 var e0=l.Elements.SingleOrDefault(e=>l.SemanticNames[e.SemanticNameIndex]=="TEXCOORD"&&e.SemanticIndex==0);if(e0==null)continue;
 if((int)e0.Format!=35||e0.InputSlot!=1)throw new InvalidDataException("Unexpected UV format");var cursor=new Dictionary<short,int>();int uv=-1;
 foreach(var e in l.Elements){int sz=(int)e.Format switch{6=>12,10=>8,35=>4,_=>throw new InvalidDataException("Unexpected window attribute")};int at=e.AlignedByteOffset<0?cursor.GetValueOrDefault(e.InputSlot):e.AlignedByteOffset;cursor[e.InputSlot]=at+sz;if(e==e0)uv=at;}
 int stride=-1;foreach(var m in b.Blobs.OfType<MeshBlob>().Where(m=>m.VertexLayoutIndex==Id(l))){var use=m.VertexBuffers.Single(v=>v.InputSlot==1);var h=buffers[use.Index].Header;if(stride<0)stride=h.Stride;if(stride!=h.Stride||use.Stride!=stride||use.Offset%stride!=0)throw new InvalidDataException("Window stream disagreement");var p=(stride,uv);if(plans.TryGetValue(use.Index,out var old)&&old!=p)throw new InvalidDataException("Shared stream disagreement");plans[use.Index]=p;}
 if(stride>0)layouts.Add((l,stride,e0));}
foreach(var pair in plans){var h=buffers[pair.Key].Header;var p=pair.Value;var old=h.GetRawData();int stride=p.stride+4;var data=new byte[h.Length*stride];for(int i=0;i<h.Length;i++){old.AsSpan(i*p.stride,p.stride).CopyTo(data.AsSpan(i*stride));old.AsSpan(i*p.stride+p.uv,4).CopyTo(data.AsSpan(i*stride+p.stride));}h.SetRawData(data,h.Length,(ushort)stride);h.SubElementCount++;foreach(var m in b.Blobs.OfType<MeshBlob>())foreach(var u in m.VertexBuffers.Where(u=>u.Index==pair.Key)){u.Offset=u.Offset/(uint)p.stride*(uint)stride;u.Stride=(uint)stride;}}
foreach(var (l,stride,u) in layouts){l.Elements.Add(new D3D12_INPUT_LAYOUT_DESC{SemanticNameIndex=u.SemanticNameIndex,SemanticIndex=4,InputSlot=1,InputSlotClass=u.InputSlotClass,AlignedByteOffset=stride,Format=u.Format,InstanceDataStepRate=u.InstanceDataStepRate});l.PackedFormats.Add((DXGI_FORMAT)46);}
return plans.Count;
}
public static void Build(string sourceZip,string nativeZip,string car,string emissivePath,string output){
if(Directory.Exists(output))throw new IOException("Stage exists");Directory.CreateDirectory(output);using var src=ZipFile.OpenRead(sourceZip);using var native=ZipFile.OpenRead(nativeZip);var carbon=VisualRefinement.Entry(native,"scene/Exterior/BumperF/bumperF_race.modelbin").Blobs.OfType<MaterialBlob>().Single(m=>Shader(m).EndsWith("carbonfiber_002.materialbin"));var rows=new List<object>();
foreach(var f in Directory.GetFiles(Path.Combine(car,"prototype_yaris"),"*.modelbin",SearchOption.AllDirectories).Where(f=>f.Contains("windows",StringComparison.OrdinalIgnoreCase))){var b=Read(f);int streams=Uv4(b);Save(b,Path.Combine(output,Path.GetRelativePath(car,f)));rows.Add(new{model=Path.GetRelativePath(car,f),action="native TEXCOORD4 stream",streams});}
string gauge="prototype_yaris/scene/Interior/Gauges/gaugeCluster_a.modelbin";var gb=Read(Path.Combine(car,gauge));int screens=0;foreach(var m in gb.Blobs.OfType<MeshBlob>().Where(m=>m.MaterialId==3&&m.IsNotShadow)){m.TexCoordTransforms=Enumerable.Repeat(new Vector4(0,1,0,1),5).ToArray();screens++;}if(screens!=2)throw new InvalidDataException("TFT draws");Save(gb,Path.Combine(output,gauge));
foreach(var e in src.Entries.Where(e=>e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase))){var source=VisualRefinement.Entry(src,e.FullName);var ids=source.Blobs.OfType<MaterialBlob>().Where(m=>Shader(m).Contains("\\carbonfiber\\")).Select(MaterialBindings.Id).ToArray();if(ids.Length==0)continue;string rel="prototype_yaris/"+e.FullName;string p=Path.Combine(car,rel);if(!File.Exists(p))continue;var b=Read(p);foreach(short id in ids){int at=b.Blobs.FindIndex(x=>x is MaterialBlob m&&MaterialBindings.Id(m)==id);if(at<0)throw new InvalidDataException("Carbon missing material");b.Blobs[at]=MaterialBindings.CloneWithId(carbon,id);}Save(b,Path.Combine(output,rel));rows.Add(new{model=rel,action="native carbon weave material",materials=ids});}
var em=Read(emissivePath).Blobs.OfType<MaterialBlob>().Single(m=>Shader(m).EndsWith("emissive_001.materialbin"));foreach(var side in new[]{"L","R"}){string rel=$"prototype_yaris/scene/Exterior/PrimaryLights/headlight{side}_a.modelbin";var b=Read(Path.Combine(car,rel));var mat=MaterialBindings.CloneWithId(em,9);mat.Bundle.Blobs.OfType<MaterialResourceBlob>().Single().Path=@"Game:\Media\cars\_library\materials\basematerials\emissive_001.materialbin";var color=mat.Bundle.Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters).Single(p=>p.NameHash==0x63040D89);color.Value=new Vector4(.7f,.7f,.7f,0);int at=b.Blobs.FindIndex(x=>x is MaterialBlob m&&MaterialBindings.Id(m)==9);b.Blobs[at]=mat;foreach(var m in b.Blobs.OfType<MeshBlob>().Where(m=>m.MaterialId==9&&m.IsNotShadow)){m.IsOpaque=true;m.IsTransparent=false;m.IsShadow=false;m.IsDecal=false;m.BucketOrder=0;}Save(b,Path.Combine(output,rel));}
File.WriteAllText(Path.Combine(output,"report.json"),JsonSerializer.Serialize(new{status="staged_runtime_unproven",tft="Reset source atlas transforms; retain0..420/1280 UV sampling",drl="Native constant emissive white surface; existing amber overlay preserved, runtime blend check needed",changes=rows},new JsonSerializerOptions{WriteIndented=true}));
}
}

