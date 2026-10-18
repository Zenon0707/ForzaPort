using System.IO.Compression;
using System.Numerics;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;
public static class FeedbackPass {
static Bundle Read(Stream f){var b=new Bundle();b.Load(f);return b;}
static Bundle Entry(ZipArchiveEntry e){using var ms=new MemoryStream();using(var f=e.Open())f.CopyTo(ms);ms.Position=0;return Read(ms);}
static IEnumerable<ShaderParameter> P(MaterialBlob m)=>m.Bundle?.Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters)??Enumerable.Empty<ShaderParameter>();
static string Shader(MaterialBlob m)=>m.Bundle?.Blobs.OfType<MaterialResourceBlob>().FirstOrDefault()?.Path.Replace('/','\\').ToLowerInvariant()??"";
public static void Build(string sourceZip,string nativeZip,string root,string output){
 if(Directory.Exists(output))throw new IOException("Output exists");Directory.CreateDirectory(output);using var source=ZipFile.OpenRead(sourceZip);using var native=ZipFile.OpenRead(nativeZip);var bulbs=new Dictionary<int,MaterialBlob>();foreach(var e in native.Entries.Where(e=>e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase)))foreach(var mat in Entry(e).Blobs.OfType<MaterialBlob>())foreach(var p in P(mat).Where(p=>p.NameHash==0x493073A0))if(p.Value is int value)bulbs.TryAdd(value,mat);
 var rows=new List<object>();foreach(var e in source.Entries.Where(e=>e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase))){var rel=e.FullName.Replace('\\',Path.DirectorySeparatorChar).Replace('/',Path.DirectorySeparatorChar);var path=Path.Combine(root,rel);if(!File.Exists(path))continue;Bundle b;using(var f=File.OpenRead(path))b=Read(f);bool changed=false;var src=Entry(e);var smats=src.Blobs.OfType<MaterialBlob>().ToDictionary(MaterialBindings.Id);
 foreach(var m in b.Blobs.OfType<MeshBlob>())if(m.BucketOrder==254&&(rel.Contains("windows",StringComparison.OrdinalIgnoreCase)||rel.Contains("interior",StringComparison.OrdinalIgnoreCase))){m.BucketOrder=0;changed=true;rows.Add(new{model=rel,action="native render order0 replaces source254"});}
 bool tail=rel.Contains("taillightL_a",StringComparison.OrdinalIgnoreCase)||rel.Contains("taillightR_a",StringComparison.OrdinalIgnoreCase);
 if(tail)for(int i=0;i<b.Blobs.Count;i++)if(b.Blobs[i] is MaterialBlob mat){short id=MaterialBindings.Id(mat);var state=P(smats[id]).FirstOrDefault(p=>p.NameHash==0x10B89985)?.Value as int?;int? destination=state switch{1=>0,69=>32,_=>null};if(destination.HasValue){var m=MaterialBindings.CloneWithId(bulbs[destination.Value],id);foreach(var p in P(m).Where(p=>p.NameHash==0x1925D9BF||p.NameHash==0x9BCED46E))p.Value=new Vector4(.57758f,.00151764f,0,1);b.Blobs[i]=m;changed=true;rows.Add(new{model=rel,material=id,action="rear brake/running roles corrected; secondary experiment removed",state=destination.Value});}}
 if(rel.Contains("headlightL_a",StringComparison.OrdinalIgnoreCase)||rel.Contains("headlightR_a",StringComparison.OrdinalIgnoreCase)){
 // Remove the failed secondary-state experiment, preserve confirmed headlamp13.
 foreach(var mat in b.Blobs.OfType<MaterialBlob>())if(Shader(mat).EndsWith("gls_lightbulb.materialbin"))foreach(var ps in mat.Bundle.Blobs.OfType<MaterialShaderParameterBlob>()){var alternate=ps.Parameters.SingleOrDefault(p=>p.NameHash==0x90C4AA7F);if(alternate!=null)alternate.Value=70;}
 var sourceIds=smats.Where(kv=>P(kv.Value).Any(p=>p.NameHash==0x10B89985&&p.Value is int state&&state==15)).Select(kv=>kv.Key).ToArray();if(sourceIds.Length!=1)throw new InvalidDataException("Front DRL light-pipe material ambiguous");short newId=checked((short)b.Blobs.OfType<MaterialBlob>().Count());int state=rel.Contains("headlightL_a",StringComparison.OrdinalIgnoreCase)?21:20;b.Blobs.Add(MaterialBindings.CloneWithId(bulbs[state],newId));int count=0;
 foreach(var original in b.Blobs.OfType<MeshBlob>().Where(m=>m.MaterialId==sourceIds[0]).ToArray()){var wrapper=new Bundle{VersionMajor=1,VersionMinor=0};wrapper.Blobs.Add(original);using var stream=new MemoryStream();wrapper.SerializeConverted(stream);stream.Position=0;var clone=Read(stream).Blobs.OfType<MeshBlob>().Single();clone.MaterialId=newId;clone.MaterialGroups=new(){new short[]{newId}};clone.NameSuffix="indicator";clone.IsOpaque=false;clone.IsTransparent=true;clone.BucketOrder=1;b.Blobs.Add(clone);count++;}
 foreach(var header in b.Blobs.OfType<ModelBlob>()){header.MeshCount=checked((ushort)b.Blobs.OfType<MeshBlob>().Count());header.MaterialCount=checked((ushort)b.Blobs.OfType<MaterialBlob>().Count());}changed=true;rows.Add(new{model=rel,action="dedicated native indicator draws on existing light-pipe geometry",state,draws=count,limitation="Shared geometry/depth/blending needs runtime test; no source mask conversion"});
 }
 if(rel.Contains("controlarm",StringComparison.OrdinalIgnoreCase)){
 var nativeEntry=native.Entries.Single(n=>n.FullName.Replace('\\','/').EndsWith('/'+Path.GetFileName(rel),StringComparison.OrdinalIgnoreCase));var nativeModel=Entry(nativeEntry);StockWheelPreview.RemapSkeleton(src,b,nativeModel.Blobs.OfType<SkeletonBlob>().Single());changed=true;rows.Add(new{model=rel,action="restore native LOCAL arm skeleton and source root0 mesh bindings"});
 }
 if(changed){MaterialBindings.Validate(b);var dest=Path.Combine(output,rel);Directory.CreateDirectory(Path.GetDirectoryName(dest));using(var f=File.Create(dest))b.SerializeConverted(f);using(var f=File.OpenRead(dest))MaterialBindings.Validate(Read(f));}
 }
 File.WriteAllText(Path.Combine(output,"report.json"),JsonSerializer.Serialize(new{status="staged_experimental",changes=rows},new JsonSerializerOptions{WriteIndented=true}));
}}
