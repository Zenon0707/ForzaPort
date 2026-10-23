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
  var attachment=new CarRenderModel{Path=@"game:\media\cars\GENERIC\scene\attachment.modelbin",BoneId=2,BoneName="attachment",Transform=Matrix4x4.Identity};
  var sourceAttachment=new CarRenderModel{BoneId=9,BoneName="attachment",Transform=Matrix4x4.Identity};
  var found=FindStockModel(new[]{attachment},"GENERIC","scene/attachment.modelbin");
  if(found.source||found.model!=attachment||!CompatibleNativeAttachment(sourceAttachment,attachment))throw new Exception("Semantic native attachment mapping lost");
  sourceAttachment.BoneName="unrelated";if(CompatibleNativeAttachment(sourceAttachment,attachment))throw new Exception("Unmatched native bone accepted");
  var owned=new CarRenderModel{Path=@"game:\media\cars\GENERIC\source_shell\scene\attachment.modelbin"};
  if(!FindStockModel(new[]{attachment,owned},"GENERIC","scene/attachment.modelbin").source)throw new Exception("Native fallback took priority over source geometry");
  refused=false;try{FindStockModel(new[]{attachment,attachment},"GENERIC","scene/attachment.modelbin");}catch(InvalidDataException){refused=true;}if(!refused)throw new Exception("Ambiguous alias accepted");
  var source=new CarbinFile{Scene=new Scene()};source.Scene.UpgradableParts.Add(new UpgradablePart{Type=CCarParts.CarBody,Upgrades=new(){new Upgrade{Id=10,IsStock=true,ParentIsStock=true},new Upgrade{Id=20,IsStock=false,ParentIsStock=true}}});
  source.Scene.UpgradableParts.Add(new UpgradablePart{Type=CCarParts.FrontBumper,Upgrades=new(){new Upgrade{Id=11,CarBodyId=100,IsStock=true,ParentIsStock=true},new Upgrade{Id=21,CarBodyId=200,IsStock=true,ParentIsStock=false}}});
  using var proof=JsonDocument.Parse("{\"bindings\":[{\"type\":\"CarBody\",\"sourcePart\":10,\"targetPart\":30,\"carBodyId\":-1,\"sourceStock\":true,\"models\":[]},{\"type\":\"CarBody\",\"sourcePart\":20,\"targetPart\":40,\"carBodyId\":-1,\"sourceStock\":false,\"models\":[]},{\"type\":\"FrontBumper\",\"sourcePart\":11,\"targetPart\":31,\"carBodyId\":300,\"sourceStock\":true,\"models\":[]},{\"type\":\"FrontBumper\",\"sourcePart\":21,\"targetPart\":41,\"carBodyId\":400,\"sourceStock\":false,\"models\":[]}]}");
  var target=new CarbinFile{Scene=new Scene{Version=5,MediaName="GENERIC",SkeletonPath=""}};AssembleBodyGraph(source,target,proof.RootElement,(m,s)=>m);
  var kitDefault=target.Scene.UpgradableParts.Single(p=>p.Type==CCarParts.FrontBumper).Upgrades.Single(u=>u.Id==41);
  if(!kitDefault.IsStock||kitDefault.ParentIsStock||kitDefault.CarBodyId!=400)throw new Exception("Kit default lost body ownership");
  using(var buffer=new MemoryStream()){target.Save(buffer);using var input=new MemoryStream(buffer.ToArray());var check=new CarbinFile();check.Load(input);if(check.Scene.UpgradableParts.Sum(p=>p.Upgrades.Count)!=4)throw new Exception("Body graph roundtrip lost selections");}
  using var incomplete=JsonDocument.Parse("{\"bindings\":[]}");refused=false;try{AssembleBodyGraph(source,target,incomplete.RootElement,(m,s)=>m);}catch(InvalidDataException){refused=true;}if(!refused)throw new Exception("Incomplete body graph accepted");
  string temp=Path.Combine(Path.GetTempPath(),"forzaport-body-test-"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(temp);
  try{
   string input=Path.Combine(temp,"GENERIC.carbin"),map=Path.Combine(temp,"map.json"),output=Path.Combine(temp,"rebased.carbin");
   using(var file=File.Create(input))target.Save(file);
   File.WriteAllText(map,"{\"donorMedia\":\"GENERIC\",\"newMedia\":\"REBASED\",\"carId\":91,\"partIds\":{\"List_UpgradeCarBody\":{\"30\":130,\"40\":140},\"List_UpgradeCarBodyFrontBumper\":{\"31\":131,\"41\":141}},\"bodyOwners\":{\"300\":700,\"400\":800}}");
   NativeSceneClone.Build(input,map,output);var rebound=new CarbinFile();using(var file=File.OpenRead(output))rebound.Load(file);
   var branch=rebound.Scene.UpgradableParts.Single(p=>p.Type==CCarParts.FrontBumper).Upgrades.Single(u=>u.Id==141);
   if(branch.CarBodyId!=800||branch.ParentIsStock||!branch.IsStock||rebound.Scene.Ordinal!=91)throw new Exception("Recipient rebase broke body graph");
  }finally{Directory.Delete(temp,true);}
  Console.WriteLine("PASS: new visual part uses native stock ID/body default; source stock models remain in stock shell");
 }
 public static void Stage(string sourceZip,string sourceScene,string currentScene,string planPath,string output){
  if(Directory.Exists(output))throw new IOException("Fresh graph output required");
  var src=new CarbinFile();using(var f=File.OpenRead(sourceScene))src.Load(f);
  var dst=new CarbinFile();using(var f=File.OpenRead(currentScene))dst.Load(f);
  using var plan=JsonDocument.Parse(File.ReadAllText(planPath));
  if(plan.RootElement.TryGetProperty("bodyKitGraph",out var bodyKit)&&bodyKit.GetBoolean()){
   StageBodyGraph(sourceZip,src,dst,plan.RootElement,output);return;
  }
  if(plan.RootElement.TryGetProperty("selectionGeometryVersion",out var selection)&&selection.GetInt32()==2){SelectionVisualGraph.Stage(sourceZip,src,dst,plan.RootElement,output);return;}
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

 static string Norm(string path)=>path.Replace('\\','/').ToLowerInvariant();
 public static (CarRenderModel model,bool source) FindStockModel(IEnumerable<CarRenderModel> baseline,string media,string relative){
  string prefix=Norm(@"game:\media\cars\"+media+@"\");
  foreach(bool source in new[]{true,false}){
   string path=prefix+(source?"source_shell/":"")+Norm(relative);
   var matches=baseline.Where(m=>Norm(m.Path)==path).ToArray();
   if(matches.Length>1)throw new InvalidDataException("Ambiguous stock geometry alias: "+path);
   if(matches.Length==1)return (matches[0],source);
  }
  return (null,false);
 }
 public static bool CompatibleNativeAttachment(CarRenderModel source,CarRenderModel native)=>source.BoneId>0&&native.BoneId>0&&!string.IsNullOrWhiteSpace(source.BoneName)&&source.BoneName==native.BoneName&&source.Transform==native.Transform&&source.SnapToParent==native.SnapToParent;
 public static void AssembleBodyGraph(CarbinFile src,CarbinFile dst,JsonElement plan,Func<CarRenderModel,bool,CarRenderModel> convert){
  var bindings=plan.GetProperty("bindings").EnumerateArray().ToArray();
  var expected=src.Scene.UpgradableParts.SelectMany(p=>p.Upgrades.Select(u=>(p.Type,u.Id))).ToHashSet();
  var supplied=bindings.Select(b=>(Enum.Parse<CCarParts>(b.GetProperty("type").GetString()),b.GetProperty("sourcePart").GetInt32())).ToArray();
  if(supplied.Length!=supplied.Distinct().Count()||!expected.SetEquals(supplied))throw new InvalidDataException("Incomplete/duplicate body graph binding plan");
  var assembled=new List<UpgradablePart>();
  foreach(var sourcePart in src.Scene.UpgradableParts){
   var part=new UpgradablePart{Version=2,Type=sourcePart.Type};
   foreach(var original in sourcePart.Upgrades){
    var binding=bindings.Single(b=>b.GetProperty("type").GetString()==sourcePart.Type.ToString()&&b.GetProperty("sourcePart").GetInt32()==original.Id);
    var candidates=original.Models.Concat(sourcePart.SharedModels.Where(s=>s.UpgradeIds.Contains(original.Id)).Select(s=>s.Model)).ToArray();
    var records=binding.GetProperty("models").EnumerateArray().ToArray();
    if(!candidates.Select(m=>Norm(m.Path)).ToHashSet().SetEquals(records.Select(r=>Norm(r.GetProperty("source").GetString()))))throw new InvalidDataException("Body graph model completeness differs");
    var models=records.Select(r=>convert(candidates.First(m=>Norm(m.Path)==Norm(r.GetProperty("source").GetString())),binding.GetProperty("sourceStock").GetBoolean())).ToList();
    part.Upgrades.Add(new Upgrade{Version=2,Id=binding.GetProperty("targetPart").GetInt32(),CarBodyId=binding.GetProperty("carBodyId").GetInt32(),Level=original.Level,IsStock=original.IsStock,ParentIsStock=original.ParentIsStock,Bounds=original.Bounds,Models=models});
   }
   assembled.Add(part);
  }
  dst.Scene.UpgradableParts.Clear();dst.Scene.UpgradableParts.AddRange(assembled);
 }

 static void StageBodyGraph(string sourceZip,CarbinFile src,CarbinFile dst,JsonElement plan,string output){
  if(Directory.Exists(output))throw new IOException("Fresh body graph output required");
  Directory.CreateDirectory(output);
  var baseline=dst.Scene.NonUpgradableParts.SelectMany(p=>p.Part.Models).ToArray();
  var paths=plan.GetProperty("bindings").EnumerateArray().SelectMany(b=>b.GetProperty("models").EnumerateArray()).GroupBy(r=>Norm(r.GetProperty("source").GetString())).ToDictionary(g=>g.Key,g=>g.First().GetProperty("converted").GetString());
  var reused=new HashSet<string>();var cache=new Dictionary<string,CarRenderModel>();var replacements=new Dictionary<string,string>();var nativeAttachments=new Dictionary<string,object>();
  string Relative(string path){string marker="/cars/"+src.Scene.MediaName.ToLowerInvariant()+"/";string n=Norm(path);int at=n.IndexOf(marker,StringComparison.Ordinal);if(at<0)throw new InvalidDataException("External body graph model");return n[(at+marker.Length)..];}
  CarRenderModel ConvertModel(CarRenderModel source,bool stock){
   string key=Norm(source.Path),relative=Relative(source.Path);
   var existing=FindStockModel(baseline,dst.Scene.MediaName,relative);
   if(existing.model!=null&&existing.source){reused.Add(Norm(existing.model.Path));return existing.model;}
   if(existing.model!=null&&CompatibleNativeAttachment(source,existing.model)){
    reused.Add(Norm(existing.model.Path));nativeAttachments[key]=new{source=source.Path,native=existing.model.Path,sourceBone=source.BoneId,nativeBone=existing.model.BoneId,boneName=source.BoneName,reason="Native articulated attachment retained; source external-bone geometry retargeting unsupported"};return existing.model;
   }
   if(stock&&existing.model==null)throw new InvalidDataException("Body stock graph model has no exact source/native alias: "+source.Path);
   CarRenderModel Reconcile(CarRenderModel model){if(stock){string old=Norm(existing.model.Path);reused.Add(old);replacements[old]=Norm(model.Path);}return model;}
   if(cache.TryGetValue(key,out var cached))return Reconcile(cached);
   if(!source.Transform.IsIdentity||source.BoneId!=0)throw new InvalidDataException("Body model placement requires explicit transform adapter: "+source.Path);
   string target=Path.GetFullPath(Path.Combine(output,"source_upgrades",relative.Replace('/',Path.DirectorySeparatorChar)));
   if(!target.StartsWith(Path.GetFullPath(output)+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new InvalidDataException("Unsafe body graph model path");
   Directory.CreateDirectory(Path.GetDirectoryName(target));GeometryEquivalence.Run(sourceZip,relative,paths[key],target+".geometry.json");File.Copy(paths[key],target);
   using var stream=File.OpenRead(target);var bundle=VisualRefinement.Read(stream);MaterialBindings.Validate(bundle);
   var model=new CarRenderModel{Version=15,Path=@"game:\media\cars\"+dst.Scene.MediaName.ToLowerInvariant()+@"\source_upgrades\"+relative.Replace('/','\\'),Transform=Matrix4x4.Identity,LODDetails=new LODFlags((ushort)(source.LODDetails.Value&127)),DrawGroups=new DrawGroups(source.DrawGroups.Value&127),BoneId=0,BoneName="<root>",SnapToParent=false,AOSwatchPath=""};
   model.MaterialIndexes.AddRange(BodyPaintPolicy.Bindings(bundle));cache[key]=model;return Reconcile(model);
  }
  AssembleBodyGraph(src,dst,plan,ConvertModel);
  foreach(var part in dst.Scene.NonUpgradableParts)part.Part.Models.RemoveAll(m=>reused.Contains(Norm(m.Path)));
  // The same source-stock model must be selected exactly once after moving it
  // from the fixed shell into the appropriate conditional part.
  var selected=dst.Scene.NonUpgradableParts.SelectMany(p=>p.Part.Models).Concat(dst.Scene.UpgradableParts.SelectMany(p=>p.Upgrades.Where(u=>u.IsStock&&u.ParentIsStock).SelectMany(u=>u.Models))).Select(m=>Norm(m.Path)).OrderBy(x=>x).ToArray();
  if(!baseline.Select(m=>replacements.GetValueOrDefault(Norm(m.Path),Norm(m.Path))).OrderBy(x=>x).SequenceEqual(selected))throw new InvalidDataException("Body graph changed stock selection beyond validated source replacements");
  string dest=Path.Combine(output,dst.Scene.MediaName+".carbin");using(var f=File.Create(dest))dst.Save(f);
  var check=new CarbinFile();using(var f=File.OpenRead(dest))check.Load(f);
  foreach(var part in dst.Scene.UpgradableParts){var actual=check.Scene.UpgradableParts.Single(p=>p.Type==part.Type);if(actual.Upgrades.Count!=part.Upgrades.Count)throw new InvalidDataException("Body choice count changed after serialization");foreach(var u in part.Upgrades){var v=actual.Upgrades.Single(x=>x.Id==u.Id);if(v.CarBodyId!=u.CarBodyId||v.IsStock!=u.IsStock||v.ParentIsStock!=u.ParentIsStock||!v.Models.Select(m=>m.Path).SequenceEqual(u.Models.Select(m=>m.Path)))throw new InvalidDataException("Body graph binding changed after serialization");}}
  File.WriteAllText(Path.Combine(output,"graph-report.json"),JsonSerializer.Serialize(new{status="BODY_GRAPH_SERIALIZED_RUNTIME_UNPROVEN",parts=check.Scene.UpgradableParts.Count,models=cache.Count,stockModelsReused=reused.Count,validatedNativeToSourceReplacements=replacements,nativeAttachmentFallbacks=nativeAttachments.Values,stockSelectionReconciled=true},new JsonSerializerOptions{WriteIndented=true}));
 }
}
