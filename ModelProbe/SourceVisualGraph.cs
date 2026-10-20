using System.IO.Compression;
using System.Numerics;
using System.Text.Json;
using ForzaTools.CarScene;

public static class SourceVisualGraph {
 public static void Stage(string sourceZip,string sourceScene,string currentScene,string planPath,string output){
  if(Directory.Exists(output))throw new IOException("Fresh graph output required");
  var src=new CarbinFile();using(var f=File.OpenRead(sourceScene))src.Load(f);
  var dst=new CarbinFile();using(var f=File.OpenRead(currentScene))dst.Load(f);
  using var plan=JsonDocument.Parse(File.ReadAllText(planPath));
  Directory.CreateDirectory(output);var records=new List<object>();
  foreach(var binding in plan.RootElement.GetProperty("bindings").EnumerateArray()){
   string type=binding.GetProperty("type").GetString();
   var sourcePart=src.Scene.UpgradableParts.Single(p=>p.Type.ToString()==type);
   var part=dst.Scene.UpgradableParts.Single(p=>p.Type.ToString()==type);
   if(part.Upgrades.Any(u=>!u.IsStock))throw new InvalidDataException("Unresolved nonstock target branches");
   var original=sourcePart.Upgrades.Single(u=>u.Id==binding.GetProperty("sourcePart").GetInt32());
   var models=new List<CarRenderModel>();
   foreach(var record in binding.GetProperty("models").EnumerateArray()){
    string path=record.GetProperty("source").GetString();
    var source=original.Models.Concat(sourcePart.SharedModels.Where(s=>s.UpgradeIds.Contains(original.Id)).Select(s=>s.Model)).Single(m=>m.Path.Equals(path,StringComparison.OrdinalIgnoreCase));
    if(!source.Transform.IsIdentity||source.BoneId!=0)throw new InvalidDataException("Upgrade placement requires explicit transform adapter");
    string rel=path.Replace('\\','/').Split("/scene/",StringSplitOptions.None)[1];string entry="scene/"+rel;
    string converted=record.GetProperty("converted").GetString();string target=Path.Combine(output,"source_upgrades","scene",rel.Replace('/',Path.DirectorySeparatorChar));
    if(!Path.GetFullPath(target).StartsWith(Path.GetFullPath(output)+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new InvalidDataException("Upgrade model escapes output");
    Directory.CreateDirectory(Path.GetDirectoryName(target));GeometryEquivalence.Run(sourceZip,entry,converted,target+".geometry.json");File.Copy(converted,target);
    using var f=File.OpenRead(target);var bundle=VisualRefinement.Read(f);MaterialBindings.Validate(bundle);
    var model=new CarRenderModel{Version=15,Path=@"game:\media\cars\"+dst.Scene.MediaName.ToLowerInvariant()+@"\source_upgrades\scene\"+rel.Replace('/','\\'),Transform=Matrix4x4.Identity,LODDetails=new LODFlags((ushort)(source.LODDetails.Value&127)),DrawGroups=new DrawGroups(source.DrawGroups.Value&127),BoneId=0,BoneName="<root>",SnapToParent=false,AOSwatchPath=""};
    model.MaterialIndexes.AddRange(BodyPaintPolicy.Bindings(bundle));models.Add(model);records.Add(new{source=path,target=model.Path});
   }
   part.Upgrades.Add(new Upgrade{Version=2,Id=binding.GetProperty("targetPart").GetInt32(),CarBodyId=binding.GetProperty("carBodyId").GetInt32(),Level=original.Level,IsStock=false,ParentIsStock=true,Bounds=original.Bounds,Models=models});
  }
  string dest=Path.Combine(output,dst.Scene.MediaName+".carbin");using(var f=File.Create(dest))dst.Save(f);
  var check=new CarbinFile();using(var f=File.OpenRead(dest))check.Load(f);
  if(check.Scene.Ordinal!=dst.Scene.Ordinal)throw new InvalidDataException("Graph identity changed");
  foreach(var binding in plan.RootElement.GetProperty("bindings").EnumerateArray()){
   var upgrade=check.Scene.UpgradableParts.Single(p=>p.Type.ToString()==binding.GetProperty("type").GetString()).Upgrades.Single(u=>u.Id==binding.GetProperty("targetPart").GetInt32());
   if(upgrade.IsStock||upgrade.Models.Count!=binding.GetProperty("models").GetArrayLength())throw new InvalidDataException("Graph roundtrip differs");
  }
  File.WriteAllText(Path.Combine(output,"graph-report.json"),JsonSerializer.Serialize(new{status="STAGED_SOURCE_AERO_RUNTIME_UNPROVEN",models=records,limitations="Source extra aero geometry under native menus; common stock shell retained, materials approximate"},new JsonSerializerOptions{WriteIndented=true}));
 }
}
