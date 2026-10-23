using ForzaTools.Bundles.Metadata;
using System.IO.Compression;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTechStudio.Services;
using ForzaTools.CarScene;
if(args.Length==5 && args[0]=="--stage-digital-gauges"){DigitalGaugePass.Stage(args[1],args[2],args[3],args[4]);return 0;}
if(args.Length==1 && args[0]=="--test-digital-gauges"){DigitalGaugePass.Test();return 0;}
if(args.Length==3 && args[0]=="--instrument-material-audit"){GaugeControllerPass.MaterialAudit(args[1],args[2]);return 0;}
if(args.Length==5 && args[0]=="--stage-gauge-controllers"){GaugeControllerPass.Stage(args[1],args[2],args[3],args[4]);return 0;}
if(args.Length==1 && args[0]=="--test-gauge-controllers"){GaugeControllerPass.Test();return 0;}
if(args.Length==3 && args[0]=="--uv-layout-audit"){UvPreservation.Survey(args[1],args[2]);return 0;}
if(args.Length==4 && args[0]=="--stage-surface-participation"){SceneSurfacePass.Stage(args[1],args[2],args[3]);return 0;}
if(args.Length==1 && args[0]=="--test-surface-participation"){SceneSurfacePass.Test();return 0;}
if(args.Length==1 && args[0]=="--test-source-uv"){UvPreservation.Test();return 0;}
if(args.Length==3 && args[0]=="--dirt-flags"){UvPreservation.Flags(args[1],args[2]);return 0;}
if(args.Length==1 && args[0]=="--test-source-ao"){SourceAmbientOcclusion.Test();return 0;}
if(args.Length==4 && args[0]=="--stage-source-ao"){SourceAmbientOcclusion.Stage(args[1],args[2],args[3]);return 0;}
if(args.Length==3 && args[0]=="--ao-audit"){AmbientOcclusionAudit.Run(args[1],args[2]);return 0;}
if(args.Length==5 && args[0]=="--driver-alignment-plan"){DriverAlignmentPass.Plan(args[1],args[2],args[3],args[4]);return 0;}
if(args.Length==4 && args[0]=="--validate-driver-clip"){DriverAlignmentPass.Validate(args[1],args[2],args[3]);return 0;}
if(args.Length==1 && args[0]=="--test-driver-alignment"){DriverAlignmentPass.Test();return 0;}
if(args.Length==1 && args[0]=="--test-wheel-material-roles"){StockWheelPreview.TestMaterialRoles();return 0;}
if(args.Length==1 && args[0]=="--test-source-palettes"){SourcePaletteCodec.Test();return 0;}
if(args.Length==1 && args[0]=="--test-automatic-lamps"){AutomaticLampMaterials.Test();return 0;}
if(args.Length==5 && args[0]=="--stage-automatic-lamps"){AutomaticLampMaterials.Stage(args[1],args[2],args[3],args[4]);return 0;}
if(args.Length==1 && args[0]=="--test-visual-selections"){SelectionVisualGraph.Test();return 0;}
if(args.Length==1 && args[0]=="--test-source-visual-part"){SourceVisualGraph.Test();return 0;}
if(args.Length==1 && args[0]=="--test-owned-references"){NativeSceneClone.TestOwnedReferences();return 0;}
if(args.Length==1 && args[0]=="--conversion-capabilities"){Console.WriteLine(JsonSerializer.Serialize(new{schemaVersion=1,automaticParts=true,sourceStockWheels=true,staticSkinApproximation=true,driverHipsTranslation=true,bodyKitGraph=true,bodyKitStockAlias=true,sourceAoAlpha=true,sourceAoScalar=true,sourceUvChannels=true,sourceSurfaceParticipation=true,nativeAnalogGauges=true,nativeDigitalGauges=true,completeVisualSelections=true,automaticLampMaterials=true}));return 0;}
if(args.Length==4 && args[0]=="--interior-material-delta"){Fh5MaterialRepair.Stage(args[1],args[2],args[3]);return 0;}
if(args.Length==1 && args[0]=="--test-surface-semantics"){SurfaceSemantics.Test();return 0;}
if(args.Length==1 && args[0]=="--test-native-material-lookup"){NativeMaterialLookup.Test();return 0;}
if(args.Length==5 && args[0]=="--finish-tint"){FinishTintPass.Stage(args[1],args[2],args[3],args[4]);return 0;}
if(args.Length==3 && args[0]=="--cockpit-detail"){CockpitLod.Stage(args[1],args[2]);return 0;}
if(args.Length==1 && args[0]=="--test-cockpit-detail"){CockpitLod.Test();return 0;}
if(args.Length==3 && args[0]=="--parameter-table"){using var f=File.OpenRead(args[1]);var b=VisualRefinement.Read(f);File.WriteAllText(args[2],JsonSerializer.Serialize(b.Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters).Select(p=>new{hash=p.NameHash.ToString("X8"),type=p.Type,value=p.Value?.ToString(),texture=p.Value is TextureParameter t?t.Path:null}),new JsonSerializerOptions{WriteIndented=true}));return 0;}
if(args.Length==1 && args[0]=="--test-mesh-material-transfer"){MeshMaterialTransfer.Test();return 0;}
if(args.Length==4 && args[0]=="--restore-material-slots"){MeshMaterialTransfer.Stage(args[1],args[2],args[3]);return 0;}
if(args.Length==6 && args[0]=="--fh5-driving-preview"){Fh5DrivingPreview.Stage(args[1],args[2],args[3],args[4],args[5]);return 0;}
if(args.Length==3 && args[0]=="--steering-cockpit"){using var f=File.OpenRead(args[1]);var b=VisualRefinement.Read(f);int bit=CockpitLod.DetailBit(b.Blobs.OfType<MeshBlob>().Where(m=>m.IsNotShadow).Select(m=>m.LODFlags));if(bit==0)throw new InvalidDataException("No detailed wheel draws");b.Blobs.RemoveAll(v=>v is MeshBlob m&&(m.LODFlags&bit)==0);foreach(var m in b.Blobs.OfType<MeshBlob>())m.LODFlags=127;foreach(var h in b.Blobs.OfType<ModelBlob>()){h.MeshCount=(ushort)b.Blobs.OfType<MeshBlob>().Count();h.LODFlags=127;h.MinLOD=0;h.MaxLOD=6;}MaterialBindings.Validate(b);using var o=File.Create(args[2]);b.SerializeConverted(o);return 0;}
if(args.Length==4 && args[0]=="--add-source-steering"){
 var c=new CarbinFile();using(var f=File.OpenRead(args[1]))c.Load(f);string media=c.Scene.MediaName;var body=c.Scene.NonUpgradableParts.Single(p=>p.Type.ToString()=="CarBody");
 if(body.Part.Models.Any(m=>m.Path.EndsWith("steeringwheel_a.modelbin",StringComparison.OrdinalIgnoreCase)))throw new InvalidDataException("Steering model already registered");
 using var z=ZipFile.OpenRead(args[2]);var source=new CarbinFile();using(var f=z.Entries.Single(e=>e.FullName.EndsWith(".carbin",StringComparison.OrdinalIgnoreCase)).Open())source.Load(f);
 var sourceModel=source.Scene.NonUpgradableParts.SelectMany(p=>p.Part.Models).Concat(source.Scene.UpgradableParts.SelectMany(p=>p.Upgrades.SelectMany(u=>u.Models))).Single(m=>m.Path.EndsWith("steeringwheel_a.modelbin",StringComparison.OrdinalIgnoreCase));
 string wheelRelative=NativeWindowRecovery.SafeRelative(z.Entries.Single(e=>e.FullName.EndsWith("/steeringwheel_a.modelbin",StringComparison.OrdinalIgnoreCase)).FullName);
 foreach(var pair in new[]{(prefix:"source_shell/",draw:sourceModel.DrawGroups.Value&~34),(prefix:"cockpit_detail/source_shell/",draw:sourceModel.DrawGroups.Value&34)})if(pair.draw!=0){body.Part.Models.Add(new CarRenderModel{Version=15,Path=@"game:\media\cars\"+media.ToLowerInvariant()+"\\"+pair.prefix.Replace('/','\\')+wheelRelative.Replace('/','\\'),Transform=System.Numerics.Matrix4x4.Identity,LODDetails=new LODFlags(127),DrawGroups=new DrawGroups(pair.draw),BoneName="<root>",BoneId=0});}
 using(var f=File.Create(args[3]))c.Save(f);return 0;
}
if(args.Length==6 && args[0]=="--steering-recovery"){SteeringRecovery.Stage(args[1],args[2],args[3],args[4],args[5]);return 0;}
if(args.Length==6 && args[0]=="--source-visual-graph"){SourceVisualGraph.Stage(args[1],args[2],args[3],args[4],args[5]);return 0;}
if(args.Length==3 && args[0]=="--source-upgrade-inventory"){
 var c=new CarbinFile();using(var f=File.OpenRead(args[1]))c.Load(f);
 File.WriteAllText(args[2],JsonSerializer.Serialize(new{ordinal=c.Scene.Ordinal,media=c.Scene.MediaName,parts=c.Scene.UpgradableParts.Select(p=>new{type=p.Type.ToString(),upgrades=p.Upgrades.Select(u=>new{u.Id,u.CarBodyId,u.Level,u.IsStock,u.ParentIsStock,models=u.Models.Select(m=>new{m.Path,m.BoneName,m.BoneId,draw=m.DrawGroups.Value,lod=m.LODDetails.Value})}),shared=p.SharedModels.Select(s=>new{s.UpgradeIds,s.Model.Path})})},new JsonSerializerOptions{WriteIndented=true}));return 0;
}
if(args.Length==4 && args[0]=="--prune-visual-choices"){VisualChoicePruning.Stage(args[1],args[2],args[3]);return 0;}
if(args.Length==5 && args[0]=="--wheel-flat-finish"){WheelFinishRecovery.Flatten(args[1],args[2],short.Parse(args[3]),args[4]);return 0;}
if(args.Length==5 && args[0]=="--wheel-finish-recovery"){WheelFinishRecovery.Stage(args[1],args[2],args[3],args[4]);return 0;}
if(args.Length==1 && args[0]=="--test-fh5-layout-ids"){NormalRepair.TestFh5LayoutIds();return 0;}
string probeSourceGame="FH6";
if(args.Length==5 && args[0]=="--probe-source-models"){
 if(args[1] is not ("FH5" or "FH6"))throw new InvalidDataException("Explicit supported source game FH5 or FH6 required");
 probeSourceGame=args[1];args=new[]{args[2],args[3],args[4]};
}
if(args.Length==6 && args[0]=="--stage-bindpose-part"){SkinBindPose.Stage(args[1],args[2],args[3],args[4],args[5]);return 0;}
if(args.Length==5 && args[0]=="--native-window-recovery"){NativeWindowRecovery.Build(args[1],args[2],args[3],args[4]);return 0;}
if(args.Length==5 && args[0]=="--native-lamp-recovery"){NativeLampRecovery.Build(args[1],args[2],args[3],args[4]);return 0;}
if(args.Length==5 && args[0]=="--native-front-lamp-recovery"){NativeLampRecovery.Build(args[1],args[2],args[3],args[4],true);return 0;}
if(args.Length==1 && args[0]=="--test-native-surface-guards"){NativeLampRecovery.Test();return 0;}
if(args.Length==2 && args[0]=="--lamp-feedback-plan"){LampFeedbackRecovery.Stage(args[1]);return 0;}
if(args.Length==1 && args[0]=="--test-preview-materials"){PreviewMaterials.Test();return 0;}
if(args.Length==1 && args[0]=="--test-skin-bindpose"){SkinBindPose.Test();return 0;}
if(args.Length==5 && args[0]=="--skin-bindpose-probe"){PartProbe.Build(args[1],args[2],args[3],args[4],true);return 0;}
if(args.Length==4 && args[0]=="--skinning-audit"){
 using var z=ZipFile.OpenRead(args[1]);var rows=new List<object>();foreach(var e in z.Entries.Where(e=>e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase)&&e.FullName.Contains(args[2],StringComparison.OrdinalIgnoreCase))){var b=VisualRefinement.Entry(z,e.FullName);rows.Add(new{model=e.FullName,meshes=b.Blobs.OfType<MeshBlob>().Select(m=>new{m.SkinningElementsCount,m.SkinningDataBufferIndex,m.RigidBoneIndex,m.VertexLayoutIndex,m.IndexCount}),layouts=b.Blobs.OfType<VertexLayoutBlob>().Select(l=>l.Elements.Select(v=>new{semantic=l.SemanticNames[v.SemanticNameIndex],v.SemanticIndex,v.InputSlot,v.AlignedByteOffset,format=(int)v.Format})),buffers=b.Blobs.OfType<VertexBufferBlob>().Select(v=>new{bytes=v.Header.GetRawData().Length,v.Header.Stride}),skins=b.Blobs.OfType<SkinBufferBlob>().Select(v=>new{id=v.Metadatas.OfType<ForzaTools.Bundles.Metadata.IdentifierMetadata>().Single().Id,v.Header.Stride,v.Header.Length,v.Header.SubElementCount,format=(int)v.Header.Format,bytes=v.Header.GetRawData().Length,sample=Convert.ToHexString(v.Header.GetRawData().Take(64).ToArray()),uniqueElements=Enumerable.Range(0,v.Header.Length).Select(i=>Convert.ToHexString(v.Header.GetRawData().AsSpan(i*v.Header.Stride,v.Header.Stride))).Distinct().Take(24)}),bones=b.Blobs.OfType<SkeletonBlob>().SelectMany(s=>s.Bones.Select(v=>new{v.Name,v.ParentId}))});}File.WriteAllText(args[3],JsonSerializer.Serialize(rows,new JsonSerializerOptions{WriteIndented=true}));return 0;}
if(args.Length==7 && args[0]=="--auto-visual"){AutoVisualPass.Run(args[1],args[2],args[3],args[4],args[5],args[6]);return 0;}
if(args.Length==1 && args[0]=="--test-body-paint"){BodyPaintPolicy.Test();return 0;}
if(args.Length==5 && args[0]=="--repair-shell-surfaces"){ShellSurfacePass.Run(args[1],args[2],args[3],args[4]);return 0;}
if(args.Length==4 && args[0]=="--surface-bindings"){
 using var z=ZipFile.OpenRead(args[1]);var rows=new List<object>();
 foreach(var e in z.Entries.Where(e=>e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase)&&e.FullName.Contains(args[2],StringComparison.OrdinalIgnoreCase))){
 var b=VisualRefinement.Entry(z,e.FullName);
 rows.Add(new{path=e.FullName,materials=b.Blobs.OfType<MaterialBlob>().Select((m,i)=>new{position=i,id=MaterialBindings.Id(m),shader=m.Bundle?.Blobs.OfType<MaterialResourceBlob>().FirstOrDefault()?.Path,names=m.Metadatas.OfType<ForzaTools.Bundles.Metadata.NameMetadata>().Select(n=>n.Name)}),meshes=b.Blobs.OfType<MeshBlob>().Select(m=>new{m.MaterialId,m.MaterialIds,m.MaterialGroups,m.IsOpaque,m.IsTransparent,m.IsDecal,m.IsAlphaToCoverage,m.IsShadow,m.IsNotShadow,m.LODFlags})});}
 File.WriteAllText(args[3],JsonSerializer.Serialize(rows,new JsonSerializerOptions{WriteIndented=true}));return 0;}
if(args.Length==2 && args[0]=="--manufacturer-palette-pass"){ManufacturerPalettePass.Build(args[1]);return 0;}
if(args.Length==3 && args[0]=="--manufacturer-colors"){var colors=SourcePaletteCodec.Read(args[1]);File.WriteAllText(args[2],JsonSerializer.Serialize(new{version=new[]{colors.VersionMajor,colors.VersionMinor},colors.Groups,trailingBytes=colors.Fh6TrailingBytes.Length},new JsonSerializerOptions{WriteIndented=true,IncludeFields=true}));return 0;}
if(args.Length==5 && args[0]=="--pc-texture-from-dds"){ShellAudit.TextureFromDds(args[1],args[2],args[3],args[4]);return 0;}
if(args.Length==7 && args[0]=="--probe-material"){ShellAudit.ProbeMaterial(args[1],short.Parse(args[2]),args[3],args[4],short.Parse(args[5]),args[6]);return 0;}
if(args.Length==4 && args[0]=="--shell-mesh-audit"){ShellAudit.Run(args[1],args[2],args[3]);return 0;}
if(args.Length==5 && args[0]=="--stage-rigid-assembly"){NativeSceneClone.StageShell(args[1],args[2],args[3],args[4],true);return 0;}
if(args.Length==5 && args[0]=="--stage-rigid-shell"){NativeSceneClone.StageShell(args[1],args[2],args[3],args[4]);return 0;}
if(args.Length==5 && args[0]=="--repair-part-paint"){NativeSceneClone.RepairPaint(args[1],args[2],args[3],args[4]);return 0;}
if(args.Length==4 && args[0]=="--verify-native-assets"){NativeSceneClone.VerifyAssets(args[1],args[2],args[3]);return 0;}
if(args.Length==3 && args[0]=="--texture-hashes"){using var f=File.OpenRead(args[1]);var b=VisualRefinement.Read(f);File.WriteAllText(args[2],JsonSerializer.Serialize(b.Blobs.OfType<MaterialBlob>().Where(m=>m.Bundle!=null).SelectMany(m=>m.Bundle.Blobs.OfType<MaterialShaderParameterBlob>()).SelectMany(g=>g.Parameters).Where(p=>p.Value is TextureParameter).Select(p=>new{p.VersionMajor,path=((TextureParameter)p.Value).Path,hash=((TextureParameter)p.Value).PathHash})));return 0;}

if(args.Length==5 && args[0]=="--rebase-native-assets"){NativeSceneClone.RebaseAssets(args[1],args[2],args[3],args[4]);return 0;}

if(args.Length==4 && args[0]=="--clone-native-scene"){NativeSceneClone.Build(args[1],args[2],args[3]);return 0;}
if(args.Length==3 && args[0]=="--animation-info"){var r=new GrannyParserService().Parse(args[1]);File.WriteAllText(args[2],JsonSerializer.Serialize(r.Animations.Select(a=>new{a.Name,a.Duration,a.DurationSection,a.DurationOffset,a.TimeStep,a.DefaultLoopCount})));return r.IsValid?0:1;}
if(args.Length==5 && args[0]=="--finishing-pass"){FinishingPass.Build(args[1],args[2],args[3],args[4]);return 0;}
if(args.Length==3 && args[0]=="--scene-render-audit"){var c=new CarbinFile();using(var f=File.OpenRead(args[1]))c.Load(f);var rows=c.Scene.NonUpgradableParts.SelectMany(p=>p.Part.Models.Select(m=>new{scope="fixed:"+p.Type,upgrade=-1,body=-1,model=m})).Concat(c.Scene.UpgradableParts.SelectMany(p=>p.Upgrades.SelectMany(u=>u.Models.Select(m=>new{scope="upgrade:"+p.Type,upgrade=u.Id,body=u.CarBodyId,model=m}))));File.WriteAllText(args[2],JsonSerializer.Serialize(rows,new JsonSerializerOptions{WriteIndented=true,IncludeFields=true}));return 0;}
if(args.Length==4 && args[0]=="--final-interior-pass"){FinalInteriorPass.Build(args[1],args[2],args[3]);return 0;}
if(args.Length==5 && args[0]=="--verify-wheel-flip"){GeometryEquivalence.Run(args[1],args[2],args[3],args[4],true);return 0;}
if(args.Length==7 && args[0]=="--cockpit-motion-pass"){MotionPass.Build(args[1],args[2],args[3],args[4],args[5],args[6],true);return 0;}
if(args.Length==4 && args[0]=="--indicator-region-pass"){IndicatorRegionPass.Build(args[1],args[2],args[3]);return 0;}
if(args.Length==5 && args[0]=="--automatic-part-probe"){PartProbe.Build(args[1],args[2],args[3],args[4],automatic:true);return 0;}
if(args.Length==6 && args[0]=="--convert-source-wheel"){StockWheelPreview.ConvertSource(args[1],args[2],args[3],args[4],args[5]);return 0;}
if(args.Length==5 && args[0]=="--part-probe"){PartProbe.Build(args[1],args[2],args[3],args[4]);return 0;}
if(args.Length==7 && args[0]=="--motion-pass"){MotionPass.Build(args[1],args[2],args[3],args[4],args[5],args[6]);return 0;}
if(args.Length==3 && args[0]=="--screen-indicator-pass"){ScreenIndicatorPass.Build(args[1],args[2]);return 0;}
if(args.Length==6 && args[0]=="--upgrade-graph-pass"){UpgradeGraphPass.Build(args[1],args[2],args[3],args[4],args[5]);return 0;}
if(args.Length==6 && args[0]=="--lamp-glass-pass"){LampGlassPass.Build(args[1],args[2],args[3],args[4],args[5]);return 0;}
if(args.Length==6 && args[0]=="--correction-pass"){CorrectionPass.Build(args[1],args[2],args[3],args[4],args[5]);return 0;}
if(args.Length==5 && args[0]=="--day6-pass"){Day6Pass.Build(args[1],args[2],args[3],args[4]);return 0;}
if(args.Length==5 && args[0]=="--finish-tint"){FinishTintPass.Stage(args[1],args[2],args[3],args[4]);return 0;}
if(args.Length==3 && args[0]=="--cockpit-detail"){CockpitLod.Stage(args[1],args[2]);return 0;}
if(args.Length==1 && args[0]=="--test-cockpit-detail"){CockpitLod.Test();return 0;}
if(args.Length==3 && args[0]=="--parameter-table"){using var f=File.OpenRead(args[1]);var b=VisualRefinement.Read(f);File.WriteAllText(args[2],JsonSerializer.Serialize(b.Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters).Select(p=>new{hash=p.NameHash.ToString("X8"),type=p.Type.ToString(),value=p.Value?.ToString(),texture=p.Value is TextureParameter t?t.Path:null})));return 0;}
if(args.Length==3 && args[0]=="--draw-detail"){using var f=File.OpenRead(args[1]);var b=VisualRefinement.Read(f);File.WriteAllText(args[2],JsonSerializer.Serialize(new{headers=b.Blobs.OfType<ModelBlob>(),meshes=b.Blobs.OfType<MeshBlob>()},new JsonSerializerOptions{IncludeFields=true,WriteIndented=true}));return 0;}
if(args.Length==3 && args[0]=="--scene-parts"){var sc=new CarbinFile();using(var f=File.OpenRead(args[1]))sc.Load(f);File.WriteAllText(args[2],JsonSerializer.Serialize(sc.Scene.NonUpgradableParts.Select(p=>new{type=(uint)p.Type,name=p.Type.ToString(),models=p.Part.Models.Select(m=>new{m.Path,m.DrawGroups.Value,lod=m.LODDetails.Value,m.BoneName,m.BoneId,m.IsInteriorWindshield})}),new JsonSerializerOptions{WriteIndented=true}));return 0;}
if(args.Length==5 && args[0]=="--window-mirror-pass"){WindowMirrorPass.Build(args[1],args[2],args[3],args[4]);return 0;}
if(args.Length==6 && args[0]=="--resize-ui-blocks"){VisualRefinement.ResizeUiBlocks(args[1],args[2],args[3],uint.Parse(args[4]),uint.Parse(args[5]));return 0;}
if(args.Length==7 && args[0]=="--visual-refinement"){VisualRefinement.Build(args[1],args[2],args[3],args[4],args[5],args[6]);return 0;}
if(args.Length==5 && args[0]=="--feedback-refinement-pass"){FeedbackRefinementPass.Build(args[1],args[2],args[3],args[4]);return 0;}
if(args.Length==4 && args[0]=="--native-param-audit"){using var z=ZipFile.OpenRead(args[1]);var b=VisualRefinement.Entry(z,args[2]);File.WriteAllText(args[3],JsonSerializer.Serialize(b.Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters).Select(p=>new{hash=p.NameHash.ToString("X8"),type=p.Type.ToString(),value=p.Value?.ToString(),texture=p.Value is TextureParameter t?t.Path:null}),new JsonSerializerOptions{WriteIndented=true}));return 0;}
if(args.Length==3 && args[0]=="--material-table"){using var f=File.OpenRead(args[1]);var b=VisualRefinement.Read(f);File.WriteAllText(args[2],JsonSerializer.Serialize(b.Blobs.OfType<MaterialBlob>().Select(m=>new{id=MaterialBindings.Id(m),shader=m.Bundle?.Blobs.OfType<MaterialResourceBlob>().FirstOrDefault()?.Path,parameters=m.Bundle?.Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters).Select(p=>new{hash=p.NameHash.ToString("X8"),value=p.Value?.ToString(),texture=p.Value is TextureParameter t?t.Path:null})}),new JsonSerializerOptions{WriteIndented=true}));return 0;}
if(args.Length==4 && args[0]=="--pc-texture-dds"){VisualRefinement.Dds(args[1],args[2],args[3]);return 0;}
if(args.Length==3 && args[0]=="--visual-meshes"){VisualRefinement.Meshes(args[1],args[2]);return 0;}
if(args.Length==5 && args[0]=="--feedback-pass"){FeedbackPass.Build(args[1],args[2],args[3],args[4]);return 0;}
if(args.Length==5 && args[0]=="--integration-pass"){IntegrationPass.Build(args[1],args[2],args[3],args[4]);return 0;}
if(args.Length==4 && args[0]=="--opaque-dashboard"){InteriorGlassFix.Run(args[1],args[2],args[3]);return 0;}
if(args.Length==3 && args[0]=="--lamp-audit"){LampAudit.Run(args[1],args[2]);return 0;}
if(args.Length==4 && args[0]=="--granny-bind-plan"){AnimationBindPlan.Build(args[1],args[2],args[3]);return 0;}
if(args.Length==3 && args[0]=="--motion-curve-audit"){var r=new GrannyParserService().Parse(args[1]);File.WriteAllText(args[2],JsonSerializer.Serialize(r.Animations.SelectMany(a=>a.TrackGroups).SelectMany(g=>g.TransformTracks),new JsonSerializerOptions{WriteIndented=true,NumberHandling=System.Text.Json.Serialization.JsonNumberHandling.AllowNamedFloatingPointLiterals}));return r.IsValid?0:1;}
if(args.Length==3 && args[0]=="--driver-seat-audit"){var r=new GrannyParserService().Parse(args[1]);var tracks=r.Animations.SelectMany(a=>a.TrackGroups).SelectMany(g=>g.TransformTracks).Where(t=>t.Name=="Hips").Select(t=>new{t.Name,t.PositionCurve});File.WriteAllText(args[2],JsonSerializer.Serialize(new{r.IsValid,tracks},new JsonSerializerOptions{WriteIndented=true,NumberHandling=System.Text.Json.Serialization.JsonNumberHandling.AllowNamedFloatingPointLiterals}));return r.IsValid?0:1;}
if(args.Length==3 && args[0]=="--granny-audit"){var result=new GrannyParserService().Parse(args[1]);File.WriteAllText(args[2],JsonSerializer.Serialize(new{result.IsValid,result.StatusMessage,result.Skeletons,result.Animations,result.TrackGroups,result.CharacterInfo},new JsonSerializerOptions{WriteIndented=true,IncludeFields=true}));return result.IsValid?0:1;}
if(args.Length==3 && args[0]=="--repair-model-counts"){var b=new Bundle();using(var f=File.OpenRead(args[1]))b.Load(f);foreach(var h in b.Blobs.OfType<ModelBlob>()){h.MeshCount=checked((ushort)b.Blobs.OfType<MeshBlob>().Count());h.MaterialCount=checked((ushort)b.Blobs.OfType<MaterialBlob>().Count());}MaterialBindings.Validate(b);using(var f=new FileStream(args[2],FileMode.CreateNew))b.SerializeConverted(f);var c=new Bundle();using(var f=File.OpenRead(args[2]))c.Load(f);MaterialBindings.Validate(c);return 0;}
if(args.Length==3 && args[0]=="--model-count-audit"){var b=new Bundle();using(var f=File.OpenRead(args[1]))b.Load(f);File.WriteAllText(args[2],JsonSerializer.Serialize(new{headers=b.Blobs.OfType<ModelBlob>().Select(h=>new{h.MeshCount,h.MaterialCount,h.BuffersCount,h.VertexLayoutCount}),actualMeshes=b.Blobs.OfType<MeshBlob>().Count(),actualMaterials=b.Blobs.OfType<MaterialBlob>().Count(),actualVertexBuffers=b.Blobs.OfType<VertexBufferBlob>().Count(),actualIndexBuffers=b.Blobs.OfType<IndexBufferBlob>().Count(),actualLayouts=b.Blobs.OfType<VertexLayoutBlob>().Count()},new JsonSerializerOptions{WriteIndented=true}));return 0;}
if(args.Length==3 && args[0]=="--bone-audit"){
 var b=new Bundle();using(var f=File.OpenRead(args[1]))b.Load(f);var sk=b.Blobs.OfType<SkeletonBlob>().Single();var rows=sk.Bones.Select((bone,index)=>{var m=bone.Matrix;int parent=bone.ParentId;var seen=new HashSet<int>();while(parent>=0){if(parent>=sk.Bones.Count||!seen.Add(parent))throw new InvalidDataException("Bone hierarchy");m*=sk.Bones[parent].Matrix;parent=sk.Bones[parent].ParentId;}return new{bone.Name,index,bone.ParentId,world=new[]{m.M11,m.M12,m.M13,m.M14,m.M21,m.M22,m.M23,m.M24,m.M31,m.M32,m.M33,m.M34,m.M41,m.M42,m.M43,m.M44}};});File.WriteAllText(args[2],JsonSerializer.Serialize(rows));return 0;
}
if(args.Length==4 && args[0]=="--front-light-recovery"){LightPreview.FrontRecovery(args[1],args[2],args[3]);return 0;}
if(args.Length==5 && args[0]=="--light-preview"){LightPreview.Build(args[1],args[2],args[3],args[4]);return 0;}

if(args.Length==3 && args[0]=="--freeze-skin-bindpose"){
 var b=new Bundle();using(var f=File.OpenRead(args[1]))b.Load(f);var sk=b.Blobs.OfType<SkeletonBlob>().Single();var roots=sk.Bones.Select((x,i)=>(x,i)).Where(x=>x.x.Name=="root").ToArray();if(roots.Length!=1)throw new InvalidDataException("Ambiguous body root");int changed=0;
 foreach(var mesh in b.Blobs.OfType<MeshBlob>())if(mesh.SkinningElementsCount>0){mesh.SkinningElementsCount=0;mesh.RigidBoneIndex=checked((short)roots[0].i);changed++;}
 if(changed==0)throw new InvalidDataException("No skinning to freeze");MaterialBindings.Validate(b);using(var f=new FileStream(args[2],FileMode.CreateNew))b.SerializeConverted(f);Console.WriteLine($"Static bind pose: {changed} mesh draws; animation intentionally disabled");return 0;
}

if(args.Length==5 && args[0]=="--repair-local-part"){
 Bundle ReadLocal(string path){var b=new Bundle();using var f=File.OpenRead(path);b.Load(f);return b;}
 var source=ReadLocal(args[1]);var target=ReadLocal(args[2]);var native=ReadLocal(args[3]);StockWheelPreview.RemapSkeleton(source,target,native.Blobs.OfType<SkeletonBlob>().Single());MaterialBindings.Validate(target);using var f=new FileStream(args[4],FileMode.CreateNew);target.SerializeConverted(f);return 0;
}

if(args.Length==3 && args[0]=="--wheel-audit"){WheelAudit.Run(args[1],args[2]);return 0;}
if(args.Length==3 && args[0]=="--wheel-motion-audit"){WheelAudit.Motion(args[1],args[2]);return 0;}
if(args.Length==3 && args[0]=="--stage-wheel-rest-pose"){StockWheelPreview.StageRestPose(args[1],args[2]);return 0;}
if(args.Length==3 && args[0]=="--stage-wheel-lod-fallback"){StockWheelPreview.StageLodFallback(args[1],args[2]);return 0;}

if(args.Length==3 && args[0]=="--audit-scene-bindings"){
 var scene=new CarbinFile();using(var input=File.OpenRead(args[1]))scene.Load(input);
 var models=scene.Scene.NonUpgradableParts.SelectMany(p=>p.Part.Models).Concat(scene.Scene.UpgradableParts.SelectMany(p=>p.Upgrades.SelectMany(u=>u.Models))).Concat(scene.Scene.UpgradableParts.SelectMany(p=>p.SharedModels.Select(m=>m.Model)));
 File.WriteAllText(args[2],JsonSerializer.Serialize(models.Select(m=>new{m.Path,m.BoneId,m.BoneName,m.SnapToParent,transform=new[]{m.Transform.M41,m.Transform.M42,m.Transform.M43},paint=m.MaterialIndexes.Select(v=>new{v.Key,v.Value})}),new JsonSerializerOptions{WriteIndented=true}));return 0;
}

if(args.Length==1 && args[0]=="--test-material-bindings"){MaterialBindings.SelfTest();return 0;}

if(args.Length==5 && args[0]=="--wheel-motion-native"){StockWheelPreview.Build(args[1],args[2],args[3],args[4],true);return 0;}

if(args.Length==5 && args[0]=="--stock-wheel-preview-native"){StockWheelPreview.Build(args[1],args[2],args[3],args[4]);return 0;}

if(args.Length==4 && args[0]=="--stock-wheel-preview"){StockWheelPreview.Build(args[1],args[2],args[3]);return 0;}

if(args.Length==4 && args[0]=="--verify-rigid-package"){
 if(Directory.Exists(args[3]))throw new IOException("Verification output exists");Directory.CreateDirectory(args[3]);using var report=JsonDocument.Parse(File.ReadAllText(Path.Combine(args[2],"report.json")));int count=0;
 foreach(var model in report.RootElement.GetProperty("models").EnumerateArray()){if(!model.GetProperty("staticRigidPlacement").GetBoolean())continue;var entry=model.GetProperty("entry").GetString()!;GeometryEquivalence.Run(args[1],entry,Path.Combine(args[2],"prototype_yaris",entry),Path.Combine(args[3],entry.Replace('\\','_').Replace('/','_')+".json"));count++;}
 File.WriteAllText(Path.Combine(args[3],"summary.json"),JsonSerializer.Serialize(new{status="pass",verifiedRigidModels=count,scope="Indexed topology and source bone world positions; excludes skinning, normals and runtime animation"},new JsonSerializerOptions{WriteIndented=true}));return 0;
}

if(args.Length==5 && args[0]=="--verify-part-geometry"){GeometryEquivalence.Run(args[1],args[2],args[3],args[4]);return 0;}

if(args.Length==4 && (args[0]=="--single-yaris-hood"||args[0]=="--single-yaris-part")){SingleYarisHood.Build(args[1],args[2],args[3]);return 0;}

if(args.Length==5 && args[0]=="--yaris-prototype"){YarisPrototype.Build(args[1],args[2],args[3],args[4]);return 0;}

if(args.Length==4 && args[0]=="--hood-texture"){
 var scene=new CarbinFile();using(var f=File.OpenRead(args[1]))scene.Load(f);
 var models=scene.Scene.NonUpgradableParts.SelectMany(p=>p.Part.Models).Concat(scene.Scene.UpgradableParts.SelectMany(p=>p.Upgrades.SelectMany(u=>u.Models))).Concat(scene.Scene.UpgradableParts.SelectMany(p=>p.SharedModels.Select(m=>m.Model)));
 int changed=0;foreach(var model in models.Where(m=>m.Path.EndsWith("\\hood_a.modelbin",StringComparison.OrdinalIgnoreCase))){var target=@"game:\media\cars\zz_registrationprobe_95\textures\ao\fh6_hood_a_ao.swatchbin";if(model.Version<9){if(string.IsNullOrEmpty(model.AOSwatchPath))throw new InvalidDataException("No AO field");model.AOSwatchPath=target;}else{var ao=model.AOMapInfos.Where(a=>a.Path.EndsWith("hood_a_ao.swatchbin",StringComparison.OrdinalIgnoreCase)).ToArray();if(ao.Length!=1)throw new InvalidDataException($"Expected one AO map, got {ao.Length}");ao[0].Path=target;}changed++;}
 if(changed!=1)throw new InvalidDataException($"Expected one bonnet binding, found {changed}");using(var f=new FileStream(args[2],FileMode.CreateNew))scene.Save(f);File.WriteAllText(args[3],JsonSerializer.Serialize(new{changed,path=@"game:\media\cars\zz_registrationprobe_95\textures\ao\fh6_hood_a_ao.swatchbin"}));return 0;
}

if(args.Length==7 && args[0]=="--texture-resize"){TextureRoundtrip.Run(args[1],args[2],args[3],args[4],args[5],args[6],true);return 0;}
if(args.Length==7 && args[0]=="--texture-roundtrip"){TextureRoundtrip.Run(args[1],args[2],args[3],args[4],args[5],args[6]);return 0;}
if(args.Length==5 && args[0]=="--bind-model-texture"){
 var b=new Bundle();using(var f=File.OpenRead(args[1]))b.Load(f);int changed=0;
 void Bind(Bundle bundle){foreach(var blob in bundle.Blobs){if(blob is MaterialBlob mat&&mat.Bundle!=null)Bind(mat.Bundle);if(blob is MaterialShaderParameterBlob parameters)foreach(var p in parameters.Parameters)if(p.Value is TextureParameter t&&t.Path.Contains(args[3],StringComparison.OrdinalIgnoreCase)){t.Path=args[4];changed++;}}}
 Bind(b);if(changed==0)throw new InvalidDataException("No matching texture binding");using(var f=new FileStream(args[2],FileMode.CreateNew))b.SerializeConverted(f);Console.WriteLine($"Changed {changed} texture binding(s)");return 0;
}

if(args.Length==5 && args[0]=="--texture-roundtrip"){TextureRoundtrip.Run(args[1],args[2],args[3],args[4]);return 0;}

if(args.Length==3 && (args[0]=="--surface-audit"||args[0]=="--material-inventory"))
{
 using var surfaceZip=ZipFile.OpenRead(args[1]);var rows=new List<object>();
 void Prepare(Bundle b){foreach(var blob in b.Blobs){foreach(var h in blob.Metadatas.OfType<ForzaTools.Bundles.Metadata.TextureContentHeaderMetadata>())h.ParseWithBlobVersion(blob.VersionMajor,blob.VersionMinor);if(blob is MaterialBlob mat&&mat.Bundle!=null)Prepare(mat.Bundle);}}
 object Inspect(Bundle b)=>b.Blobs.Select(blob=>new{tag=$"{blob.Tag:X8}",version=$"{blob.VersionMajor}.{blob.VersionMinor}",type=blob.GetType().Name,
 resource=blob is MaterialResourceBlob resource?resource.Path:null,
 parameters=blob is MaterialShaderParameterBlob parameters?parameters.Parameters.Select(p=>new{hash=$"{p.NameHash:X8}",type=p.Type.ToString(),value=p.Value?.ToString(),texture=p.Value is TextureParameter t?t.Path:null}).ToArray():null,
 nested=blob is MaterialBlob mat&&mat.Bundle!=null?Inspect(mat.Bundle):null,
 texture=blob.Metadatas.OfType<ForzaTools.Bundles.Metadata.TextureContentHeaderMetadata>().Select(h=>new{pc=h.PCHeader==null?null:new{width=h.PCHeader.Width,height=h.PCHeader.Height,mips=h.PCHeader.NumMips,transcoding=h.PCHeader.Transcoding.ToString(),slices=h.PCHeader.Slices.Count,encoding=h.PCHeader.Slices.FirstOrDefault()?.Encoding.ToString()},durango=h.DurangoHeader==null?null:new{width=h.DurangoHeader.Width,height=h.DurangoHeader.Height,mips=h.DurangoHeader.NumMips,encoding=h.DurangoHeader.Encoding,tileMode=h.DurangoHeader.TileMode.ToString()}}).ToArray()}).ToArray();
 foreach(var e in surfaceZip.Entries.Where(e=>e.FullName.EndsWith(".swatchbin",StringComparison.OrdinalIgnoreCase)||(args[0]=="--material-inventory"?e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase):e.FullName.EndsWith("/hood_a.modelbin",StringComparison.OrdinalIgnoreCase)))){
 try{using var m=new MemoryStream();using(var f=e.Open())f.CopyTo(m);m.Position=0;var b=new Bundle();b.Load(m);Prepare(b);rows.Add(new{entry=e.FullName,status="parsed",blobs=Inspect(b)});}catch(Exception error){rows.Add(new{entry=e.FullName,status="error",error=error.Message});}}
 File.WriteAllText(args[2],JsonSerializer.Serialize(rows,new JsonSerializerOptions{WriteIndented=true}));return 0;
}

if(args.Length==5 && args[0]=="--hybrid-geometry")
{
    using var nativeZip=ZipFile.OpenRead(args[1]);using var sourceZip=ZipFile.OpenRead(args[2]);
    var output=args[4];if(Directory.Exists(output))throw new IOException("Output exists");Directory.CreateDirectory(output);
    Bundle ReadEntry(ZipArchiveEntry e){using var m=new MemoryStream();using(var f=e.Open())f.CopyTo(m);m.Position=0;var b=new Bundle();b.Load(m);return b;}
    var rows=new List<object>();
    foreach(var entry in nativeZip.Entries.Where(e=>e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase)))
    {
        if(!new[]{"/Hood/hood_a.modelbin","/BumperR/bumperR_a.modelbin","/BumperR/trunkBay_a.modelbin","/Fenders/fenders_a.modelbin"}.Any(s=>entry.FullName.EndsWith(s,StringComparison.OrdinalIgnoreCase)))continue;
        var raw=sourceZip.Entries.FirstOrDefault(e=>e.FullName.Equals(entry.FullName,StringComparison.OrdinalIgnoreCase));
        var convertedPath=Path.Combine(args[3],raw?.FullName??"__missing");
        if(raw==null||!File.Exists(convertedPath))continue;
        var native=ReadEntry(entry);var source=ReadEntry(raw);var donor=new Bundle();using(var f=File.OpenRead(convertedPath))donor.Load(f);
        var nativeMats=native.Blobs.OfType<MaterialBlob>().ToArray();var donorMats=donor.Blobs.OfType<MaterialBlob>().ToArray();
        var sourceMeshes=source.Blobs.OfType<MeshBlob>().ToArray();var meshes=donor.Blobs.OfType<MeshBlob>().ToArray();
        var nativeSkel=native.Blobs.OfType<SkeletonBlob>().SingleOrDefault();var donorSkel=donor.Blobs.OfType<SkeletonBlob>().SingleOrDefault();
        string reason=null;
        if(meshes.Length==0)reason="no geometry";
        else if(nativeMats.Length!=donorMats.Length)reason="material count differs";
        else if(nativeSkel==null||donorSkel==null)reason="missing skeleton";
        else if(meshes.Any(m=>m.SkinningElementsCount!=0))reason="skinned mesh requires vertex bone remap";
        else if(meshes.Any(m=>m.RigidBoneIndex<0||m.RigidBoneIndex>=donorSkel.Bones.Count||!nativeSkel.Bones.Any(b=>b.Name==donorSkel.Bones[m.RigidBoneIndex].Name)))reason="unmapped rigid bone";
        else if(sourceMeshes.Length!=meshes.Length)reason="mesh count mismatch";
        else if(sourceMeshes.Any(m=>m.MaterialId>=nativeMats.Length))reason="material index invalid";
        if(reason!=null){rows.Add(new{entry=entry.FullName,status="skipped",reason});continue;}
        for(int i=0;i<meshes.Length;i++){
            meshes[i].MaterialId=sourceMeshes[i].MaterialId;meshes[i].MaterialGroups=new(){new short[]{meshes[i].MaterialId}};
            meshes[i].RigidBoneIndex=(short)nativeSkel.Bones.FindIndex(b=>b.Name==donorSkel.Bones[meshes[i].RigidBoneIndex].Name);
        }
        var positions=PositionRepair.Apply(source,donor,native);
        int mat=0;for(int i=0;i<donor.Blobs.Count;i++){
            if(donor.Blobs[i] is MaterialBlob)donor.Blobs[i]=nativeMats[mat++];
            else if(donor.Blobs[i] is SkeletonBlob)donor.Blobs[i]=nativeSkel;
        }
        using var bytes=new MemoryStream();donor.SerializeConverted(bytes);bytes.Position=0;var check=new Bundle();check.Load(bytes);
        if(!check.Blobs.OfType<MeshBlob>().Select(m=>m.MaterialId).SequenceEqual(sourceMeshes.Select(m=>m.MaterialId)))throw new InvalidDataException("Material bindings changed");
        if(!check.Blobs.OfType<VertexBufferBlob>().Select(v=>Convert.ToHexString(v.Header.GetRawData())).SequenceEqual(donor.Blobs.OfType<VertexBufferBlob>().Select(v=>Convert.ToHexString(v.Header.GetRawData()))))throw new InvalidDataException("Serialized vertex data changed");
        if(check.Blobs.OfType<VertexLayoutBlob>().Any(l=>l.Elements.Any(e=>l.SemanticNames[e.SemanticNameIndex]=="POSITION"&&(int)e.Format!=6)))throw new InvalidDataException("Position layout is not FH2 float3");
        if(check.Blobs.OfType<MeshBlob>().Any(m=>m.VertexBuffers.Any(u=>u.InputSlot==0&&u.Stride!=12)))throw new InvalidDataException("Position stream stride is not 12 bytes");

        var dest=Path.Combine(output,entry.FullName);Directory.CreateDirectory(Path.GetDirectoryName(dest));File.WriteAllBytes(dest,bytes.ToArray());
        rows.Add(new{entry=entry.FullName,status="staged",positions,meshes=meshes.Length,materials=nativeMats.Length});
    }
    File.WriteAllText(Path.Combine(output,"report.json"),JsonSerializer.Serialize(rows,new JsonSerializerOptions{WriteIndented=true}));return 0;
}

if(args.Length==4 && args[0]=="--geometry-audit")
{
    using var archive=ZipFile.OpenRead(args[1]);
    var dir=args[2]; var rows=new List<object>();
    foreach(var entry in archive.Entries.Where(e=>e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase)))
    {
        var path=Path.Combine(dir,entry.FullName.Replace('\\',Path.DirectorySeparatorChar));
        if(!File.Exists(path)) continue;
        var native=new Bundle(); using(var ms=new MemoryStream()){using(var f=entry.Open())f.CopyTo(ms);ms.Position=0;native.Load(ms);}
        var donor=new Bundle();using(var f=File.OpenRead(path))donor.Load(f);
        object Info(Bundle b)=>new {layouts=b.Blobs.OfType<VertexLayoutBlob>().Select(v=>new{elements=v.Elements.Select(e=>new{name=v.SemanticNames[e.SemanticNameIndex],format=(int)e.Format,slot=e.InputSlot,offset=e.AlignedByteOffset}),packed=v.PackedFormats.Select(f=>(int)f)}),positionTransforms=b.Blobs.OfType<MeshBlob>().Take(2).Select(m=>new{scale=new[]{m.PositionScale.X,m.PositionScale.Y,m.PositionScale.Z,m.PositionScale.W},translate=new[]{m.PositionTranslate.X,m.PositionTranslate.Y,m.PositionTranslate.Z,m.PositionTranslate.W}}),materials=b.Blobs.OfType<MaterialBlob>().Count(),bones=b.Blobs.OfType<SkeletonBlob>().SelectMany(s=>s.Bones.Select(x=>x.Name)).ToArray(),meshes=b.Blobs.OfType<MeshBlob>().Select(m=>new{material=m.MaterialId,ids=m.MaterialIds,groups=m.MaterialGroups,bone=m.RigidBoneIndex,indices=m.IndexCount,skin=m.SkinningElementsCount}).ToArray()};
        rows.Add(new{entry=entry.FullName,native=Info(native),donor=Info(donor)});
    }
    File.WriteAllText(args[3],JsonSerializer.Serialize(rows,new JsonSerializerOptions{WriteIndented=true}));return 0;
}

if(args.Length==3 && args[0]=="--wing-alias")
{
    var file=new CarbinFile();using(var s=File.OpenRead(args[1]))file.Load(s);
    var wing=file.Scene.UpgradableParts.Single(p=>p.Type.ToString()=="RearWing");
    var ids=new Dictionary<int,int>{{309000,2501001},{309001,2501002}};
    foreach(var old in wing.Upgrades.ToArray())
    {
        if(!ids.TryGetValue(old.Id,out var next))continue;
        wing.Upgrades.Add(new Upgrade {Version=old.Version,Level=old.Level,IsStock=old.IsStock,Id=next,
            CarBodyId=old.CarBodyId,ParentIsStock=old.ParentIsStock,Models=old.Models,Bounds=old.Bounds});
    }
    foreach(var shared in wing.SharedModels)
        foreach(var old in shared.UpgradeIds.ToArray())
            if(ids.TryGetValue(old,out var next))shared.UpgradeIds.Add(next);
    using(var s=new FileStream(args[2],FileMode.CreateNew))file.Save(s);
    var check=new CarbinFile();using(var s=File.OpenRead(args[2]))check.Load(s);
    var result=check.Scene.UpgradableParts.Single(p=>p.Type.ToString()=="RearWing");
    if(!ids.Keys.Concat(ids.Values).All(id=>result.Upgrades.Any(u=>u.Id==id)&&result.SharedModels.Any(m=>m.UpgradeIds.Contains(id))))
        throw new InvalidDataException("Missing original or cloned wing binding after serialization");
    Console.WriteLine("Verified original and cloned stock/race wing bindings");
    return 0;
}

if(args.Length==3 && args[0]=="--scene-info")
{
    using var archive=ZipFile.OpenRead(args[1]);
    var scenes=new List<object>();
    foreach(var entry in archive.Entries.Where(e=>e.FullName.EndsWith(".carbin",StringComparison.OrdinalIgnoreCase)))
    {
        using var bytes=new MemoryStream();
        using(var input=entry.Open())input.CopyTo(bytes);
        bytes.Position=0;
        var file=new CarbinFile();file.Load(bytes);
        scenes.Add(new {entry=entry.FullName,ordinal=file.Scene.Ordinal,mediaName=file.Scene.MediaName,
            parts=file.Scene.UpgradableParts.Select(p=>new{type=p.Type.ToString(),
                upgrades=p.Upgrades.Select(u=>new{id=u.Id,parentBodyId=u.CarBodyId,parentStock=u.ParentIsStock,stock=u.IsStock,level=u.Level,models=u.Models.Select(m=>m.Path)}),
                shared=p.SharedModels.Select(m=>new{ids=m.UpgradeIds,path=m.Model.Path})})});
    }
    using var report=new FileStream(args[2],FileMode.CreateNew);
    JsonSerializer.Serialize(report,scenes,new JsonSerializerOptions{WriteIndented=true});
    return 0;
}

if (args.Length == 5 && (args[0] == "--identity" || args[0]=="--separate"))
{
    var scene = new CarbinFile();
    using (var input = File.OpenRead(args[1])) scene.Load(input);
    scene.Scene.Ordinal = uint.Parse(args[3]);
    scene.Scene.MediaName = args[4];
    if(args[0]=="--separate")
    {
        string Redirect(string path) => path == null ? null : System.Text.RegularExpressions.Regex.Replace(path,
            @"game:\\media\\cars\\vw_corrado_95\\",_=>@"game:\media\cars\"+args[4].ToLowerInvariant()+@"\",
            System.Text.RegularExpressions.RegexOptions.IgnoreCase);
        scene.Scene.SkeletonPath=Redirect(scene.Scene.SkeletonPath);
        var models=scene.Scene.NonUpgradableParts.SelectMany(p=>p.Part.Models)
            .Concat(scene.Scene.UpgradableParts.SelectMany(p=>p.Upgrades.SelectMany(u=>u.Models)))
            .Concat(scene.Scene.UpgradableParts.SelectMany(p=>p.SharedModels.Select(s=>s.Model)));
        foreach(var model in models)model.Path=Redirect(model.Path);
    }
    using (var output = new FileStream(args[2], FileMode.CreateNew)) scene.Save(output);
    var check = new CarbinFile();
    using (var input = File.OpenRead(args[2])) check.Load(input);
    if (check.Scene.Ordinal != scene.Scene.Ordinal || check.Scene.MediaName != scene.Scene.MediaName)
        throw new InvalidDataException("Scene identity failed round trip");
    Console.WriteLine(JsonSerializer.Serialize(new { ordinal = check.Scene.Ordinal, mediaName = check.Scene.MediaName, version = check.Scene.Version }));
    return 0;
}

if (args.Length != 2 && args.Length != 3) { Console.Error.WriteLine("Usage: ModelProbe CAR.zip NEW_REPORT.json [NEW_EXPERIMENTAL_OUTPUT_DIR]"); return 2; }
if (File.Exists(args[1])) throw new IOException("Report already exists");
string outputRoot = args.Length == 3 ? Path.GetFullPath(args[2]) : null;
if (outputRoot != null)
{
    if (Directory.Exists(outputRoot)) throw new IOException("Experimental output directory must be new");
    Directory.CreateDirectory(outputRoot);
}
var results = new List<object>();
int failures = 0;
using var zip = ZipFile.OpenRead(args[0]);
foreach (var entry in zip.Entries.Where(e => e.FullName.EndsWith(".modelbin", StringComparison.OrdinalIgnoreCase)))
{
    try
    {
        using var input = new MemoryStream();
        using (var src = entry.Open()) src.CopyTo(input);
        input.Position = 0;
        var bundle = new Bundle();
        bundle.Load(input);
        if (bundle.Blobs.Any(b => b.Tag == 0xBAD00000)) throw new InvalidDataException("Upstream parser inserted error placeholder");
        if (outputRoot != null)
        {
            var result = new ConversionResult();
            int sourceLayoutIdsNormalized = probeSourceGame=="FH5" ? NormalRepair.NormalizeFh5LayoutIds(bundle) : 0;
            var normals = NormalRepair.Capture(bundle);
            var indexBytes = bundle.Blobs.OfType<IndexBufferBlob>().Select(b => Convert.ToHexString(b.Header.GetRawData())).ToArray();
            var meshCounts = bundle.Blobs.OfType<MeshBlob>().Select(m => (m.IndexCount, m.PrimCount)).ToArray();
            var sourceVersions = bundle.Blobs.Select(b => new { tag = $"{b.Tag:X8}", major = b.VersionMajor, minor = b.VersionMinor }).ToArray();
            new ModelbinConversionService().ConvertModelbinBundle(bundle, ForzaGameTarget.FH2, result,
                new ConversionOptions { SourceDetectedGame = probeSourceGame, SourceModelbinFileName = entry.FullName });
            NormalRepair.Apply(bundle,normals);
            if(probeSourceGame=="FH5" && bundle.Blobs.OfType<MeshBlob>().Any(m=>m.IndexCount>0)){
                // Mesh1.7 has no per-draw packed-position scale/translation. Decode before dropping them.
                var packedSource=VisualRefinement.Entry(zip,entry.FullName);
                PositionRepair.Apply(packedSource,bundle,null);
                result.Log.Add("Decoded FH5 packed source positions to float3 before legacy scale/translation loss");
            }
            result.Log.Add($"Repaired XYZ normals for {normals.Samples.Count} referenced vertices and adjusted slot-1 offsets.");
            if (result.Errors.Count > 0) throw new InvalidDataException(string.Join("; ", result.Errors));
            if (result.Log.Any(s => s.Contains("skipping", StringComparison.OrdinalIgnoreCase) || s.Contains("cannot patch", StringComparison.OrdinalIgnoreCase)))
                throw new InvalidDataException("Conversion skipped a buffer: " + string.Join("; ", result.Log));
            using var converted = new MemoryStream();
            bundle.SerializeConverted(converted);
            converted.Position = 0;
            var reopened = new Bundle();
            reopened.Load(converted);
            NormalRepair.Verify(reopened,normals);
            if(!indexBytes.SequenceEqual(reopened.Blobs.OfType<IndexBufferBlob>().Select(b=>Convert.ToHexString(b.Header.GetRawData()))))
                throw new InvalidDataException("Index buffer bytes changed during conversion");
            if (reopened.Blobs.Any(b => b.Tag == 0xBAD00000)) throw new InvalidDataException("Round-trip parse failed");
            if (!meshCounts.SequenceEqual(reopened.Blobs.OfType<MeshBlob>().Select(m => (m.IndexCount, m.PrimCount))))
                throw new InvalidDataException("Mesh index/primitive counts changed after round trip");
            var destination = Path.GetFullPath(Path.Combine(outputRoot, entry.FullName));
            if (!destination.StartsWith(outputRoot + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Unsafe archive path");
            Directory.CreateDirectory(Path.GetDirectoryName(destination));
            using (var f = new FileStream(destination, FileMode.CreateNew)) { converted.Position = 0; converted.CopyTo(f); }
            results.Add(new { entry = entry.FullName, output = destination, status = "experimental_model_conversion_only",
                sourceVersions, sourceLayoutIdsNormalized, logs = result.Log, warnings = result.Warnings,
                limitations = new[] { "Material/shader paths have not been resolved", "Textures and carbin not converted", "Animations/physics/registration not integrated", "Morph/skin/skeleton versions need target verification", "Dropped vertex semantics require review", "Count preservation does not establish visual correctness" } });
            continue;
        }
        results.Add(new { entry = entry.FullName, version = $"{bundle.VersionMajor}.{bundle.VersionMinor}",
            blobs = bundle.Blobs.Select(b => new { tag = $"{b.Tag:X8}", version = $"{b.VersionMajor}.{b.VersionMinor}", type = b.GetType().Name }).ToArray() });
    }
    catch (Exception e) { failures++; results.Add(new { entry = entry.FullName, error = e.ToString() }); }
}
if (outputRoot != null)
{
    foreach (var entry in zip.Entries.Where(e => e.FullName.EndsWith(".carbin", StringComparison.OrdinalIgnoreCase)))
    {
        try
        {
            string inputPath = Path.Combine(outputRoot, "_diagnostics", Path.GetFileName(entry.FullName) + ".source");
            string outputPath = Path.Combine(outputRoot, Path.GetFileName(entry.FullName));
            Directory.CreateDirectory(Path.GetDirectoryName(inputPath));
            using (var src = entry.Open()) using (var dst = new FileStream(inputPath, FileMode.CreateNew)) src.CopyTo(dst);
            var before = new CarbinFile();
            using (var s = File.OpenRead(inputPath)) before.Load(s);
            var result = new CarbinConversionService().ConvertCarbin(inputPath, outputPath, ForzaGameTarget.FH2);
            if (!result.Success) throw new InvalidDataException(string.Join("; ", result.Errors));
            var after = new CarbinFile();
            using (var s = File.OpenRead(outputPath)) after.Load(s);
            if (before.Scene.NonUpgradableParts.Count != after.Scene.NonUpgradableParts.Count || before.Scene.UpgradableParts.Count != after.Scene.UpgradableParts.Count)
                throw new InvalidDataException("Part counts changed");
            results.Add(new { entry = entry.FullName, output = outputPath, status = "experimental_scene_conversion_only",
                sourceVersion = before.Scene.Version, targetVersion = after.Scene.Version, ordinal = after.Scene.Ordinal,
                parts = after.Scene.NonUpgradableParts.Count, upgradeParts = after.Scene.UpgradableParts.Count,
                logs = result.Log, warnings = result.Warnings, limitation = "Donor ordinal retained; database registration and references still unresolved" });
        }
        catch (Exception e) { failures++; results.Add(new { entry = entry.FullName, error = e.ToString() }); }
    }
}
var unconverted = zip.Entries.Where(e => !e.FullName.EndsWith(".modelbin", StringComparison.OrdinalIgnoreCase) &&
    !(outputRoot != null && e.FullName.EndsWith(".carbin", StringComparison.OrdinalIgnoreCase)))
    .Select(e => new { entry = e.FullName, status = "not converted", reason = "No verified translator for this component in this harness" }).ToArray();
using (var report = new FileStream(args[1], FileMode.CreateNew))
    JsonSerializer.Serialize(report, new { upstream = "4f373c5fb192551ce5249e320dd79b1399b693ca",
        sourceGame = probeSourceGame, scope = outputRoot == null ? "parser probe only" : "experimental models and scene only; NOT installable", failures, results, unconverted }, new JsonSerializerOptions { WriteIndented = true });
return failures == 0 ? 0 : 2;





















