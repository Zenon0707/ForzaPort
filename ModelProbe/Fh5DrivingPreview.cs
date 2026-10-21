using System.Numerics;
using System.Text.Json;
using System.IO.Compression;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;
using ForzaTools.CarScene;
using ForzaTechStudio.Services;

// Explicit donor-physics FH5 driving preview. Never infers unavailable source database values.
public static class Fh5DrivingPreview {
 static string Norm(string s)=>s.Replace('\\','/').ToLowerInvariant();
 static string Shader(MaterialBlob m)=>m.Bundle!.Blobs.OfType<MaterialResourceBlob>().Single().Path.Replace('/','\\').ToLowerInvariant();
 static string Base(string s)=>Norm(s).Split('/').Last();
 static IEnumerable<ShaderParameter> Params(MaterialBlob m)=>m.Bundle!.Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters);
 static Matrix4x4 World(SkeletonBlob s,int i){var m=Matrix4x4.Identity;var seen=new HashSet<int>();while(i>=0){if(i>=s.Bones.Count||!seen.Add(i))throw new InvalidDataException("Bone hierarchy");m*=s.Bones[i].Matrix;i=s.Bones[i].ParentId;}return m;}
 static float[] Values(Matrix4x4 m)=>new[]{m.M11,m.M12,m.M13,m.M14,m.M21,m.M22,m.M23,m.M24,m.M31,m.M32,m.M33,m.M34,m.M41,m.M42,m.M43,m.M44};
 static byte[] Local(Matrix4x4 m){if(!Matrix4x4.Decompose(m,out var s,out var q,out var p))throw new InvalidDataException("Local transform");q=Quaternion.Normalize(q);using var ms=new MemoryStream();using(var w=new BinaryWriter(ms,System.Text.Encoding.UTF8,true)){w.Write(7u);foreach(float v in new[]{p.X,p.Y,p.Z,q.X,q.Y,q.Z,q.W,s.X,0,0,0,s.Y,0,0,0,s.Z})w.Write(v);}return ms.ToArray();}
 static void Save(Bundle b,string p){MaterialBindings.Validate(b);Directory.CreateDirectory(Path.GetDirectoryName(p)!);using(var f=File.Create(p))b.SerializeConverted(f);using(var f=File.OpenRead(p))MaterialBindings.Validate(VisualRefinement.Read(f));}
 public static void Stage(string sourceZip,string nativeZip,string own,string convertedRoot,string output){
 if(Directory.Exists(output))throw new IOException("Fresh preview output required");Directory.CreateDirectory(output);
 using var source=ZipFile.OpenRead(sourceZip);using var native=ZipFile.OpenRead(nativeZip);
 var sourceScene=new CarbinFile();using(var ms=new MemoryStream()){using(var f=source.Entries.Single(e=>e.FullName.EndsWith(".carbin",StringComparison.OrdinalIgnoreCase)).Open())f.CopyTo(ms);ms.Position=0;sourceScene.Load(ms);}
 string carbin=Directory.GetFiles(own,"*.carbin").Single();var scene=new CarbinFile();using(var f=File.OpenRead(carbin))scene.Load(f);
 string sourceMedia=sourceScene.Scene.MediaName,media=scene.Scene.MediaName;
 var sourceSk=VisualRefinement.Entry(source,source.Entries.Single(e=>e.FullName.EndsWith("_skeleton.modelbin",StringComparison.OrdinalIgnoreCase)).FullName).Blobs.OfType<SkeletonBlob>().Single();
 string flatEntry=native.Entries.Single(e=>e.FullName.EndsWith("_skeleton.modelbin",StringComparison.OrdinalIgnoreCase)).FullName;
 var flat=VisualRefinement.Entry(native,flatEntry);var nativeSk=flat.Blobs.OfType<SkeletonBlob>().Single();var oldWorlds=nativeSk.Bones.Select((b,i)=>World(nativeSk,i)).ToArray();var desired=new Dictionary<string,Matrix4x4>();
 for(int i=0;i<nativeSk.Bones.Count;i++){
  string name=nativeSk.Bones[i].Name;int si=sourceSk.Bones.FindIndex(b=>b.Name==name);
  bool moving=name.StartsWith("boneDoor")||name.StartsWith("boneHeadlight")||name.StartsWith("boneWiper")||name=="boneSteeringWheelSpindle"||name.StartsWith("hub")||name.StartsWith("spindle")||name.StartsWith("controlArm_")||name.StartsWith("rotor");
  if(si>=0&&moving){var w=oldWorlds[i];w.Translation=World(sourceSk,si).Translation;desired[name]=w;}
 }
 for(int i=0;i<nativeSk.Bones.Count;i++){var b=nativeSk.Bones[i];var parent=b.ParentId<0?Matrix4x4.Identity:World(nativeSk,b.ParentId);var w=desired.GetValueOrDefault(b.Name,oldWorlds[i]);if(!Matrix4x4.Invert(parent,out var inv))throw new InvalidDataException("Parent singular");b.Matrix=w*inv;}
 Save(flat,Path.Combine(output,"skeleton.modelbin"));
 // FH5 v1.1 palette -> native v1.0 using only a verified native recipe of the same name.
 var palette=VisualRefinement.Entry(native,"ManufacturerColors.bin");var colors=palette.Blobs.OfType<ManufacturerColorsBlob>().Single();var srcColors=VisualRefinement.Entry(source,"ManufacturerColors.bin").Blobs.OfType<ManufacturerColorsBlob>().Single();
 using(var library=ZipFile.OpenRead(Path.Combine(Path.GetDirectoryName(nativeZip)!,"_library/Materials.zip"))){
  var groups=new List<ManufacturerColorGroup>();var nativeGroups=colors.Groups.ToArray();
  foreach(var g in srcColors.Groups){
   var primaries=g.Entries.Where(e=>e.MaterialNames.Contains("Body")).ToArray();var e=primaries.Length==1?primaries[0]:g.Entries.Count==1?g.Entries[0]:null;if(e==null)throw new InvalidDataException("Ambiguous primary paint group");
   string name=Base(e.Path);var recipe=library.Entries.SingleOrDefault(x=>Norm(x.FullName)=="carcolors/"+name);string path;Vector3 preview;
   if(recipe!=null){path=@"game:\media\cars\_library\materials\"+recipe.FullName.Replace('/','\\');preview=e.PreviewColor;}
   else{var closest=nativeGroups.SelectMany(n=>n.Entries).MinBy(n=>Vector3.DistanceSquared(n.PreviewColor,e.PreviewColor))!;path=closest.Path;preview=closest.PreviewColor;}
   groups.Add(new ManufacturerColorGroup{Entries=new(){new ManufacturerColorEntry{MaterialIndexMask=1,PreviewColor=preview,Path=path}}});
  }
  colors.Groups.Clear();colors.Groups.AddRange(groups);
 }
 using(var f=File.Create(Path.Combine(output,"ManufacturerColors.bin")))palette.SerializeConverted(f);
 File.WriteAllText(Path.Combine(output,"palette-report.json"),JsonSerializer.Serialize(colors.Groups.Select(g=>g.Entries.Single()).Select(e=>new{e.Path,rgb=new[]{e.PreviewColor.X,e.PreviewColor.Y,e.PreviewColor.Z}})));
 var templateRows=native.Entries.Where(e=>e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase)).SelectMany(e=>VisualRefinement.Entry(native,e.FullName).Blobs.OfType<MaterialBlob>()).ToArray();
 var templates=templateRows.GroupBy(m=>Base(Shader(m))).ToDictionary(g=>g.Key,g=>g.First());
 using var materialLibrary=ZipFile.OpenRead(Path.Combine(Path.GetDirectoryName(nativeZip)!,"_library/Materials.zip"));
 MaterialBlob Recipe(string entry){
  var template=MaterialBindings.CloneWithId(templateRows[0],0);template.Bundle!.Blobs.OfType<MaterialResourceBlob>().Single().Path=@"game:\media\cars\_library\materials\"+entry.Replace('/','\\');
  var defaults=VisualRefinement.Entry(materialLibrary,entry).Blobs.OfType<MaterialShaderParameterBlob>().Single();var wrapper=new Bundle{VersionMajor=1};wrapper.Blobs.Add(defaults);using var ms=new MemoryStream();wrapper.SerializeConverted(ms);ms.Position=0;template.Bundle.Blobs.RemoveAll(v=>v is MaterialShaderParameterBlob);template.Bundle.Blobs.Add(VisualRefinement.Read(ms).Blobs.OfType<MaterialShaderParameterBlob>().Single());return template;
 }
 MaterialBlob Hydrate(MaterialBlob template,short id){
  string path=Norm(Shader(template));string marker="/_library/materials/";int at=path.IndexOf(marker);
  if(at<0)return MaterialBindings.CloneWithId(template,id);
  string rel=path[(at+marker.Length)..];var entry=materialLibrary.Entries.SingleOrDefault(e=>Norm(e.FullName)==rel);
  if(entry==null)return MaterialBindings.CloneWithId(template,id);
  var hydrated=Recipe(entry.FullName);var defaults=hydrated.Bundle!.Blobs.OfType<MaterialShaderParameterBlob>().Single();
  foreach(var p in Params(template)){int index=defaults.Parameters.ToList().FindIndex(q=>q.NameHash==p.NameHash);if(index>=0)defaults.Parameters[index]=p;else defaults.Parameters.Add(p);}
  return MaterialBindings.CloneWithId(hydrated,id);
 }
 MaterialBlob Pick(string shader){
  string name=Base(shader);
  if(name=="plateus_base.materialbin")return Recipe("license_plates/washington_back.materialbin");
  if(name=="plateus_atlas.materialbin"||name=="plateus_shadow.materialbin")return templates["gls_clear.materialbin"];
  if(templates.TryGetValue(name,out var exact))return exact;
  // Search the full native library, not just the handful of finishes used by the donor.
  string recipe=NativeMaterialLookup.Find(materialLibrary.Entries.Select(e=>e.FullName),name);
  if(recipe!=null)return Recipe(recipe);
  string fallback=shader.Contains("leather")?"blkleather_lgl.materialbin":shader.Contains("fabric")?"fabric_008.materialbin":shader.Contains("glass")?(shader.Contains("colored")?"gls_red.materialbin":"gls_clear.materialbin"):shader.Contains("chrome")?"chrome.materialbin":shader.Contains("metal")?"steel.materialbin":shader.Contains("rubber")?"rubbertrim.materialbin":shader.Contains("plastic")?(shader.Contains("rough")||shader.Contains("rgh")?"blkplastic_rgh_lmgl.materialbin":"blkplastic_lgl.materialbin"):"blkplastic_mgl.materialbin";
  return templates.TryGetValue(fallback,out var choice)?choice:templates["blkplastic_mgl.materialbin"];
 }
 var selection=sourceScene.Scene.NonUpgradableParts.SelectMany(p=>p.Part.Models).ToList();
 foreach(var part in sourceScene.Scene.UpgradableParts){var stock=part.Upgrades.Where(u=>u.IsStock&&u.ParentIsStock).ToArray();if(stock.Length>1)throw new InvalidDataException("Ambiguous stock "+part.Type);var ids=stock.Select(u=>u.Id).ToHashSet();selection.AddRange(stock.SelectMany(u=>u.Models));selection.AddRange(part.SharedModels.Where(s=>s.UpgradeIds.Any(ids.Contains)).Select(s=>s.Model));}
 var models=new List<CarRenderModel>();var reports=new List<object>();var textureRequests=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase);int interior=0;long corners=0;
 foreach(var src in selection.Where(m=>Norm(m.Path).Contains("/exterior/")||Norm(m.Path).Contains("/interior/")).DistinctBy(m=>Norm(m.Path))){
  string path=Norm(src.Path),prefix="/cars/"+sourceMedia.ToLowerInvariant()+"/";int at=path.IndexOf(prefix);if(at<0)throw new InvalidDataException("External shell "+path);string rel=path[(at+prefix.Length)..];if(rel.Split('/').Any(p=>p=="..")||!src.Transform.IsIdentity)throw new InvalidDataException("Unsupported source placement");
  var entry=source.Entries.Single(e=>Norm(e.FullName)==rel);var original=VisualRefinement.Entry(source,entry.FullName);Bundle b;using(var input=File.OpenRead(Path.Combine(convertedRoot,entry.FullName.Replace('/',Path.DirectorySeparatorChar))))b=VisualRefinement.Read(input);
  bool frozen=b.Blobs.OfType<MeshBlob>().Any(m=>m.SkinningElementsCount!=0);if(frozen)SkinBindPose.Prepare(b);
  MeshMaterialTransfer.Restore(original.Blobs.OfType<MeshBlob>().ToArray(),b);
  var materialReport=new List<object>();
  foreach(var current in b.Blobs.OfType<MaterialBlob>().ToArray()){
   short id=MaterialBindings.Id(current);var sm=original.Blobs.OfType<MaterialBlob>().Single(m=>MaterialBindings.Id(m)==id);string sh=Shader(sm);var template=Pick(sh);
   bool tintedPlastic=sh.Contains("plastic")&&!sh.Contains("alpha")&&Params(sm).Any(p=>p.NameHash==0x73A9E2DF&&p.Value is Vector4);
   if(tintedPlastic)template=Recipe(sh.Contains("rough")||sh.Contains("rgh")?"basematerials/coloredplastic_rgh_001.materialbin":"interiorengine/plastic_smooth_colored.materialbin");
   if(Base(sh)=="metal_nonmetalmix.materialbin"&&Params(sm).Any(p=>p.NameHash==0x698CA64F&&p.Value is TextureParameter)){
    template=Recipe("interiorengine/plastic_embossed_alpha.materialbin");
    // Neutral modulation for the source diffuse map; never inherit the native recipe's green preview tint.
    foreach(var p in Params(template).Where(p=>p.NameHash==0xF51639BE&&p.Value is Vector4))p.Value=Vector4.One;
   }
   var replacement=Hydrate(template,id);bool same=Base(sh)==Base(Shader(template));int transferred=0;
   if(same)foreach(var p in Params(replacement)){
    var sp=Params(current).SingleOrDefault(s=>s.NameHash==p.NameHash&&s.Type==p.Type);if(sp==null)continue;
    if(sp.Value is TextureParameter st && p.Value is TextureParameter dt){string texture=Norm(st.Path),marker="/cars/"+sourceMedia.ToLowerInvariant()+"/";int ti=texture.IndexOf(marker);if(ti<0)continue;string tr=texture[(ti+marker.Length)..];var te=source.Entries.SingleOrDefault(e=>Norm(e.FullName)==tr);if(te==null)continue;string target=@"game:\media\cars\"+media.ToLowerInvariant()+@"\source_textures\"+tr.Replace('/','\\');dt.Path=target;textureRequests[te.FullName]=tr;transferred++;}
    else if(sp.Value is float||sp.Value is int||sp.Value is Vector4||sp.Value is bool||sp.Value is Vector2){p.Value=sp.Value;transferred++;}
   }
   // FH5 and FH2 hashes differ for some established diffuse/normal slots.
   // Transfer only a named car-local texture into an existing native texture slot.
   if(same&&!sh.Contains("digitalgauge"))foreach(var p in Params(replacement).Where(p=>p.Value is TextureParameter)){
    string semantic=p.NameHash==0x6DD98CD9?"_diff":p.NameHash==0x8C658791?"_norm":null;if(semantic==null)continue;
    var candidates=Params(current).Where(q=>q.Value is TextureParameter t&&Norm(t.Path).Contains(semantic)).Select(q=>(TextureParameter)q.Value).ToArray();if(candidates.Length!=1)continue;
    var st=candidates[0];string tr=Norm(st.Path),marker="/cars/"+sourceMedia.ToLowerInvariant()+"/";int ti=tr.IndexOf(marker);if(ti<0)continue;tr=tr[(ti+marker.Length)..];var te=source.Entries.SingleOrDefault(e=>Norm(e.FullName)==tr);if(te==null)continue;
    ((TextureParameter)p.Value!).Path=@"game:\media\cars\"+media.ToLowerInvariant()+@"\source_textures\"+tr.Replace('/','\\');textureRequests[te.FullName]=tr;transferred++;
   }
   // Explicit texture semantics also apply to compatible fallback recipes with those slots.
   int semanticTextures=0;
   if(!sh.Contains("digitalgauge"))foreach(var sp in Params(sm).Where(p=>p.Value is TextureParameter)){
    uint? hash=SurfaceSemantics.NativeTexture(sp.NameHash);if(!hash.HasValue)continue;
    var target=Params(replacement).SingleOrDefault(p=>p.NameHash==hash.Value&&p.Value is TextureParameter);if(target==null)continue;
    string texture=Norm(((TextureParameter)sp.Value).Path),marker="/cars/"+sourceMedia.ToLowerInvariant()+"/";int offset=texture.IndexOf(marker);if(offset<0)continue;
    string relative=texture[(offset+marker.Length)..];if(relative.Split('/').Contains(".."))throw new InvalidDataException("Unsafe texture reference");
    var te=source.Entries.SingleOrDefault(e=>Norm(e.FullName)==relative);if(te==null)throw new InvalidDataException("Referenced source texture missing: "+relative);
    ((TextureParameter)target.Value).Path=@"game:\media\cars\"+media.ToLowerInvariant()+@"\source_textures\"+relative.Replace('/','\\');textureRequests[te.FullName]=relative;semanticTextures++;
   }
   int tintTransfers=SurfaceSemantics.Tint(Params(sm),Params(replacement));
   bool plateOverlay=Base(sh) is "plateus_atlas.materialbin" or "plateus_shadow.materialbin";
   if(plateOverlay){var opacity=Params(replacement).SingleOrDefault(p=>p.NameHash==0x40CCF359);if(opacity!=null)opacity.Value=0f;foreach(var draw in b.Blobs.OfType<MeshBlob>().Where(m=>m.MaterialId==id&&m.IsNotShadow)){draw.IsOpaque=false;draw.IsTransparent=true;draw.IsDecal=false;draw.IsAlphaToCoverage=false;}}
   // Native library defaults remain authoritative when newer finish semantics are unknown.
   // Explicit FH5 conventional lamp roles. Scanner state12 has no validated native controller.
   var stateParameter=Params(sm).SingleOrDefault(p=>p.NameHash==0x493073A0||p.NameHash==0x19416CFE);
   if((sh.Contains("lightbulb")||sh.Contains("lights_smooth"))&&stateParameter?.Value is int sourceState&&sourceState!=12){
    int? targetState=sourceState switch{13=>17,69=>0,70=>32,71=>32,1=>1,32=>32,_=>null};
    if(targetState.HasValue){replacement=MaterialBindings.CloneWithId(templates["gls_lightbulb.materialbin"],id);var fp=Params(replacement).Single(p=>p.NameHash==0x493073A0);fp.Value=targetState.Value;
     var sourceColor=Params(sm).FirstOrDefault(p=>(p.NameHash==0x9BCED46E||p.NameHash==0x448306EA)&&p.Value is Vector4)?.Value;var color=sourceColor is Vector4 c?c:Vector4.One;
     if(rel.Contains("secondarylights"))color=sourceState==1?Vector4.One:new Vector4(.58f,.0015f,.0015f,1);
     foreach(var cp in Params(replacement).Where(p=>(p.NameHash==0x9BCED46E||p.NameHash==0x1925D9BF)&&p.Value is Vector4))cp.Value=color;
    }
   }
   // Use a known transparent native recipe for windows rather than importing newer opacity conventions.
   bool window=sh.Contains("glass")&&(rel.Contains("windows")||rel.Contains("interiorwindows"));
   if(window){replacement=MaterialBindings.CloneWithId(templates["gls_clear.materialbin"],id);var op=Params(replacement).SingleOrDefault(p=>p.NameHash==0x40CCF359);if(op!=null)op.Value=.22f;foreach(var mesh in b.Blobs.OfType<MeshBlob>().Where(m=>m.MaterialId==id&&m.IsNotShadow)){mesh.IsOpaque=false;mesh.IsTransparent=true;mesh.IsDecal=false;mesh.IsAlphaToCoverage=false;}}
   b.Blobs[b.Blobs.IndexOf(current)]=replacement;materialReport.Add(new{id,source=sh,target=Shader(replacement),sharedParameters=transferred,semanticTextures,tintTransfers,approximation=true,nativeRecipeNameMatch=same});
  }
  foreach(var d in b.Blobs.OfType<MeshBlob>()){if(d.MaterialId<0&&d.IsNotShadow)d.MaterialId=0;d.MaterialGroups=new(){new short[]{d.MaterialId}};}
  StaticRigidPlacement.Bake(b,nativeSk,true);
  string dest=Path.Combine(output,"source_shell",rel.Replace('/',Path.DirectorySeparatorChar));Save(b,dest);
  using(var verify=File.OpenRead(dest)){var check=VisualRefinement.Read(verify);if(!check.Blobs.OfType<MeshBlob>().Select(m=>m.MaterialId).SequenceEqual(original.Blobs.OfType<MeshBlob>().Select(m=>m.MaterialId)))throw new InvalidDataException("Serialized source material slots differ");}
  GeometryEquivalence.Run(sourceZip,entry.FullName,dest,dest+".geometry.json");using(var doc=JsonDocument.Parse(File.ReadAllText(dest+".geometry.json")))corners+=doc.RootElement.GetProperty("checkedCorners").GetInt64();
  var model=new CarRenderModel{Version=15,Path=@"game:\media\cars\"+media.ToLowerInvariant()+@"\source_shell\"+rel.Replace('/','\\'),Transform=Matrix4x4.Identity,LODDetails=new LODFlags((ushort)(src.LODDetails.Value&127)),DrawGroups=new DrawGroups(src.DrawGroups.Value&127),BoneId=0,BoneName="<root>",SnapToParent=false,AOSwatchPath="",IsInteriorWindshield=src.IsInteriorWindshield,IsLicensePlate=src.IsLicensePlate};model.MaterialIndexes.AddRange(BodyPaintPolicy.Bindings(b));models.Add(model);if(rel.Contains("/interior/"))interior++;
  reports.Add(new{source=rel,lod=src.LODDetails.Value,draw=src.DrawGroups.Value,staticSkin=frozen,materials=materialReport,motionDraws=b.Blobs.OfType<MeshBlob>().Count(m=>nativeSk.Bones[m.RigidBoneIndex].Name!="root")});
 }
 if(models.Count==0||interior==0)throw new InvalidDataException("Missing body or source cabin");
 bool Shell(CarRenderModel m)=>Norm(m.Path).Contains("/exterior/")||Norm(m.Path).Contains("/interior/");
 foreach(var part in scene.Scene.NonUpgradableParts)part.Part.Models.RemoveAll(Shell);
 foreach(var part in scene.Scene.UpgradableParts){part.Upgrades.RemoveAll(u=>!u.IsStock||!u.ParentIsStock);var ids=part.Upgrades.Select(u=>u.Id).ToHashSet();foreach(var u in part.Upgrades)u.Models.RemoveAll(Shell);part.SharedModels.RemoveAll(s=>!s.UpgradeIds.Any(ids.Contains)||Shell(s.Model));}
 scene.Scene.NonUpgradableParts.Single(p=>p.Type.ToString()=="CarBody").Part.Models.AddRange(models);
 using(var f=File.Create(Path.Combine(output,Path.GetFileName(carbin))))scene.Save(f);
 var grannyEntry=native.Entries.Single(e=>e.FullName.EndsWith("_skeleton.gr2",StringComparison.OrdinalIgnoreCase));string granny=Path.Combine(output,"native-skeleton.gr2");using(var f=grannyEntry.Open())using(var o=File.Create(granny))f.CopyTo(o);
 var parsed=new GrannyParserService().Parse(granny);if(!parsed.IsValid||parsed.Skeletons.Count!=1)throw new InvalidDataException("Native skeleton unreadable");var bones=parsed.Skeletons[0].Bones;var worlds=new Matrix4x4[bones.Count];var rows=new List<object>();
 for(int i=0;i<bones.Count;i++){var bone=bones[i];if(bone.ParentIndex>=i)throw new InvalidDataException("Parent ordering");var parent=bone.ParentIndex<0?Matrix4x4.Identity:worlds[bone.ParentIndex];var world=desired.GetValueOrDefault(bone.Name,bone.LocalTransform.ToMatrix()*parent);worlds[i]=world;if(!Matrix4x4.Invert(parent,out var inv)||!Matrix4x4.Invert(world,out var wi))throw new InvalidDataException("Bind singular");rows.Add(new{name=bone.Name,section=bone.SourceSection,localOffset=bone.LocalTransformOffset,inverseOffset=bone.InverseWorldOffset,localBytes=Convert.ToBase64String(Local(world*inv)),inverseBytes=Convert.ToBase64String(Values(wi).SelectMany(BitConverter.GetBytes).ToArray()),world=Values(world)});}
 File.WriteAllText(Path.Combine(output,"bind-plan.json"),JsonSerializer.Serialize(new{bones=rows,motionTargets=desired.Keys},new JsonSerializerOptions{WriteIndented=true}));
 File.WriteAllText(Path.Combine(output,"texture-requests.json"),JsonSerializer.Serialize(textureRequests,new JsonSerializerOptions{WriteIndented=true}));
 File.WriteAllText(Path.Combine(output,"preview-report.json"),JsonSerializer.Serialize(new{status="DONOR_PHYSICS_FH5_DRIVING_PREVIEW_RUNTIME_UNPROVEN",sourceMedia,media,models=models.Count,interiorModels=interior,checkedCorners=corners,retargetedBones=desired.Keys,sourceClips=source.Entries.Where(e=>e.FullName.EndsWith(".gr2",StringComparison.OrdinalIgnoreCase)&&!e.FullName.Contains("skeleton",StringComparison.OrdinalIgnoreCase)).Select(e=>e.FullName),unmappedMovingBones=sourceSk.Bones.Where(b=>(b.Name.StartsWith("bone")||b.Name.Contains("airBrake",StringComparison.OrdinalIgnoreCase))&&!nativeSk.Bones.Any(n=>n.Name==b.Name)).Select(b=>b.Name),parts=reports,limits=new[]{"Native donor physics/audio/mechanical upgrades retained; no FH5 database values invented","Native animation controls at source pivots; runtime directions/range require testing","Pursuit body and scanner sequence not implemented; source skin draws frozen in rest pose","Shared-hash native materials are approximations; source shader behavior not claimed","Source interior model LOD/draw masks retained within supported FH2 bits; dashboard UI remains native"}},new JsonSerializerOptions{WriteIndented=true}));
 }
}
