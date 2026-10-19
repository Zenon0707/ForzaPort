using System.IO.Compression;
using System.Numerics;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;
using ForzaTools.CarScene;
public static class AutoVisualPass {
 static string Shader(MaterialBlob m)=>m.Bundle?.Blobs.OfType<MaterialResourceBlob>().FirstOrDefault()?.Path.Replace('/','\\').ToLowerInvariant()??"";
 static IEnumerable<ShaderParameter> P(MaterialBlob m)=>m.Bundle?.Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters)??Enumerable.Empty<ShaderParameter>();
 static void Set(MaterialBlob m,uint hash,object value){var p=P(m).SingleOrDefault(p=>p.NameHash==hash);if(p==null){var ps=m.Bundle!.Blobs.OfType<MaterialShaderParameterBlob>().Single();ps.Parameters.Add(new ShaderParameter{NameHash=hash,Type=value is Vector4?ShaderParameterType.Color:ShaderParameterType.Float,Value=value,VersionMajor=ps.VersionMajor,VersionMinor=ps.VersionMinor});}else p.Value=value;}
 static string[] Geometry(Bundle b)=>b.Blobs.OfType<VertexBufferBlob>().Select(v=>Convert.ToHexString(v.Header.GetRawData())).Concat(b.Blobs.OfType<IndexBufferBlob>().Select(v=>Convert.ToHexString(v.Header.GetRawData()))).ToArray();
 public static void Run(string own,string sourceZip,string nativeZip,string prefix,string mode,string output){
 if(Directory.Exists(output))throw new IOException("Fresh output required");Directory.CreateDirectory(output);using var source=ZipFile.OpenRead(sourceZip);using var native=ZipFile.OpenRead(nativeZip);var mats=new List<MaterialBlob>();foreach(var e in native.Entries.Where(e=>e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase)))mats.AddRange(VisualRefinement.Entry(native,e.FullName).Blobs.OfType<MaterialBlob>());
 var clear=mats.First(m=>Shader(m).EndsWith(@"\gls_clear.materialbin"));var bulbs=mats.Where(m=>Shader(m).EndsWith(@"\gls_lightbulb.materialbin")).Where(m=>P(m).Any(p=>p.NameHash==0x493073A0&&p.Value is int)).GroupBy(m=>(int)P(m).Single(p=>p.NameHash==0x493073A0).Value!).ToDictionary(g=>g.Key,g=>g.First());
 var sceneFile=Directory.GetFiles(own,"*.carbin",SearchOption.TopDirectoryOnly).Single();var scene=new CarbinFile();using(var f=File.OpenRead(sceneFile))scene.Load(f);var models=scene.Scene.NonUpgradableParts.SelectMany(p=>p.Part.Models).Concat(scene.Scene.UpgradableParts.SelectMany(p=>p.Upgrades.SelectMany(u=>u.Models))).Concat(scene.Scene.UpgradableParts.SelectMany(p=>p.SharedModels.Select(s=>s.Model))).ToArray();var reports=new List<object>();var skipped=new List<object>();int files=0;
 foreach(var group in models.Where(m=>m.Path.Replace('\\','/').Contains('/'+prefix+'/',StringComparison.OrdinalIgnoreCase)).GroupBy(m=>m.Path,StringComparer.OrdinalIgnoreCase)){
  string path=group.Key.Replace('\\','/');string rel=path[(path.IndexOf('/'+prefix+'/',StringComparison.OrdinalIgnoreCase)+prefix.Length+2)..];bool window=rel.Contains("/windows/",StringComparison.OrdinalIgnoreCase)||rel.Contains("/interiorwindows/",StringComparison.OrdinalIgnoreCase);bool lamp=rel.Contains("lights/",StringComparison.OrdinalIgnoreCase);if(!(window&&mode.Contains("glass")||lamp&&mode.Contains("lamps")))continue;
  string local=Path.Combine(own,prefix,rel.Replace('/',Path.DirectorySeparatorChar));Bundle b;using(var f=File.OpenRead(local))b=VisualRefinement.Read(f);var original=VisualRefinement.Entry(source,rel);var src=original.Blobs.OfType<MaterialBlob>().ToDictionary(MaterialBindings.Id);var before=Geometry(b);int count=0;
  if(mode.Contains("followup")&&window){var overlays=src.Values.Where(m=>Shader(m).Contains("defrostlines",StringComparison.OrdinalIgnoreCase)).Select(MaterialBindings.Id).ToHashSet();int removed=b.Blobs.RemoveAll(x=>x is MeshBlob mesh&&overlays.Contains(mesh.MaterialId));if(removed>0){foreach(var header in b.Blobs.OfType<ModelBlob>())header.MeshCount=checked((ushort)b.Blobs.OfType<MeshBlob>().Count());reports.Add(new{model=rel,decision="withhold unsupported demister overlay draws",removed});count++;}}
  foreach(var current in b.Blobs.OfType<MaterialBlob>().ToArray()){
   short id=MaterialBindings.Id(current);if(!src.TryGetValue(id,out var sm)){skipped.Add(new{model=rel,id,reason="converted-only material slot retained"});continue;}string sh=Shader(sm);MaterialBlob replacement=null;string decision="";
   if(window&&sh.Contains(@"\glass\")){
    replacement=MaterialBindings.CloneWithId(clear,id);Set(replacement,0x40CCF359,.22f);foreach(var draw in b.Blobs.OfType<MeshBlob>().Where(m=>m.MaterialId==id&&m.IsNotShadow)){draw.IsOpaque=false;draw.IsTransparent=true;draw.IsDecal=false;draw.IsAlphaToCoverage=false;draw.BucketOrder=0;}decision="native clear window opacity 0.22, transparent bucket, vehicle glass binding bypass";
   }else if(mode.Contains("followup")&&lamp&&sh.Contains(@"\glass\")&&!sm.Metadatas.OfType<NameMetadata>().Any(n=>n.Name.TrimEnd('\0').Equals("gls_colored",StringComparison.OrdinalIgnoreCase))){
    replacement=MaterialBindings.CloneWithId(clear,id);Set(replacement,0x40CCF359,.08f);foreach(var draw in b.Blobs.OfType<MeshBlob>().Where(m=>m.MaterialId==id&&m.IsNotShadow)){draw.IsOpaque=false;draw.IsTransparent=true;draw.IsDecal=false;draw.IsAlphaToCoverage=false;draw.BucketOrder=0;}decision="experimental clear outer lamp cover opacity0.08";
   }else if(lamp&&sh.Contains(@"\lamp\emitter")){
    var state=P(sm).SingleOrDefault(p=>p.NameHash==0x10B89985)?.Value as int?;int? mapped=state switch{0=>0,1=>1,15=>37,71=>37,16=>21,17=>20,32=>32,_=>null};
    if(mode.Contains("followup")&&state==13&&!rel.Contains("secondarylights",StringComparison.OrdinalIgnoreCase))mapped=17;
    if(mode.Contains("followup")&&state==70)mapped=37;
    if(mapped.HasValue&&bulbs.TryGetValue(mapped.Value,out var template)){
     replacement=MaterialBindings.CloneWithId(template,id);bool rear=rel.Contains("secondarylights",StringComparison.OrdinalIgnoreCase);var sourceColor=P(sm).SingleOrDefault(p=>p.NameHash==0x1D6AA640)?.Value;Vector4? color=sourceColor is Vector4 v?v:null;
     if(rear&&(state==0||(mode.Contains("followup")&&state==70)))color=new Vector4(.58f,.0015f,0,1);if(state==32)color=Vector4.One;
     if(color.HasValue)foreach(var p in P(replacement).Where(p=>p.NameHash==0x1925D9BF||p.NameHash==0x9BCED46E))p.Value=color.Value;
     decision="native lamp state "+mapped+"; rear state0 brake red, state32 reverse white; otherwise source colour when available";
    }else skipped.Add(new{model=rel,id,state,reason="unmapped source lamp state or unavailable native template"});
   }else if(lamp&&rel.Contains("secondarylights",StringComparison.OrdinalIgnoreCase)&&sm.Metadatas.OfType<NameMetadata>().Any(n=>n.Name.TrimEnd('\0').Equals("gls_colored",StringComparison.OrdinalIgnoreCase))){
    replacement=MaterialBindings.CloneWithId(clear,id);Set(replacement,0x1925D9BF,new Vector4(.58f,.0015f,0,1));decision="approximate red rear coloured lens; source texture colour unresolved, amber/clear edge cases require override";
   }
   if(replacement!=null){b.Blobs[b.Blobs.IndexOf(current)]=replacement;count++;reports.Add(new{model=rel,id,decision});}
  }
  if(count==0)continue;
  if(window)foreach(var model in group){model.MaterialIndexes.RemoveAll(p=>p.Key.StartsWith("gls_",StringComparison.OrdinalIgnoreCase));model.MaterialIndexes.Add(new MaterialIndexEntry{Key="gls_clear",Value=0});}
  MaterialBindings.Validate(b);string dest=Path.Combine(output,prefix,rel.Replace('/',Path.DirectorySeparatorChar));Directory.CreateDirectory(Path.GetDirectoryName(dest)!);using(var f=File.Create(dest))b.SerializeConverted(f);using(var f=File.OpenRead(dest)){var check=VisualRefinement.Read(f);MaterialBindings.Validate(check);if(!before.SequenceEqual(Geometry(check)))throw new InvalidDataException("Visual repair changed geometry");}files++;
 }
 if(files==0)throw new InvalidDataException("No supported visual surfaces found");using(var f=File.Create(Path.Combine(output,Path.GetFileName(sceneFile))))scene.Save(f);
 File.WriteAllText(Path.Combine(output,"visual-report.json"),JsonSerializer.Serialize(new{status="STAGED_NATIVE_VISUAL_APPROXIMATION_RUNTIME_UNVERIFIED",files,changes=reports,unsupported=skipped,limits=new[]{"Projected beam LightPresets/Lights files are untouched: visible emitter colour is not beam colour","Source lens textures and complex multifunction emitters are not ported","Rear coloured-lens red fallback is an approximation; indicators require testing"}},new JsonSerializerOptions{WriteIndented=true}));
 }
}
