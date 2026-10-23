using System.Numerics;
using System.Text.Json;
using System.IO.Compression;
using System.Security.Cryptography;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;
using ForzaTools.CarScene;
using ForzaTechStudio.Services;

// Native telemetry clips/binds stay byte-identical. Separate needle models use
// a post-skeleton scene translation to put the native controller at the source pivot.
public static class GaugeControllerPass {
 static string Norm(string p)=>p.Replace('\\','/').ToLowerInvariant();
 static byte[] ReadEntry(ZipArchiveEntry e){using var m=new MemoryStream();using(var f=e.Open())f.CopyTo(m);return m.ToArray();}
 static Bundle Read(string p){using var f=File.OpenRead(p);return VisualRefinement.Read(f);}
 static Bundle Clone(Bundle b){using var m=new MemoryStream();b.SerializeConverted(m);m.Position=0;return VisualRefinement.Read(m);}
 static int Id(BundleBlob b)=>(int)b.Metadatas.OfType<IdentifierMetadata>().Single().Id;
 static Matrix4x4 World(SkeletonBlob s,int i){var m=Matrix4x4.Identity;var seen=new HashSet<int>();while(i>=0){if(i>=s.Bones.Count||!seen.Add(i))throw new InvalidDataException("Gauge bone hierarchy");m*=s.Bones[i].Matrix;i=s.Bones[i].ParentId;}return m;}
 static IEnumerable<CarRenderModel> Models(CarbinFile c)=>c.Scene.NonUpgradableParts.SelectMany(p=>p.Part.Models).Concat(c.Scene.UpgradableParts.SelectMany(p=>p.Upgrades.SelectMany(u=>u.Models).Concat(p.SharedModels.Select(s=>s.Model))));
 static string Signature(Bundle b)=>JsonSerializer.Serialize(new{meshes=b.Blobs.OfType<MeshBlob>().Select(m=>new{m.RigidBoneIndex,m.IndexCount,m.IndexBufferIndex,m.IndexBufferOffset,m.IndexBufferDrawOffset,m.IndexedVertexOffset}),buffers=b.Blobs.Where(v=>v is VertexBufferBlob||v is IndexBufferBlob).Select(v=>new{id=Id(v),hash=Convert.ToHexString(SHA256.HashData(v is VertexBufferBlob vb?vb.Header.GetRawData():((IndexBufferBlob)v).Header.GetRawData()))})});
 static void Save(Bundle b,string p){foreach(var h in b.Blobs.OfType<ModelBlob>())h.MeshCount=checked((ushort)b.Blobs.OfType<MeshBlob>().Count());MaterialBindings.Validate(b);Directory.CreateDirectory(Path.GetDirectoryName(p)!);string signature=Signature(b);using(var f=File.Create(p))b.SerializeConverted(f);var saved=Read(p);MaterialBindings.Validate(saved);if(Signature(saved)!=signature)throw new InvalidDataException("Gauge serialized geometry/bind differs");}
 public static Matrix4x4 Compensation(Matrix4x4 source,Matrix4x4 native){
  if(!Matrix4x4.Decompose(source,out var ss,out var sr,out var sp)||!Matrix4x4.Decompose(native,out var ns,out var nr,out var np)||Vector3.Distance(ss,Vector3.One)>1e-4||Vector3.Distance(ns,Vector3.One)>1e-4||Math.Abs(Quaternion.Dot(sr,nr))<.99999f)throw new InvalidDataException("Gauge axes/scale need separate retargeting");
  var delta=sp-np;if(!float.IsFinite(delta.X+delta.Y+delta.Z)||delta.Length()>5)throw new InvalidDataException("Gauge pivot offset unbounded");return Matrix4x4.CreateTranslation(delta);
 }
 static string Rel(string p,string media){string prefix="game:/media/cars/"+media.ToLowerInvariant()+"/";var n=Norm(p);if(!n.StartsWith(prefix))throw new InvalidDataException("External gauge model");var r=n[prefix.Length..];if(r.Split('/').Any(x=>x==".."||x.Contains(':')))throw new InvalidDataException("Unsafe gauge model");return r;}
 static (string controller,string[] nativeBones)? Role(string bone)=>bone.ToLowerInvariant() switch{
  "bonetach"=>("tachometer",new[]{"boneTach"}),"bonespeed"=>("speedometer",new[]{"boneSpeed"}),"bonefuel"=>("fuel",new[]{"boneFuel"}),"bonetempengine" or "bonetemp"=>("temperature",new[]{"boneTemp","boneTempEngine"}),_=>null};
 static float Rebase(Bundle b,SkeletonBlob native,int bone,Matrix4x4 compensation){
  var old=b.Blobs.OfType<SkeletonBlob>().Single();var desired=World(native,bone);
  if(!Matrix4x4.Invert(desired*compensation,out var inv))throw new InvalidDataException("Singular gauge target");
  var vb=b.Blobs.OfType<VertexBufferBlob>().ToDictionary(Id);var ib=b.Blobs.OfType<IndexBufferBlob>().ToDictionary(Id);var edits=new Dictionary<(int,int),Vector3>();var before=new List<(int buffer,int offset,Vector3 world)>();var normals=new HashSet<(int,int)>();
  foreach(var mesh in b.Blobs.OfType<MeshBlob>()){
   if(mesh.SkinningElementsCount!=0)throw new InvalidDataException("Skinned gauge requires independent adapter");
   var world=World(old,mesh.RigidBoneIndex);var transform=world*inv;var u=mesh.VertexBuffers.Single(v=>v.InputSlot==0);if(u.Stride!=12)throw new InvalidDataException("Gauge positions require float3");var data=vb[u.Index].Header.GetRawData();var index=ib[mesh.IndexBufferIndex].Header.GetRawData();int size=mesh.Is32BitIndices?4:2;
   for(int j=0;j<mesh.IndexCount;j++){
    int at=checked(mesh.IndexBufferOffset+(mesh.IndexBufferDrawOffset+j)*size);int ix=checked((size==4?(int)BitConverter.ToUInt32(index,at):BitConverter.ToUInt16(index,at))+mesh.IndexedVertexOffset);int off=checked((int)u.Offset+ix*12);
    var p=new Vector3(BitConverter.ToSingle(data,off),BitConverter.ToSingle(data,off+4),BitConverter.ToSingle(data,off+8));var next=Vector3.Transform(p,transform);var key=(u.Index,off);
    if(edits.TryGetValue(key,out var prior)&&Vector3.Distance(prior,next)>1e-5)throw new InvalidDataException("Shared gauge vertex conflict");edits[key]=next;before.Add((u.Index,off,Vector3.Transform(p,world)));
   }
   IntegrationPass.RebaseNormals(b,mesh,transform,normals);mesh.RigidBoneIndex=checked((short)bone);
  }
  foreach(var group in edits.GroupBy(p=>p.Key.Item1)){var buffer=vb[group.Key];var data=buffer.Header.GetRawData();foreach(var e in group){BitConverter.TryWriteBytes(data.AsSpan(e.Key.Item2,4),e.Value.X);BitConverter.TryWriteBytes(data.AsSpan(e.Key.Item2+4,4),e.Value.Y);BitConverter.TryWriteBytes(data.AsSpan(e.Key.Item2+8,4),e.Value.Z);}buffer.Header.SetRawData(data,buffer.Header.Length,buffer.Header.Stride);}
  for(int i=0;i<b.Blobs.Count;i++)if(b.Blobs[i] is SkeletonBlob)b.Blobs[i]=native;
  float radius=before.Count==0?0:before.Max(p=>Vector3.Distance(p.world,desired.Translation+compensation.Translation));
  foreach(var header in b.Blobs.OfType<ModelBlob>()){header.BoundingBoxMin=desired.Translation-new Vector3(radius);header.BoundingBoxMax=desired.Translation+new Vector3(radius);}
  float error=0;foreach(var p in before){var data=vb[p.buffer].Header.GetRawData();var point=new Vector3(BitConverter.ToSingle(data,p.offset),BitConverter.ToSingle(data,p.offset+4),BitConverter.ToSingle(data,p.offset+8));error=Math.Max(error,Vector3.Distance(p.world,Vector3.Transform(point,desired*compensation)));}if(error>1e-5)throw new InvalidDataException("Gauge rest geometry moved");return error;
 }
 public static void Stage(string sourceZip,string nativeZip,string own,string output){
  if(Directory.Exists(output))throw new IOException("Fresh gauge output required");Directory.CreateDirectory(output);
  using var source=ZipFile.OpenRead(sourceZip);using var nat=ZipFile.OpenRead(nativeZip);string sceneFile=Directory.GetFiles(own,"*.carbin").Single();var scene=new CarbinFile();using(var f=File.OpenRead(sceneFile))scene.Load(f);string media=scene.Scene.MediaName;var flat=Read(Path.Combine(own,"scene",media+"_skeleton.modelbin")).Blobs.OfType<SkeletonBlob>().Single();
  var rows=new List<object>();var unsupported=new List<object>();var files=new List<string>();var body=scene.Scene.NonUpgradableParts.Single(p=>p.Type.ToString()=="CarBody");
  foreach(var group in Models(scene).Where(m=>Norm(m.Path).Contains("/source_shell/")&&Norm(m.Path).Contains("/interior/")).GroupBy(m=>Norm(m.Path)).ToArray()){
   string relative=Rel(group.Key,media);string entry=relative["source_shell/".Length..];var originalEntry=source.Entries.SingleOrDefault(e=>Norm(e.FullName)==entry);if(originalEntry==null)continue;
   var original=VisualRefinement.Entry(source,originalEntry.FullName);var os=original.Blobs.OfType<SkeletonBlob>().Single();var om=original.Blobs.OfType<MeshBlob>().ToArray();var candidates=om.Select((m,i)=>(m,i)).Where(x=>x.m.RigidBoneIndex>=0&&Role(os.Bones[x.m.RigidBoneIndex].Name)!=null).ToArray();if(candidates.Length==0)continue;
   var current=Read(Path.Combine(own,relative.Replace('/',Path.DirectorySeparatorChar)));var meshes=current.Blobs.OfType<MeshBlob>().ToArray();var removed=new HashSet<int>();
   if(om.Length!=meshes.Length||group.Any(m=>!m.Transform.IsIdentity||m.SnapToParent)){unsupported.Add(new{model=entry,reason="Gauge draw correspondence/scene frame unsupported"});continue;}
   foreach(var needles in candidates.GroupBy(x=>os.Bones[x.m.RigidBoneIndex].Name)){
    try{
     var role=Role(needles.Key).Value;var targets=flat.Bones.Select((b,i)=>(b,i)).Where(x=>role.nativeBones.Contains(x.b.Name,StringComparer.OrdinalIgnoreCase)).ToArray();if(targets.Length!=1)throw new InvalidDataException("Unique native gauge bone missing");int target=targets[0].i;
     var clip=nat.Entries.SingleOrDefault(e=>Norm(e.FullName)=="animations/"+role.controller+".gr2");if(clip==null)throw new InvalidDataException("Native telemetry controller clip missing");
     var clipPath=Path.Combine(own,clip.FullName.Replace('/',Path.DirectorySeparatorChar));if(!File.Exists(clipPath)||!File.ReadAllBytes(clipPath).SequenceEqual(ReadEntry(clip)))throw new InvalidDataException("Native telemetry clip changed/missing");
     string auditFile=Path.Combine(output,role.controller+".native.gr2");File.WriteAllBytes(auditFile,File.ReadAllBytes(clipPath));var parsed=new GrannyParserService().Parse(auditFile);
     if(!parsed.IsValid||!parsed.TrackGroups.SelectMany(g=>g.TransformTracks).Any(t=>role.nativeBones.Contains(t.Name,StringComparer.OrdinalIgnoreCase)))throw new InvalidDataException("Native telemetry track missing");
     if(needles.Any(x=>x.m.SkinningElementsCount!=0))throw new InvalidDataException("Source needle is skinned");var pivot=World(os,needles.First().m.RigidBoneIndex);var compensation=Compensation(pivot,World(flat,target));
     var selected=needles.Select(x=>x.i).ToHashSet();var needle=Clone(current);int n=0;needle.Blobs.RemoveAll(b=>b is MeshBlob&&!selected.Contains(n++));float error=Rebase(needle,flat,target,compensation);
     string key=Convert.ToHexString(SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(entry+"|"+needles.Key))).ToLowerInvariant();string dest="instruments/"+key+".modelbin";Save(needle,Path.Combine(output,"files",dest));files.Add(dest);
     foreach(var instance in group){var added=new CarRenderModel{Version=15,Path=@"game:\media\cars\"+media.ToLowerInvariant()+"\\"+dest.Replace('/','\\'),Transform=compensation,LODDetails=new LODFlags((ushort)instance.LODDetails.Value),DrawGroups=new DrawGroups(instance.DrawGroups.Value),BoneId=0,BoneName="<root>",SnapToParent=false,AOSwatchPath=instance.AOSwatchPath,ReceivesDirt=instance.ReceivesDirt,ReceivesSplatter=instance.ReceivesSplatter};added.AOMapInfos.AddRange(instance.AOMapInfos);added.MaterialIndexes.AddRange(instance.MaterialIndexes);body.Part.Models.Add(added);}
     foreach(int i in selected)removed.Add(i);rows.Add(new{model=entry,controller=role.controller,nativeBone=flat.Bones[target].Name,draws=selected.Count,maxRestError=error,target=dest,nativeClipUnchanged=true});
    }catch(InvalidDataException exc){unsupported.Add(new{model=entry,bone=needles.Key,reason=exc.Message});}
   }
   if(removed.Count>0){int i=0;current.Blobs.RemoveAll(b=>b is MeshBlob&&removed.Contains(i++));Save(current,Path.Combine(output,"files",relative.Replace('/',Path.DirectorySeparatorChar)));files.Add(relative);}
  }
  if(rows.Count>0){string dest=Path.Combine(output,"files",Path.GetFileName(sceneFile));using(var f=File.Create(dest))scene.Save(f);var check=new CarbinFile();using(var f=File.OpenRead(dest))check.Load(f);if(check.Scene.Ordinal!=scene.Scene.Ordinal)throw new InvalidDataException("Gauge scene identity changed");files.Add(Path.GetFileName(sceneFile));}
  File.WriteAllText(Path.Combine(output,"report.json"),JsonSerializer.Serialize(new{status=rows.Count>0?"NATIVE_ANALOG_TELEMETRY_BOUND_RUNTIME_UNPROVEN":"NO_COMPATIBLE_ANALOG_GAUGES",bindings=rows,unsupported,files,limits=new[]{"Native clips, telemetry channels and dial ranges retained; source calibration not reproduced","Requires rigid source needles and matching source/native axes","Digital screen telemetry and arbitrary skeletal gauges remain unsupported","Scene/bone composition validated offline; renderer and driving require user test"}},new JsonSerializerOptions{WriteIndented=true}));
 }
 public static void MaterialAudit(string zip,string output){
  using var z=ZipFile.OpenRead(zip);var rows=new List<object>();
  foreach(var e in z.Entries.Where(e=>Norm(e.FullName).Contains("/interior/")&&e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase))){
   var b=VisualRefinement.Entry(z,e.FullName);
   foreach(var m in b.Blobs.OfType<MaterialBlob>()){
    string shader=m.Bundle?.Blobs.OfType<MaterialResourceBlob>().FirstOrDefault()?.Path??"";var names=m.Metadatas.OfType<NameMetadata>().Select(n=>n.Name.TrimEnd('\0')).ToArray();var parameters=m.Bundle?.Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters).ToArray()??Array.Empty<ShaderParameter>();
    bool screen=new[]{"tft","lcd","digital","display","screen","gauge"}.Any(k=>(shader+" "+string.Join(" ",names)).Contains(k,StringComparison.OrdinalIgnoreCase));
    if(screen)rows.Add(new{model=e.FullName,material=MaterialBindings.Id(m),shader,names,textures=parameters.Where(p=>p.Value is TextureParameter).Select(p=>new{hash=p.NameHash.ToString("X8"),path=((TextureParameter)p.Value).Path})});
   }
  }
  File.WriteAllText(output,JsonSerializer.Serialize(new{status="READ_ONLY_DISPLAY_MATERIAL_CANDIDATES",rows},new JsonSerializerOptions{WriteIndented=true}));
 }
 public static void Test(){
  var source=Matrix4x4.CreateTranslation(1,.5f,-.2f);var native=Matrix4x4.CreateTranslation(-.3f,.2f,.1f);var c=Compensation(source,native);Matrix4x4.Invert(native*c,out var inv);var original=new Vector3(1.1f,.5f,-.2f);var local=Vector3.Transform(original,inv);if(Vector3.Distance(original,Vector3.Transform(local,native*c))>1e-6)throw new Exception("Gauge rest mapping");
  foreach(float angle in new[]{-.7f,0,.5f}){var moving=Matrix4x4.CreateRotationZ(angle)*native;var actual=Vector3.Transform(local,moving*c);var expected=Vector3.Transform(original-source.Translation,Matrix4x4.CreateRotationZ(angle))+source.Translation;if(Vector3.Distance(actual,expected)>1e-6)throw new Exception("Gauge rotation pivot");}
  var bundle=new Bundle{VersionMajor=1};var old=new SkeletonBlob{Tag=Bundle.TAG_BLOB_Skeleton,VersionMajor=1};old.Bones.Add(new Bone{Name="root",ParentId=-1});bundle.Blobs.Add(old);
  var nativeSk=new SkeletonBlob{Tag=Bundle.TAG_BLOB_Skeleton,VersionMajor=1};nativeSk.Bones.Add(new Bone{Name="root",ParentId=-1});nativeSk.Bones.Add(new Bone{Name="boneTach",ParentId=0,Matrix=native});
  var vb=new VertexBufferBlob{Tag=Bundle.TAG_BLOB_VertexBuffer,VersionMajor=1};vb.Metadatas.Add(new IdentifierMetadata{Tag=BundleMetadata.TAG_METADATA_Identifier,Id=0});var points=new[]{original,original+new Vector3(.1f,0,0),original+new Vector3(0,.1f,0)};vb.Header.SetRawData(points.SelectMany(v=>new[]{v.X,v.Y,v.Z}).SelectMany(BitConverter.GetBytes).ToArray(),3,12);bundle.Blobs.Add(vb);
  var ib=new IndexBufferBlob{Tag=Bundle.TAG_BLOB_IndexBuffer,VersionMajor=1};ib.Metadatas.Add(new IdentifierMetadata{Tag=BundleMetadata.TAG_METADATA_Identifier,Id=1});var indexBytes=new byte[]{0,0,0,0,1,0,0,0,2,0,0,0};ib.Header.SetRawData(indexBytes,3,4);bundle.Blobs.Add(ib);
  var layout=new VertexLayoutBlob{Tag=Bundle.TAG_BLOB_VertexLayout,VersionMajor=1};layout.Metadatas.Add(new IdentifierMetadata{Tag=BundleMetadata.TAG_METADATA_Identifier,Id=0});layout.SemanticNames.Add("POSITION");layout.Elements.Add(new ForzaTools.Bundles.Blobs.D3D12_INPUT_LAYOUT_DESC{SemanticNameIndex=0,InputSlot=0,Format=(ForzaTools.Shared.DXGI_FORMAT)6,AlignedByteOffset=0});bundle.Blobs.Add(layout);
  var mesh=new MeshBlob{Tag=Bundle.TAG_BLOB_Mesh,VersionMajor=1,VersionMinor=7,MaterialId=0,RigidBoneIndex=0,IndexBufferIndex=1,IndexCount=3,VertexLayoutIndex=0,Is32BitIndices=true,IsNotShadow=true};mesh.VertexBuffers.Add(new MeshBlob.VertexBufferUsage{Index=0,InputSlot=0,Stride=12});bundle.Blobs.Add(mesh);
  var material=new MaterialBlob{Tag=Bundle.TAG_BLOB_MaterialInstance,VersionMajor=1,Bundle=new Bundle{VersionMajor=1}};material.Metadatas.Add(new IdentifierMetadata{Tag=BundleMetadata.TAG_METADATA_Identifier,Id=0});bundle.Blobs.Add(material);
  if(Rebase(bundle,nativeSk,1,c)>1e-5||mesh.RigidBoneIndex!=1||!ib.Header.GetRawData().SequenceEqual(indexBytes))throw new Exception("Gauge mesh rebinding failed");
  bool refused=false;try{Compensation(Matrix4x4.CreateRotationX(.3f),Matrix4x4.Identity);}catch(InvalidDataException){refused=true;}if(!refused)throw new Exception("Incompatible axes accepted");Console.WriteLine("PASS: generic needle rest/pivot motion and incompatible-axis guard");
 }
}
