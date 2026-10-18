using System.IO.Compression;
using System.Numerics;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;
public static class VisualRefinement {
public static Bundle Read(Stream f){var b=new Bundle();b.Load(f);return b;}
public static Bundle Entry(ZipArchive z,string name){var e=z.Entries.Single(e=>e.FullName.Equals(name,StringComparison.OrdinalIgnoreCase));using var ms=new MemoryStream();using(var f=e.Open())f.CopyTo(ms);ms.Position=0;return Read(ms);}
public static void Dds(string zip,string name,string output){using var z=ZipFile.OpenRead(zip);var b=Entry(z,name);var t=b.Blobs.OfType<TextureContentBlob>().Single();var h=t.Metadatas.OfType<TextureContentHeaderMetadata>().Single();h.ParseWithBlobVersion(t.VersionMajor,t.VersionMinor);var p=h.PCHeader??throw new InvalidDataException("PC texture required");if(p.Transcoding!=0)throw new InvalidDataException("Transcoded texture");var mip=p.Slices.Single().Mips[0];uint fmt=(int)p.Slices[0].Encoding switch{3=>80,5=>83,9=>98,_=>throw new InvalidDataException("DDS format")};using var f=File.Create(output);using var w=new BinaryWriter(f);w.Write(0x20534444u);w.Write(124u);w.Write(0x81007u);w.Write(p.Height);w.Write(p.Width);w.Write(mip.BlobSize);w.Write(0u);w.Write(1u);for(int i=0;i<11;i++)w.Write(0u);w.Write(32u);w.Write(4u);w.Write(0x30315844u);for(int i=0;i<5;i++)w.Write(0u);w.Write(0x1000u);for(int i=0;i<4;i++)w.Write(0u);w.Write(fmt);w.Write(3u);w.Write(0u);w.Write(1u);w.Write(0u);w.Write(t.Data,(int)mip.BlobOffset,(int)mip.BlobSize);}
public static void Meshes(string model,string output){using var f=File.OpenRead(model);var b=Read(f);var rows=new List<object>();var vbs=b.Blobs.OfType<VertexBufferBlob>().ToDictionary(v=>(int)v.Metadatas.OfType<IdentifierMetadata>().Single().Id);var ibs=b.Blobs.OfType<IndexBufferBlob>().ToDictionary(v=>(int)v.Metadatas.OfType<IdentifierMetadata>().Single().Id);var layouts=b.Blobs.OfType<VertexLayoutBlob>().ToDictionary(v=>(int)v.Metadatas.OfType<IdentifierMetadata>().Single().Id);
foreach(var m in b.Blobs.OfType<MeshBlob>().Where(x=>x.IsNotShadow&&(x.LODFlags&3)!=0)){
 var layout=layouts[m.VertexLayoutIndex];var elements=new List<(string,int,int,int)>();var cursors=new Dictionary<int,int>();foreach(var e in layout.Elements){int fmt=(int)e.Format;int bytes=fmt switch{2=>16,6=>12,10 or 13 or 16=>8,24 or 28 or 34 or 35 or 37 or 41 or 42=>4,49 or 54 or 57=>2,_=>throw new InvalidDataException("Vertex format "+fmt)};int at=e.AlignedByteOffset<0?cursors.GetValueOrDefault(e.InputSlot):e.AlignedByteOffset;cursors[e.InputSlot]=at+bytes;elements.Add((layout.SemanticNames[e.SemanticNameIndex]+e.SemanticIndex,e.InputSlot,at,fmt));}
 var inds=ibs[m.IndexBufferIndex].Header.GetRawData();var verts=new List<object>();for(int j=0;j<m.IndexCount;j++){int size=m.Is32BitIndices?4:2;int at=m.IndexBufferOffset+(m.IndexBufferDrawOffset+j)*size;int ix=(size==4?(int)BitConverter.ToUInt32(inds,at):BitConverter.ToUInt16(inds,at))+m.IndexedVertexOffset;var attrs=new Dictionary<string,float[]>();foreach(var e in elements.Where(e=>e.Item1.StartsWith("POSITION")||e.Item1.StartsWith("TEXCOORD")||e.Item1.StartsWith("NORMAL")||e.Item1.StartsWith("TANGENT"))){var u=m.VertexBuffers.Single(v=>v.InputSlot==e.Item2);var data=vbs[u.Index].Header.GetRawData();int o=(int)u.Offset+ix*(int)u.Stride+e.Item3;int count=e.Item4 switch{2=>4,6=>3,10 or 13 or 37=>4,_=>2};float[] vals=new float[count];for(int k=0;k<count;k++)vals[k]=e.Item4 switch{2 or 6 or 16=>BitConverter.ToSingle(data,o+k*4),10 or 34=>(float)BitConverter.UInt16BitsToHalf(BitConverter.ToUInt16(data,o+k*2)),13 or 35=>BitConverter.ToUInt16(data,o+k*2)/65535f,37=>Math.Max(-1f,BitConverter.ToInt16(data,o+k*2)/32767f),_=>throw new InvalidDataException("Attribute format "+e.Item4)};if(e.Item1.StartsWith("POSITION")&&u.Stride==8){float D(int k)=>Math.Max(-1f,BitConverter.ToInt16(data,o+k*2)/32767f);vals=new[]{D(0)*m.PositionScale.X+m.PositionTranslate.X,D(1)*m.PositionScale.Y+m.PositionTranslate.Y,D(2)*m.PositionScale.Z+m.PositionTranslate.Z};}
 attrs[e.Item1]=vals;}verts.Add(attrs);}rows.Add(new{material=m.MaterialId,m.NameSuffix,vertices=verts});}
File.WriteAllText(output,JsonSerializer.Serialize(rows));}

static IEnumerable<ShaderParameter> Params(MaterialBlob m)=>m.Bundle.Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters);
static string Shader(MaterialBlob m)=>m.Bundle.Blobs.OfType<MaterialResourceBlob>().Single().Path.Replace('/','\\').ToLowerInvariant();
static Bundle FileRead(string p){using var f=File.OpenRead(p);return Read(f);}
static void Save(Bundle b,string path){MaterialBindings.Validate(b);Directory.CreateDirectory(Path.GetDirectoryName(path));using(var f=new FileStream(path,FileMode.CreateNew))b.SerializeConverted(f);MaterialBindings.Validate(FileRead(path));}
static MeshBlob CloneMesh(MeshBlob m){var w=new Bundle{VersionMajor=1,VersionMinor=0};w.Blobs.Add(m);using var ms=new MemoryStream();w.SerializeConverted(ms);ms.Position=0;return Read(ms).Blobs.OfType<MeshBlob>().Single();}
public static void Build(string sourceZip,string nativeZip,string libraryZip,string gtrZip,string root,string output){
 if(Directory.Exists(output))throw new IOException("Output exists; use a new stage directory");Directory.CreateDirectory(output);
 using var source=ZipFile.OpenRead(sourceZip);using var native=ZipFile.OpenRead(nativeZip);using var library=ZipFile.OpenRead(libraryZip);using var gtr=ZipFile.OpenRead(gtrZip);
 var template=Entry(native,"scene/Exterior/BumperF/bumperFBadge_a.modelbin").Blobs.OfType<MaterialBlob>().First();
 var digital=Entry(gtr,"scene/interior/Gauges/gaugeCluster_a.modelbin").Blobs.OfType<MaterialBlob>().First(m=>Shader(m).EndsWith("\\digitalgauge.materialbin"));
 var report=new List<object>();var requests=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);
 string Texture(string path){string key=path.Replace('/','\\').ToLowerInvariant();string name=key.Split('\\').Last();requests[key]=name;return @"game:\media\cars\zz_registrationprobe_95\textures\imported\"+name;}
 foreach(var e in source.Entries.Where(e=>e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase))){string rel=e.FullName.Replace('/',Path.DirectorySeparatorChar);string current=Path.Combine(root,"prototype_yaris",rel);if(!File.Exists(current))continue;var src=Entry(source,e.FullName);Bundle badge=null;
 foreach(var sm in src.Blobs.OfType<MaterialBlob>()){
  string sh=Shader(sm);var diff=Params(sm).FirstOrDefault(p=>p.NameHash==0x85E937A9)?.Value as TextureParameter;
  if(!sh.Contains("\\badge\\")||diff==null||!diff.Path.Split('\\').Last().StartsWith("gr_",StringComparison.OrdinalIgnoreCase))continue;
  badge??=FileRead(current);short id=MaterialBindings.Id(sm);var recipe=Entry(library,"badges/toy_badge_003.materialbin");var replacement=MaterialBindings.CloneWithId(template,id);
  replacement.Bundle.Blobs.OfType<MaterialResourceBlob>().Single().Path=@"game:\media\cars\_library\materials\badges\toy_badge_003.materialbin";
  replacement.Bundle.Blobs.RemoveAll(b=>b is MaterialShaderParameterBlob);replacement.Bundle.Blobs.Add(recipe.Blobs.OfType<MaterialShaderParameterBlob>().Single());
  var normal=Params(sm).FirstOrDefault(p=>p.NameHash==0xF9E8078D)?.Value as TextureParameter;
  var alpha=Params(sm).FirstOrDefault(p=>p.NameHash==0x698CA64F)?.Value as TextureParameter;
  foreach(var p in Params(replacement))if(p.Value is TextureParameter t){if(p.NameHash==0x6DD98CD9)t.Path=Texture(diff.Path);if(p.NameHash==0x8C658791&&normal!=null)t.Path=Texture(normal.Path);if((p.NameHash==0x220CAD2C||p.NameHash==0x7E4A41E1||p.NameHash==0x7FDA2F1B)&&alpha!=null)t.Path=Texture(alpha.Path);}
  int at=badge.Blobs.FindIndex(b=>b is MaterialBlob m&&MaterialBindings.Id(m)==id);if(at<0)throw new InvalidDataException("Missing badge material");badge.Blobs[at]=replacement;report.Add(new{group="badges",model=rel,material=id,source=diff.Path,action="native textured badge recipe with converted source GR diffuse/normal/alpha"});
 }
 if(badge!=null)Save(badge,Path.Combine(output,"badges","prototype_yaris",rel));
 if(rel.Contains("headlightL_a",StringComparison.OrdinalIgnoreCase)||rel.Contains("headlightR_a",StringComparison.OrdinalIgnoreCase)){
  var b=FileRead(current);var sm=src.Blobs.OfType<MaterialBlob>().Single(m=>Params(m).Any(p=>p.NameHash==0x10B89985&&p.Value is int x&&x==15));short stripId=MaterialBindings.Id(sm);
  var indicator=b.Blobs.OfType<MaterialBlob>().Single(m=>Params(m).Any(p=>p.NameHash==0x493073A0&&p.Value is int x&&(x==20||x==21)));short iid=MaterialBindings.Id(indicator);int removed=b.Blobs.RemoveAll(x=>x is MeshBlob m&&m.MaterialId==iid);
  var originals=b.Blobs.OfType<MeshBlob>().Where(m=>m.MaterialId==stripId&&m.IsNotShadow).ToArray();if(originals.Length==0||removed==0)throw new InvalidDataException("Indicator correction needs confirmed previous stage");
  foreach(var m in originals){var c=CloneMesh(m);c.MaterialId=iid;c.MaterialIds=new short[]{-1,iid,-1,-1};c.MaterialGroups=new(){new short[]{iid}};c.IsOpaque=false;c.IsTransparent=true;c.IsShadow=false;c.IsNotShadow=true;c.BucketOrder=1;b.Blobs.Add(c);}
  foreach(var h in b.Blobs.OfType<ModelBlob>()){h.MeshCount=checked((ushort)b.Blobs.OfType<MeshBlob>().Count());h.MaterialCount=checked((ushort)b.Blobs.OfType<MaterialBlob>().Count());}
  Save(b,Path.Combine(output,"indicators","prototype_yaris",rel));report.Add(new{group="indicators",model=rel,removed,added=originals.Length,sourceStripMaterial=stripId,indicatorMaterial=iid,action="move amber duplicate draws from projector to source outer DRL strip; original lamp draws unchanged"});
 }
 if(rel.Contains("gaugeCluster_a",StringComparison.OrdinalIgnoreCase)){
  var b=FileRead(current);var sm=src.Blobs.OfType<MaterialBlob>().Single(m=>Shader(m).EndsWith("\\digitalscreen.materialbin"));short id=MaterialBindings.Id(sm);int at=b.Blobs.FindIndex(x=>x is MaterialBlob m&&MaterialBindings.Id(m)==id);if(at<0)throw new InvalidDataException("Cluster screen absent");var old=(MaterialBlob)b.Blobs[at];foreach(var p in Params(old))if(p.Value is TextureParameter t&&(p.NameHash==0x6DD98CD9||p.NameHash==0x4E0D5E89))t.Path=@"game:\media\cars\zz_registrationprobe_95\textures\imported\tft_driver.swatchbin";Save(b,Path.Combine(output,"display","prototype_yaris",rel));b.Blobs[at]=MaterialBindings.CloneWithId(digital,id);Save(b,Path.Combine(output,"display-live","prototype_yaris",rel));report.Add(new{group="display",model=rel,material=id,action="separate source portrait turbo texture; native live gauge alternative staged separately"});
 }
 }
 File.WriteAllText(Path.Combine(output,"texture-requests.json"),JsonSerializer.Serialize(requests,new JsonSerializerOptions{WriteIndented=true}));
 File.WriteAllText(Path.Combine(output,"report.json"),JsonSerializer.Serialize(new{status="staged_not_deployed",changes=report,limitations=new[]{"Runtime validation pending","Badge gloss approximates source packed RMAO","Digital layout is a native-compatible adaptation, not an FH6 UI runtime port","Original animation, glass, suspension and collision experiments remain withheld"}},new JsonSerializerOptions{WriteIndented=true}));
}

public static void ResizeUiBlocks(string zip,string entry,string output,uint width,uint height){
 if(width%4!=0||height%4!=0||width<4||height<4)throw new InvalidDataException("Block dimensions required");
 using var z=ZipFile.OpenRead(zip);var b=Entry(z,entry);var t=b.Blobs.OfType<TextureContentBlob>().Single();var h=t.Metadatas.OfType<TextureContentHeaderMetadata>().Single();h.ParseWithBlobVersion(t.VersionMajor,t.VersionMinor);var p=h.PCHeader??throw new InvalidDataException("PC source required");
 if(p.NumMips!=1||p.Slices.Count!=1||p.Transcoding!=0||(int)p.Slices[0].Encoding!=9||p.Width%4!=0||p.Height%4!=0)throw new InvalidDataException("Only single-mip block-aligned BC7 UI textures are supported");
 var m=p.Slices[0].Mips.Single();int sw=(int)p.Width/4,sh=(int)p.Height/4,dw=(int)width/4,dh=(int)height/4;var data=new byte[checked(dw*dh*16)];
 for(int y=0;y<dh;y++)for(int x=0;x<dw;x++){int sx=Math.Min(sw-1,(int)((x+.5)*sw/dw));int sy=Math.Min(sh-1,(int)((y+.5)*sh/dh));t.Data.AsSpan(checked((int)m.BlobOffset+(sy*sw+sx)*16),16).CopyTo(data.AsSpan((y*dw+x)*16,16));}
 p.Width=width;p.Height=height;m.BlobOffset=0;m.BlobSize=(uint)data.Length;t.Data=data;
 using(var f=new FileStream(output,FileMode.CreateNew))b.SerializeConverted(f);
}
}
