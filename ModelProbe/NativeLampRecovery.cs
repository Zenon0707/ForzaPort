using System.IO.Compression;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
public static class NativeLampRecovery {
static int? NativeState(object value,string rel)=>value is int state?state switch{15 or 17=>17,0=>0,32=>32,70 when rel.Contains("headlight",StringComparison.OrdinalIgnoreCase)||rel.Contains("taillight",StringComparison.OrdinalIgnoreCase)=>rel.Contains("lightl_",StringComparison.OrdinalIgnoreCase)?21:rel.Contains("lightr_",StringComparison.OrdinalIgnoreCase)?20:null,_=>null}:null;
public static void Test(){
 if(NativeState(70,"headlightL_a.modelbin")!=21||NativeState(70,"taillightR_a.modelbin")!=20)throw new Exception("Indicator side mapping");
 foreach(var path in new[]{"taillightC_a.modelbin","wingMirrorL_a.modelbin","bumperRSidemarkers_a.modelbin"})if(NativeState(70,path)!=null)throw new Exception("Ambiguous indicator accepted");
 foreach(var value in new object[]{1,13,69,71,"17"})if(NativeState(value,"headlightL_a.modelbin")!=null)throw new Exception("Unknown role accepted");
 foreach(var path in new[]{"../escape.modelbin","/escape.modelbin","C:/escape.modelbin","scene\\..\\escape.modelbin"}){bool rejected=false;try{NativeWindowRecovery.SafeRelative(path);}catch(InvalidDataException){rejected=true;}if(!rejected)throw new Exception("Unsafe source path accepted");}
 Console.WriteLine("PASS: side-specific indicator, unknown-role rejection and unsafe-source-path guards");
}
static string Shader(MaterialBlob m)=>m.Bundle?.Blobs.OfType<MaterialResourceBlob>().FirstOrDefault()?.Path.Replace('/','\\').ToLowerInvariant()??"";
static IEnumerable<ShaderParameter> Params(MaterialBlob m)=>m.Bundle?.Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters)??Enumerable.Empty<ShaderParameter>();
public static void Build(string sourceZip,string nativeCars,string root,string output,bool frontOnly=false){
 if(Directory.Exists(output))throw new IOException("Fresh output required");
 var templates=new Dictionary<int,(MaterialBlob material,MeshBlob draw)>();
 foreach(var car in new[]{"TES_ModelS_14","VW_Corrado_95"}){using var z=ZipFile.OpenRead(Path.Combine(nativeCars,car+".zip"));foreach(var e in z.Entries.Where(e=>e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase))){var b=VisualRefinement.Entry(z,e.FullName);foreach(var mat in b.Blobs.OfType<MaterialBlob>().Where(m=>Shader(m).EndsWith("\\gls_lightbulb.materialbin"))){var state=Params(mat).SingleOrDefault(p=>p.NameHash==0x493073A0)?.Value;var draw=b.Blobs.OfType<MeshBlob>().FirstOrDefault(m=>m.MaterialId==MaterialBindings.Id(mat)&&m.IsNotShadow);if(state is int v&&draw!=null)templates.TryAdd(v,(mat,draw));}}}
 using var source=ZipFile.OpenRead(sourceZip);var rows=new List<object>();var unresolved=new List<object>();
 foreach(var e in source.Entries.Where(e=>e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase)&&(!frontOnly||e.FullName.Contains("headlight",StringComparison.OrdinalIgnoreCase)))){
  string rel=NativeWindowRecovery.SafeRelative(e.FullName);var path=Path.Combine(root,rel);if(!File.Exists(path))continue;
  var src=VisualRefinement.Entry(source,e.FullName);Bundle b;using(var f=File.OpenRead(path))b=VisualRefinement.Read(f);var geometry=NativeWindowRecovery.Geometry(b);int changed=0;
  foreach(var sm in src.Blobs.OfType<MaterialBlob>().Where(m=>Shader(m).Contains("\\lamp\\emitter"))){
   short id=MaterialBindings.Id(sm);var value=Params(sm).SingleOrDefault(p=>p.NameHash==0x10B89985)?.Value;
   int? native=NativeState(value,rel);
   if(!native.HasValue||!templates.TryGetValue(native.Value,out var template)){unresolved.Add(new{model=rel,material=id,sourceState=value,reason="No verified native role mapping"});continue;}
   int at=b.Blobs.FindIndex(v=>v is MaterialBlob m&&MaterialBindings.Id(m)==id);if(at<0)throw new InvalidDataException("Lamp material absent");
   var replacement=MaterialBindings.CloneWithId(template.material,id);
   replacement.Metadatas.OfType<ForzaTools.Bundles.Metadata.NameMetadata>().Single().Name=((MaterialBlob)b.Blobs[at]).Metadatas.OfType<ForzaTools.Bundles.Metadata.NameMetadata>().Single().Name;
   b.Blobs[at]=replacement;
   foreach(var draw in b.Blobs.OfType<MeshBlob>().Where(m=>m.MaterialId==id&&m.IsNotShadow)){draw.IsOpaque=template.draw.IsOpaque;draw.IsTransparent=template.draw.IsTransparent;draw.IsDecal=template.draw.IsDecal;draw.IsAlphaToCoverage=template.draw.IsAlphaToCoverage;draw.BucketOrder=template.draw.BucketOrder;}
   changed++;rows.Add(new{model=rel,material=id,sourceState=value,nativeState=native.Value});
  }
  if(changed==0)continue;if(NativeWindowRecovery.Geometry(b)!=geometry)throw new InvalidDataException("Lamp geometry changed");MaterialBindings.Validate(b);var dest=Path.Combine(output,rel);Directory.CreateDirectory(Path.GetDirectoryName(dest)!);using(var f=File.Create(dest))b.SerializeConverted(f);using(var f=File.OpenRead(dest)){var check=VisualRefinement.Read(f);MaterialBindings.Validate(check);if(NativeWindowRecovery.Geometry(check)!=geometry)throw new InvalidDataException("Lamp geometry readback changed");}
 }
 if(rows.Count==0)throw new InvalidDataException("No supported lamp roles found");
 File.WriteAllText(Path.Combine(output,"native-lamp-report.json"),JsonSerializer.Serialize(new{status="STAGED_NATIVE_EMISSION_RUNTIME_UNPROVEN",changed=rows,unresolved,limitations="Emissive materials only; no projected beams or independent high/low-beam translation. Native colours retained. Existing geometry and scene preserved."},new JsonSerializerOptions{WriteIndented=true}));
}
}
