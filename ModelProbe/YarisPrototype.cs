using System.IO.Compression;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.CarScene;
public static class YarisPrototype {
 static Bundle Load(Stream f){var b=new Bundle();b.Load(f);if(b.Blobs.Any(x=>x.Tag==0xBAD00000))throw new InvalidDataException("Unparsed bundle");return b;}
 static string Shader(MaterialBlob m)=>m.Bundle?.Blobs.OfType<MaterialResourceBlob>().FirstOrDefault()?.Path??"";
 public static void Build(string donorPath,string nativePath,string convertedRoot,string output){
 if(Directory.Exists(output))throw new IOException("Output exists");Directory.CreateDirectory(output);using var donor=ZipFile.OpenRead(donorPath);using var native=ZipFile.OpenRead(nativePath);
 var templates=new Dictionary<string,MaterialBlob>();var previewRules=PreviewMaterials.Load();
 var desired=new Dictionary<string,string>{{"paint","basematerials\\carpaint.materialbin"},{"plastic","basematerials\\blkplastic_rough.materialbin"},{"rubber","basematerials\\rubbertrim.materialbin"},{"metal","basematerials\\steel.materialbin"},{"glass","basematerials\\gls_window.materialbin"},{"windshield","basematerials\\gls_windsheild.materialbin"},{"clear","interiorengine\\gls_clear.materialbin"},{"edge","interiorengine\\gls_edge.materialbin"},{"chrome","basematerials\\chrome.materialbin"}};
 foreach(var e in native.Entries.Where(e=>e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase))){using var ms=new MemoryStream();using(var f=e.Open())f.CopyTo(ms);ms.Position=0;var b=Load(ms);foreach(var m in b.Blobs.OfType<MaterialBlob>())foreach(var pair in desired)if(Shader(m).EndsWith(pair.Value,StringComparison.OrdinalIgnoreCase))templates.TryAdd(pair.Key,m);}
 // Prefer a body-paint template proven by the bonnet test, rather than archive enumeration order.
 var paintEntry=native.Entries.Single(e=>e.FullName.Replace('\\','/').EndsWith("/Hood/hood_a.modelbin",StringComparison.OrdinalIgnoreCase));
 using(var stream=new MemoryStream()){using(var input=paintEntry.Open())input.CopyTo(stream);stream.Position=0;var hood=Load(stream);templates["paint"]=hood.Blobs.OfType<MaterialBlob>().Single(m=>Shader(m).EndsWith(desired["paint"],StringComparison.OrdinalIgnoreCase));}
 if(!templates.ContainsKey("paint")||!templates.ContainsKey("plastic"))throw new InvalidDataException("Missing required native templates");
 SkeletonBlob nativeWheelSkeleton;
 using(var bytes=new MemoryStream()){var we=native.Entries.Single(e=>e.FullName.EndsWith("_wheel_LF.modelbin",StringComparison.OrdinalIgnoreCase)||e.FullName.EndsWith("_WheelLF.modelbin",StringComparison.OrdinalIgnoreCase));using(var wf=we.Open())wf.CopyTo(bytes);bytes.Position=0;nativeWheelSkeleton=Load(bytes).Blobs.OfType<SkeletonBlob>().Single();}
 SkeletonBlob nativeSkeleton;
 using(var stream=new MemoryStream()){var entry=native.Entries.Single(e=>e.FullName.EndsWith("_skeleton.modelbin",StringComparison.OrdinalIgnoreCase));using(var f=entry.Open())f.CopyTo(stream);stream.Position=0;nativeSkeleton=Load(stream).Blobs.OfType<SkeletonBlob>().Single();}
 var scene=new CarbinFile();using(var f=File.OpenRead(Path.Combine(convertedRoot,"TOY_YarisGR_21.carbin")))scene.Load(f);
 // Freeze stock visual parts; this prototype does not claim upgrade compatibility.
 foreach(var part in scene.Scene.UpgradableParts){var stocks=part.Upgrades.Where(u=>u.IsStock && (u.CarBodyId<0 || u.ParentIsStock)).ToArray();if(stocks.Length>1)throw new InvalidDataException("Ambiguous stock body branch for "+part.Type);if(stocks.Length==0)continue;var ids=stocks.Select(u=>u.Id).ToHashSet();var models=stocks.SelectMany(u=>u.Models).Concat(part.SharedModels.Where(m=>m.UpgradeIds.Any(ids.Contains)).Select(m=>m.Model)).Distinct().ToList();scene.Scene.NonUpgradableParts.Add(new PartEntry{Type=part.Type,Part=new Part{Version=2,Type=part.Type,Models=models,Bounds=stocks[0].Bounds}});}
 scene.Scene.UpgradableParts.Clear();scene.Scene.Ordinal=3629;scene.Scene.MediaName="ZZ_RegistrationProbe_95";
 string Prefix="game:\\media\\cars\\toy_yarisgr_21\\";string Dest="game:\\media\\cars\\zz_registrationprobe_95\\prototype_yaris\\";
 string Relative(string path){if(!path.StartsWith(Prefix,StringComparison.OrdinalIgnoreCase))throw new InvalidDataException("External model dependency: "+path);return path.Substring(Prefix.Length).Replace('\\',Path.DirectorySeparatorChar);}
 var all=scene.Scene.NonUpgradableParts.SelectMany(p=>p.Part.Models).ToArray();var required=all.Select(m=>m.Path).Append(scene.Scene.SkeletonPath).Distinct(StringComparer.OrdinalIgnoreCase).ToArray();var rows=new List<object>();
 foreach(var path in required){var rel=Relative(path);var entry=donor.Entries.SingleOrDefault(e=>e.FullName.Replace('\\','/').Equals(rel.Replace('\\','/'),StringComparison.OrdinalIgnoreCase))??throw new InvalidDataException("Missing source model "+rel);
 using var ms=new MemoryStream();using(var f=entry.Open())f.CopyTo(ms);ms.Position=0;var source=Load(ms);var convertedFile=Path.Combine(convertedRoot,entry.FullName.Replace('\\',Path.DirectorySeparatorChar));using var file=File.OpenRead(convertedFile);var target=Load(file);
 foreach(var skel in target.Blobs.OfType<SkeletonBlob>()){skel.VersionMajor=0;skel.VersionMinor=0;skel.AttributeData=Array.Empty<byte>();skel.AttributeEntries=Array.Empty<ulong>();}
 var sourceMeshes=source.Blobs.OfType<MeshBlob>().ToArray();var targetMeshes=target.Blobs.OfType<MeshBlob>().ToArray();object positions=null;if(sourceMeshes.Length>0)positions=PositionRepair.Apply(source,target,null);
 int materialCount=target.Blobs.OfType<MaterialBlob>().Count();
 for(int i=0;i<targetMeshes.Length;i++){
 short id=sourceMeshes[i].MaterialId;
 // Diagnostic approximation: FH6 material-less meshes cannot enter FH2 colour setup with -1.
 // Use the first existing native template; this does not claim faithful shadow/material semantics.
 if(id<0){if(materialCount==0)throw new InvalidDataException("Material-less mesh has no diagnostic template");id=0;}
 if(id>=materialCount)throw new InvalidDataException("Mesh material index exceeds model material table");
 targetMeshes[i].MaterialId=id;targetMeshes[i].MaterialGroups=new(){new short[]{id}};
 }
 var materialDecisions=new List<object>();for(int i=0;i<target.Blobs.Count;i++)if(target.Blobs[i] is MaterialBlob material){var shader=Shader(material).ToLowerInvariant();var choice=PreviewMaterials.Choose(shader,previewRules);string kind=choice.target;if(!templates.ContainsKey(kind))throw new InvalidDataException("Required native preview template missing: "+kind);target.Blobs[i]=MaterialBindings.CloneWithId(templates[kind],MaterialBindings.Id(material));materialDecisions.Add(new{sourceShader=shader,status=choice.status,reason=choice.reason,template=kind,targetShader=Shader(templates[kind]),fidelity="diagnostic_native_default_approximation_all_source_parameters_omitted"});}
 if(entry.FullName.Contains("/Wheels/",StringComparison.OrdinalIgnoreCase)||entry.FullName.Contains("\\Wheels\\",StringComparison.OrdinalIgnoreCase))StockWheelPreview.RemapSkeleton(source,target,nativeWheelSkeleton);
 else if(entry.FullName.Replace('\\','/').Contains("/Brakes/",StringComparison.OrdinalIgnoreCase)){
 var role=System.Text.RegularExpressions.Regex.Match(entry.FullName,@"(caliper|rotor)(LF|LR|RF|RR)_",System.Text.RegularExpressions.RegexOptions.IgnoreCase).Value;
 if(string.IsNullOrEmpty(role))throw new InvalidDataException("Unknown brake role");
 var ne=native.Entries.Single(e=>e.FullName.Replace('\\','/').Contains("/Brakes/",StringComparison.OrdinalIgnoreCase)&&e.FullName.Contains(role,StringComparison.OrdinalIgnoreCase)&&e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase));using var bs=new MemoryStream();using(var bf=ne.Open())bf.CopyTo(bs);bs.Position=0;StockWheelPreview.RemapSkeleton(source,target,Load(bs).Blobs.OfType<SkeletonBlob>().Single());
 }
 else StaticRigidPlacement.Bake(target,nativeSkeleton);
 MaterialBindings.Validate(target);
 var dest=Path.Combine(output,"prototype_yaris",rel);Directory.CreateDirectory(Path.GetDirectoryName(dest));using(var f=File.Create(dest))target.SerializeConverted(f);using(var f=File.OpenRead(dest)){var check=Load(f);var beforeBones=target.Blobs.OfType<SkeletonBlob>().SelectMany(s=>s.Bones.Select(b=>new{b.Name,b.ParentId,b.FirstChildIndex,b.NextIndex,b.Matrix})).ToArray();var afterBones=check.Blobs.OfType<SkeletonBlob>().SelectMany(s=>s.Bones.Select(b=>new{b.Name,b.ParentId,b.FirstChildIndex,b.NextIndex,b.Matrix})).ToArray();if(!beforeBones.SequenceEqual(afterBones)||check.Blobs.OfType<SkeletonBlob>().Any(s=>s.VersionMajor!=0||s.VersionMinor!=0))throw new InvalidDataException("FH2 skeleton roundtrip mismatch");if(check.Blobs.OfType<MeshBlob>().Count()!=targetMeshes.Length)throw new InvalidDataException("Mesh count changed");if(!check.Blobs.OfType<VertexBufferBlob>().Select(v=>Convert.ToHexString(v.Header.GetRawData())).SequenceEqual(target.Blobs.OfType<VertexBufferBlob>().Select(v=>Convert.ToHexString(v.Header.GetRawData()))))throw new InvalidDataException("Saved vertex buffers changed");}
 rows.Add(new{entry=rel,meshes=targetMeshes.Length,staticRigidPlacement=targetMeshes.Length>0&&targetMeshes.All(m=>m.SkinningElementsCount==0),unresolvedSkinning=targetMeshes.Any(m=>m.SkinningElementsCount!=0),positions,materials=materialDecisions});
 }
 foreach(var m in all){m.Path=Dest+m.Path.Substring(Prefix.Length);m.AOSwatchPath="";m.AOMapInfos.Clear();m.MaterialOverrides.Clear();m.MaterialIndexes.Clear();m.MaterialIndexes.Add(new MaterialIndexEntry{Key="carpaint",Value=4});}
 scene.Scene.SkeletonPath=Dest+scene.Scene.SkeletonPath.Substring(Prefix.Length);using(var f=File.Create(Path.Combine(output,"ZZ_RegistrationProbe_95.carbin")))scene.Save(f);
 File.WriteAllText(Path.Combine(output,"report.json"),JsonSerializer.Serialize(new{scope="static stock Yaris visual prototype; native material defaults, Corrado physics and animations; upgrades not validated",models=rows,parts=scene.Scene.NonUpgradableParts.Count,unvalidated=true},new JsonSerializerOptions{WriteIndented=true}));
 }
}

