using System.IO.Compression;
using System.Numerics;
using System.Text.Json;
using ForzaTools.CarScene;

public static class SourceVisualGraph {
 public static UpgradablePart CreatePart(CCarParts type,int stockId,byte level,int bodyId,Upgrade sourceStock){
  if(stockId<0||!sourceStock.IsStock)throw new InvalidDataException("Validated stock default required");
  return new UpgradablePart{Version=2,Type=type,Upgrades=new(){new Upgrade{Version=2,Id=stockId,Level=level,CarBodyId=bodyId,IsStock=true,ParentIsStock=true,Bounds=sourceStock.Bounds}}};
 }
 public static void Test(){
  var stock=new Upgrade{IsStock=true};var part=CreatePart(CCarParts.FrontBumper,42,3,99,stock);
  if(part.Version!=2||part.Upgrades.Count!=1||part.Upgrades[0].Id!=42||!part.Upgrades[0].IsStock||part.Upgrades[0].CarBodyId!=99||part.Upgrades[0].Models.Count!=0)throw new Exception("Native default branch not preserved");
  bool refused=false;try{CreatePart(CCarParts.FrontBumper,42,3,99,new Upgrade{IsStock=false});}catch(InvalidDataException){refused=true;}if(!refused)throw new Exception("Nonstock default accepted");
  Console.WriteLine("PASS: new visual part uses native stock ID/body default; source stock models remain in stock shell");
 }
 public static void Stage(string sourceZip,string sourceScene,string currentScene,string planPath,string output){
  if(Directory.Exists(output))throw new IOException("Fresh graph output required");
  var src=new CarbinFile();using(var f=File.OpenRead(sourceScene))src.Load(f);
  var dst=new CarbinFile();using(var f=File.OpenRead(currentScene))dst.Load(f);
  using var plan=JsonDocument.Parse(File.ReadAllText(planPath));
  Directory.CreateDirectory(output);var records=new List<object>();
  foreach(var binding in plan.RootElement.GetProperty("bindings").EnumerateArray()){
   string type=binding.GetProperty("type").GetString();
   var sourcePart=src.Scene.UpgradableParts.Single(p=>p.Type.ToString()==type);
   var matches=dst.Scene.UpgradableParts.Where(p=>p.Type.ToString()==type).ToArray();
   if(matches.Length>1)throw new InvalidDataException("Ambiguous target visual part");
   UpgradablePart part;
   if(matches.Length==1)part=matches[0];
   else{
    if(!binding.TryGetProperty("targetStockPart",out var stockId)||!binding.TryGetProperty("targetStockLevel",out var stockLevel))throw new InvalidDataException("Missing native stock default for new visual part");
    var stock=sourcePart.Upgrades.Single(u=>u.IsStock&&u.ParentIsStock);
    part=CreatePart(sourcePart.Type,stockId.GetInt32(),checked((byte)stockLevel.GetInt32()),binding.GetProperty("carBodyId").GetInt32(),stock);
    dst.Scene.NonUpgradableParts.RemoveAll(p=>p.Type==sourcePart.Type&&p.Part.Models.Count==0);
    dst.Scene.UpgradableParts.Add(part);
   }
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
