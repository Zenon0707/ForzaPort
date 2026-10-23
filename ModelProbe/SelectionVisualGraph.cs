using System.IO.Compression;
using System.Numerics;
using System.Text.Json;
using ForzaTools.CarScene;

// A visual choice selects a full geometry set, not an additive list of new meshes.
public static class SelectionVisualGraph {
 static string Norm(string p)=>p.Replace('\\','/').ToLowerInvariant();
 static IEnumerable<CarRenderModel> Selected(CarbinFile c)=>c.Scene.NonUpgradableParts.SelectMany(p=>p.Part.Models).Concat(c.Scene.UpgradableParts.SelectMany(p=>{
  var stock=p.Upgrades.Where(u=>u.IsStock&&u.ParentIsStock).ToArray();var ids=stock.Select(u=>u.Id).ToHashSet();
  return stock.SelectMany(u=>u.Models).Concat(p.SharedModels.Where(s=>s.UpgradeIds.Any(ids.Contains)).Select(s=>s.Model));
 }));
 static string Key(CarRenderModel m)=>JsonSerializer.Serialize(new{path=Norm(m.Path),m.Transform,lod=m.LODDetails.Value,draw=m.DrawGroups.Value,m.BoneId,m.BoneName,m.SnapToParent,aoSwatch=m.Version<9?m.AOSwatchPath??"":null,aoMaps=m.AOMapInfos,m.ReceivesDirt,m.ReceivesSplatter,materials=m.MaterialIndexes},new JsonSerializerOptions{IncludeFields=true});
 static CarRenderModel[] Models(UpgradablePart p,Upgrade u)=>u.Models.Concat(p.SharedModels.Where(s=>s.UpgradeIds.Contains(u.Id)).Select(s=>s.Model)).ToArray();
 public static int Assemble(CarbinFile src,CarbinFile dst,JsonElement plan,Func<CarRenderModel,bool,CarRenderModel> convert){
  var before=Selected(dst).Select(Key).OrderBy(x=>x,StringComparer.Ordinal).ToArray();
  var bindings=plan.GetProperty("bindings").EnumerateArray().ToArray();var replacements=new List<UpgradablePart>();var moved=new HashSet<CarRenderModel>();
  foreach(var group in bindings.GroupBy(b=>b.GetProperty("type").GetString())){
   var type=Enum.Parse<CCarParts>(group.Key);var source=src.Scene.UpgradableParts.Single(p=>p.Type==type);var rows=group.ToArray();
   var expected=source.Upgrades.Where(u=>!u.IsStock&&u.ParentIsStock).Select(u=>u.Id).OrderBy(i=>i).ToArray();
   if(!expected.SequenceEqual(rows.Select(b=>b.GetProperty("sourcePart").GetInt32()).OrderBy(i=>i)))throw new InvalidDataException("Incomplete/duplicate source visual selections");
   var stock=source.Upgrades.Single(u=>u.IsStock&&u.ParentIsStock);var first=rows[0];int stockId=first.GetProperty("targetStockPart").GetInt32(),body=first.GetProperty("carBodyId").GetInt32();byte stockLevel=checked((byte)first.GetProperty("targetStockLevel").GetInt32());
   if(rows.Any(b=>b.GetProperty("targetStockPart").GetInt32()!=stockId||b.GetProperty("carBodyId").GetInt32()!=body||b.GetProperty("targetStockLevel").GetInt32()!=stockLevel))throw new InvalidDataException("Inconsistent stock visual owner/default");
   var part=SourceVisualGraph.CreatePart(type,stockId,stockLevel,body,stock);
   foreach(var model in Models(source,stock)){var existing=convert(model,true);moved.Add(existing);part.Upgrades[0].Models.Add(existing);}
   foreach(var row in rows){
    var original=source.Upgrades.Single(u=>u.Id==row.GetProperty("sourcePart").GetInt32());if(!original.ParentIsStock)throw new InvalidDataException("Body-dependent visual choice needs body graph adapter");
    var selected=Models(source,original);var records=row.GetProperty("models").EnumerateArray().ToArray();
    if(!selected.Select(m=>Norm(m.Path)).SequenceEqual(records.Select(r=>Norm(r.GetProperty("source").GetString()))))throw new InvalidDataException("Complete visual selection geometry differs");
    part.Upgrades.Add(new Upgrade{Version=2,Id=row.GetProperty("targetPart").GetInt32(),CarBodyId=body,Level=row.TryGetProperty("targetLevel",out var targetLevel)?checked((byte)targetLevel.GetInt32()):original.Level,IsStock=false,ParentIsStock=true,Bounds=original.Bounds,Models=selected.Select(m=>convert(m,false)).ToList()});
   }
   replacements.Add(part);
  }
  foreach(var p in dst.Scene.NonUpgradableParts)p.Part.Models.RemoveAll(m=>moved.Contains(m));
  foreach(var p in dst.Scene.UpgradableParts){foreach(var u in p.Upgrades)u.Models.RemoveAll(m=>moved.Contains(m));p.SharedModels.RemoveAll(s=>moved.Contains(s.Model));}
  foreach(var part in replacements){dst.Scene.UpgradableParts.RemoveAll(p=>p.Type==part.Type);dst.Scene.NonUpgradableParts.RemoveAll(p=>p.Type==part.Type&&p.Part.Models.Count==0);dst.Scene.UpgradableParts.Add(part);}
  var after=Selected(dst).Select(Key).OrderBy(x=>x,StringComparer.Ordinal).ToArray();
  if(!before.SequenceEqual(after))throw new InvalidDataException("Conditional visual migration changed stock geometry/render bindings");
  return moved.Count;
 }
 public static void Stage(string sourceZip,CarbinFile src,CarbinFile dst,JsonElement plan,string output){
  if(Directory.Exists(output))throw new IOException("Fresh conditional visual output required");Directory.CreateDirectory(output);
  var baseline=Selected(dst).ToArray();var cache=new Dictionary<string,CarRenderModel>();var records=new List<object>();
  var paths=plan.GetProperty("bindings").EnumerateArray().SelectMany(b=>b.GetProperty("models").EnumerateArray()).GroupBy(r=>Norm(r.GetProperty("source").GetString())).ToDictionary(g=>g.Key,g=>{
   var values=g.Select(r=>r.GetProperty("converted").GetString()).Distinct().ToArray();if(values.Length!=1)throw new InvalidDataException("Conflicting visual model conversion proofs");return values[0];
  });
  string Relative(string path){string prefix="game:/media/cars/"+src.Scene.MediaName.ToLowerInvariant()+"/";var key=Norm(path);if(!key.StartsWith(prefix,StringComparison.Ordinal))throw new InvalidDataException("External visual geometry requires adapter");string relative=key[prefix.Length..];if(relative.Split('/').Any(x=>x==".."||x.Contains(':')))throw new InvalidDataException("Unsafe visual geometry path");return relative;}
  CarRenderModel Convert(CarRenderModel source,bool stock){
   if(!source.Transform.IsIdentity||source.BoneId!=0)throw new InvalidDataException("Visual placement requires explicit transform adapter");
   string relative=Relative(source.Path);var existing=SourceVisualGraph.FindStockModel(baseline,dst.Scene.MediaName,relative);
   if(existing.model!=null&&existing.source){
    if(existing.model.LODDetails.Value!=(source.LODDetails.Value&127)||existing.model.DrawGroups.Value!=(source.DrawGroups.Value&127))throw new InvalidDataException("Stock visual alias render flags differ");
    return existing.model;
   }
   if(stock)throw new InvalidDataException("Source stock visual model lacks validated shell alias: "+source.Path);
   string key=Norm(source.Path);if(cache.TryGetValue(key,out var reused)){if(reused.LODDetails.Value!=(source.LODDetails.Value&127)||reused.DrawGroups.Value!=(source.DrawGroups.Value&127))throw new InvalidDataException("Repeated visual path has incompatible render flags");return reused;}
   if(!paths.TryGetValue(key,out var converted))throw new InvalidDataException("Visual selection lacks conversion proof");
   string target=Path.GetFullPath(Path.Combine(output,"source_upgrades",relative.Replace('/',Path.DirectorySeparatorChar)));
   if(!target.StartsWith(Path.GetFullPath(output)+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new InvalidDataException("Visual geometry escapes staging");
   Directory.CreateDirectory(Path.GetDirectoryName(target));GeometryEquivalence.Run(sourceZip,relative,converted,target+".geometry.json");File.Copy(converted,target);
   using var stream=File.OpenRead(target);var bundle=VisualRefinement.Read(stream);MaterialBindings.Validate(bundle);
   var model=new CarRenderModel{Version=15,Path=@"game:\media\cars\"+dst.Scene.MediaName.ToLowerInvariant()+@"\source_upgrades\"+relative.Replace('/','\\'),Transform=Matrix4x4.Identity,LODDetails=new LODFlags((ushort)(source.LODDetails.Value&127)),DrawGroups=new DrawGroups(source.DrawGroups.Value&127),BoneId=0,BoneName="<root>",SnapToParent=false,AOSwatchPath=""};model.MaterialIndexes.AddRange(BodyPaintPolicy.Bindings(bundle));cache[key]=model;records.Add(new{source=source.Path,target=model.Path});return model;
  }
  int moved=Assemble(src,dst,plan,Convert);string file=Path.Combine(output,dst.Scene.MediaName+".carbin");using(var f=File.Create(file))dst.Save(f);var check=new CarbinFile();using(var f=File.OpenRead(file))check.Load(f);
  if(check.Scene.Ordinal!=dst.Scene.Ordinal||!Selected(dst).Select(Key).OrderBy(x=>x).SequenceEqual(Selected(check).Select(Key).OrderBy(x=>x)))throw new InvalidDataException("Stock visual serialization differs");
  foreach(var row in plan.GetProperty("bindings").EnumerateArray()){
   var type=Enum.Parse<CCarParts>(row.GetProperty("type").GetString());int id=row.GetProperty("targetPart").GetInt32();
   var expected=dst.Scene.UpgradableParts.Single(p=>p.Type==type).Upgrades.Single(u=>u.Id==id);var actual=check.Scene.UpgradableParts.Single(p=>p.Type==type).Upgrades.Single(u=>u.Id==id);
   if(actual.CarBodyId!=expected.CarBodyId||actual.IsStock||!actual.ParentIsStock||!expected.Models.Select(Key).SequenceEqual(actual.Models.Select(Key)))throw new InvalidDataException("Conditional visual serialization differs");
  }
  File.WriteAllText(Path.Combine(output,"graph-report.json"),JsonSerializer.Serialize(new{status="COMPLETE_VISUAL_SELECTIONS_SERIALIZED_RUNTIME_UNPROVEN",stockModelsMoved=moved,models=records,stockSelectionUnchanged=true,limits="Root-bound source selections, including removal-only branches; source animation/material fidelity remains separate"},new JsonSerializerOptions{WriteIndented=true}));
 }
 public static void Test(){
  CarRenderModel Model(string p)=>new CarRenderModel{Version=15,Path=p,Transform=Matrix4x4.Identity,BoneId=0,BoneName="<root>",AOSwatchPath="",LODDetails=new LODFlags(127),DrawGroups=new DrawGroups(127)};
  var src=new CarbinFile{Scene=new Scene{MediaName="SOURCE"}};var front=new UpgradablePart{Type=CCarParts.FrontBumper,Upgrades=new(){new Upgrade{Id=10,IsStock=true,ParentIsStock=true},new Upgrade{Id=11,ParentIsStock=true,Level=1},new Upgrade{Id=12,ParentIsStock=true,Level=3}}};
  CarRenderModel common=Model("game:/media/cars/SOURCE/scene/bumper.modelbin"),lights=Model("game:/media/cars/SOURCE/scene/lights.modelbin");front.Upgrades[0].Models.AddRange(new[]{common,lights});front.Upgrades[1].Models.Add(common);src.Scene.UpgradableParts.Add(front);
  var dst=new CarbinFile{Scene=new Scene{Version=5,Series=GameSeries.Horizon,MediaName="TARGET",SkeletonPath=""}};var fixedBody=new Part{Version=2,Type=CCarParts.CarBody};fixedBody.Models.AddRange(new[]{common,lights});dst.Scene.NonUpgradableParts.Add(new PartEntry{Type=CCarParts.CarBody,Part=fixedBody});
  using var plan=JsonDocument.Parse("{\"bindings\":[{\"type\":\"FrontBumper\",\"sourcePart\":11,\"targetPart\":21,\"targetStockPart\":20,\"targetStockLevel\":0,\"carBodyId\":8,\"models\":[{\"source\":\"game:/media/cars/SOURCE/scene/bumper.modelbin\"}]},{\"type\":\"FrontBumper\",\"sourcePart\":12,\"targetPart\":22,\"targetStockPart\":20,\"targetStockLevel\":0,\"carBodyId\":8,\"models\":[]}]}");
  if(Assemble(src,dst,plan.RootElement,(m,s)=>m)!=2)throw new Exception("Stock models not moved");var p=dst.Scene.UpgradableParts.Single();if(p.Upgrades.Single(u=>u.Id==21).Models.Count!=1||p.Upgrades.Single(u=>u.Id==22).Models.Count!=0||dst.Scene.NonUpgradableParts.Single().Part.Models.Count!=0||Selected(dst).Count()!=2)throw new Exception("Removal-only source selection not preserved");
  using var buffer=new MemoryStream();dst.Save(buffer);using var input=new MemoryStream(buffer.ToArray());var parsed=new CarbinFile();parsed.Load(input);if(!Selected(dst).Select(Key).OrderBy(x=>x).SequenceEqual(Selected(parsed).Select(Key).OrderBy(x=>x))||!dst.Scene.UpgradableParts.Single().Upgrades.SelectMany(u=>u.Models).Select(Key).SequenceEqual(parsed.Scene.UpgradableParts.Single().Upgrades.SelectMany(u=>u.Models).Select(Key)))throw new Exception("Render bindings changed during roundtrip");if(parsed.Scene.UpgradableParts.Single().Upgrades.Single(u=>u.Id==22).Models.Count!=0)throw new Exception("Empty selection serialization");
  Console.WriteLine("PASS: shared stock geometry moves into conditional choices; removal-only/empty branches and stock multiset survive serialization");
 }
}
