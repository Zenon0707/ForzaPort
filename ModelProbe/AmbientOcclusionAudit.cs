using System.IO.Compression;
using System.Text.Json;
using ForzaTools.CarScene;

// Inspection only. Texture names are hints; packing/channel semantics remain unproven.
public static class AmbientOcclusionAudit {
 public static void Run(string archive,string output){
  using var z=ZipFile.OpenRead(archive);var scene=new CarbinFile();
  using(var s=z.Entries.Single(e=>e.FullName.EndsWith(".carbin",StringComparison.OrdinalIgnoreCase)).Open()){
   using var memory=new MemoryStream();s.CopyTo(memory);memory.Position=0;scene.Load(memory);
  }
  var models=scene.Scene.NonUpgradableParts.SelectMany(p=>p.Part.Models).Concat(scene.Scene.UpgradableParts.SelectMany(p=>p.Upgrades.SelectMany(u=>u.Models).Concat(p.SharedModels.Select(s=>s.Model)))).ToArray();
  var rows=models.Where(m=>!string.IsNullOrEmpty(m.AOSwatchPath)||m.AOMapInfos.Count>0).Select(m=>new{model=m.Path,m.Version,legacy=m.AOSwatchPath,m.AOMapInfoIdV14,maps=m.AOMapInfos.Select(a=>new{a.Version,a.Path,a.PartType,a.PartId,a.IsDefault})}).ToArray();
  var hints=z.Entries.Select(e=>e.FullName).Where(n=>n.EndsWith(".swatchbin",StringComparison.OrdinalIgnoreCase)&&(n.Contains("_ao",StringComparison.OrdinalIgnoreCase)||n.Contains("bent",StringComparison.OrdinalIgnoreCase))).ToArray();
  File.WriteAllText(output,JsonSerializer.Serialize(new{status="INSPECTION_ONLY_CHANNEL_PACKING_UNPROVEN",models=models.Length,modelsWithAoBindings=rows.Length,bindings=rows,textureNameHints=hints,limitations=new[]{"Filename hints do not prove channel encoding, UV compatibility or runtime sampling.","This audit does not bake or convert textures."}},new JsonSerializerOptions{WriteIndented=true}));
 }
}
