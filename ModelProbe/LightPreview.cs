using System.IO.Compression;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
public static class LightPreview {
static Bundle Read(Stream f){var b=new Bundle();b.Load(f);return b;}
static string Shader(MaterialBlob m)=>m.Bundle?.Blobs.OfType<MaterialResourceBlob>().FirstOrDefault()?.Path??"";
static IEnumerable<ShaderParameter> Params(MaterialBlob m)=>m.Bundle?.Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters)??Enumerable.Empty<ShaderParameter>();
public static void Build(string sourceZip,string nativeZip,string currentRoot,string output){
if(Directory.Exists(output))throw new IOException("Output exists");Directory.CreateDirectory(output);using var source=ZipFile.OpenRead(sourceZip);using var native=ZipFile.OpenRead(nativeZip);var bulbs=new Dictionary<int,MaterialBlob>();MaterialBlob lens=null;
foreach(var e in native.Entries.Where(e=>e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase))){using var f=e.Open();using var ms=new MemoryStream();f.CopyTo(ms);ms.Position=0;foreach(var mat in Read(ms).Blobs.OfType<MaterialBlob>()){
 if(Shader(mat).EndsWith("gls_lightbulb.materialbin",StringComparison.OrdinalIgnoreCase)){var state=Params(mat).SingleOrDefault(p=>p.NameHash==0x493073A0);if(state?.Value is int i)bulbs.TryAdd(i,mat);}
 if(Shader(mat).EndsWith("gls_clear.materialbin",StringComparison.OrdinalIgnoreCase))lens??=mat;
}}
if(lens==null)throw new InvalidDataException("Native lens absent");var decisions=new List<object>();
foreach(var e in source.Entries.Where(e=>e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase))){string rel=e.FullName.Replace('\\',Path.DirectorySeparatorChar).Replace('/',Path.DirectorySeparatorChar);string path=Path.Combine(currentRoot,rel);if(!File.Exists(path))continue;using var sf=e.Open();using var sm=new MemoryStream();sf.CopyTo(sm);sm.Position=0;var original=Read(sm);Bundle target;using(var f=File.OpenRead(path))target=Read(f);var originals=original.Blobs.OfType<MaterialBlob>().ToDictionary(MaterialBindings.Id);int changes=0;
for(int i=0;i<target.Blobs.Count;i++)if(target.Blobs[i] is MaterialBlob current){int id=MaterialBindings.Id(current);var mat=originals[checked((short)id)];string shader=Shader(mat).Replace('/','\\');MaterialBlob replacement=null;int? srcState=null;int? dstState=null;
if(shader.Contains("\\lamp\\emitter",StringComparison.OrdinalIgnoreCase)){
 var state=Params(mat).SingleOrDefault(p=>p.NameHash==0x10B89985);if(state?.Value is int value){srcState=value;int mapped=value switch{15=>37,71=>37,70=>32,69=>0,_=>value};if(e.FullName.Contains("wingMirror",StringComparison.OrdinalIgnoreCase)){decisions.Add(new{model=rel,material=id,status="mirror_multifunction_state_unresolved"});continue;}if(bulbs.TryGetValue(mapped,out var template)){replacement=MaterialBindings.CloneWithId(template,checked((short)id));dstState=mapped;var colour=Params(mat).FirstOrDefault(p=>p.NameHash==0x1D6AA640);if(value!=69&&colour!=null)foreach(var p in Params(replacement).Where(p=>p.NameHash==0x1925D9BF||p.NameHash==0x9BCED46E))if(p.Type==colour.Type)p.Value=colour.Value;}}
}else if(shader.Contains("\\glass\\",StringComparison.OrdinalIgnoreCase)&&e.FullName.Contains("Lights",StringComparison.OrdinalIgnoreCase)){
 replacement=MaterialBindings.CloneWithId(lens,checked((short)id));var colour=Params(mat).FirstOrDefault(p=>p.NameHash==0x1925D9BF);var nativeColour=Params(replacement).FirstOrDefault(p=>p.NameHash==0x1925D9BF);if(colour!=null&&nativeColour!=null&&colour.Type==nativeColour.Type)nativeColour.Value=colour.Value;
}
if(replacement!=null){target.Blobs[i]=replacement;changes++;decisions.Add(new{model=rel,material=id,sourceShader=shader,srcState,dstState,status="native_material_approximation",sourceTextures="not translated; native template textures retained"});}
else if(shader.Contains("\\lamp\\emitter",StringComparison.OrdinalIgnoreCase))decisions.Add(new{model=rel,material=id,sourceShader=shader,srcState,dstState,status="unsupported_lamp_state_retains_preview_fallback"});
}
if(changes>0){MaterialBindings.Validate(target);var dest=Path.Combine(output,rel);Directory.CreateDirectory(Path.GetDirectoryName(dest));using(var f=File.Create(dest))target.SerializeConverted(f);using(var f=File.OpenRead(dest))MaterialBindings.Validate(Read(f));}
}
File.WriteAllText(Path.Combine(output,"report.json"),JsonSerializer.Serialize(new{scope="Native lamp approximation v2: clear lens template, low-beam state for main projectors, state69 brake candidate retains native red; front turn signal multiplexing unresolved; runtime tests required",decisions},new JsonSerializerOptions{WriteIndented=true}));
}
public static void FrontRecovery(string nativeZip,string previousRoot,string output){
 if(Directory.Exists(output))throw new IOException("Output exists");Directory.CreateDirectory(output);MaterialBlob template=null;using(var z=ZipFile.OpenRead(nativeZip))foreach(var e in z.Entries.Where(e=>e.FullName.Contains("headlightLBulbs_a.modelbin",StringComparison.OrdinalIgnoreCase))){using var ms=new MemoryStream();using(var f=e.Open())f.CopyTo(ms);ms.Position=0;template=Read(ms).Blobs.OfType<MaterialBlob>().Single(m=>Params(m).Any(p=>p.NameHash==0x493073A0&&p.Value is int value&&value==13));}
 if(template==null)throw new InvalidDataException("Native headlamp state13 template absent");var report=new List<object>();
 foreach(var name in new[]{"headlightL_a.modelbin","headlightR_a.modelbin"}){var files=Directory.GetFiles(previousRoot,name,SearchOption.AllDirectories);if(files.Length!=1)throw new InvalidDataException("Previous headlamp missing/ambiguous");Bundle b;using(var f=File.OpenRead(files[0]))b=Read(f);int changed=0;
 for(int i=0;i<b.Blobs.Count;i++)if(b.Blobs[i] is MaterialBlob m&&Shader(m).EndsWith("gls_lightbulb.materialbin",StringComparison.OrdinalIgnoreCase)){var replacement=MaterialBindings.CloneWithId(template,MaterialBindings.Id(m));foreach(var target in Params(replacement).Where(p=>p.NameHash==0x1925D9BF||p.NameHash==0x9BCED46E)){var old=Params(m).SingleOrDefault(p=>p.NameHash==target.NameHash);if(old!=null&&old.Type==target.Type)target.Value=old.Value;}b.Blobs[i]=replacement;changed++;}
 if(changed!=2)throw new InvalidDataException("Expected DRL and projector materials");MaterialBindings.Validate(b);var rel=Path.GetRelativePath(previousRoot,files[0]);var dest=Path.Combine(output,rel);Directory.CreateDirectory(Path.GetDirectoryName(dest));using(var f=File.Create(dest))b.SerializeConverted(f);report.Add(new{model=rel,changed,state=13});}
 File.WriteAllText(Path.Combine(output,"front-report.json"),JsonSerializer.Serialize(new{scope="Recover prior headlight model; both emitters use previously responsive native state13; approximate shared toggle, no independent high beam or indicator conversion",models=report},new JsonSerializerOptions{WriteIndented=true}));
}
}


