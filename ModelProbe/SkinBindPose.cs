using System.Numerics;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;
using ForzaTools.CarScene;
using System.IO.Compression;
using System.Text.Json;

// Explicit preview only. This is not a translator for native animated skinning.
public static class SkinBindPose {
 static int Id(BundleBlob b)=>checked((int)b.Metadatas.OfType<IdentifierMetadata>().Single().Id);
 public static (int bone,float weight)[] Decode(byte[] bytes,int offset,int count,int boneCount){
  if(count<1||count>4||offset<0||offset>bytes.Length-count*4)throw new InvalidDataException("Skin element bounds");
  var result=new List<(int,float)>();float sum=0;
  for(int i=0;i<count;i++){
   float weight=(float)BitConverter.UInt16BitsToHalf(BitConverter.ToUInt16(bytes,offset+i*4));
   float bone=(float)BitConverter.UInt16BitsToHalf(BitConverter.ToUInt16(bytes,offset+i*4+2));
   if(!float.IsFinite(weight)||weight<0||weight>1)throw new InvalidDataException("Skin weight invalid");
   if(weight==0)continue;
   if(!float.IsFinite(bone)||bone!=MathF.Truncate(bone)||bone<0||bone>=boneCount)throw new InvalidDataException("Skin bone invalid");
   result.Add(((int)bone,weight));sum+=weight;
  }
  if(MathF.Abs(sum-1)>count*0.00025f)throw new InvalidDataException("Skin weights not normalized");
  return result.ToArray();
 }
 public static object Prepare(Bundle b){
  var skeleton=b.Blobs.OfType<SkeletonBlob>().Single();
  if(skeleton.Bones.Count==0||skeleton.Bones[0].ParentId!=-1||skeleton.Bones[0].Matrix!=Matrix4x4.Identity)throw new InvalidDataException("Static preview requires identity source model root");
  var skin=b.Blobs.OfType<SkinBufferBlob>().ToDictionary(Id);var indices=b.Blobs.OfType<IndexBufferBlob>().ToDictionary(Id);
  var rows=new List<object>();int draws=0,mixed=0;var names=new HashSet<string>();long corners=0;
  foreach(var mesh in b.Blobs.OfType<MeshBlob>()){
   if(mesh.SkinningElementsCount==0)continue;
   if(mesh.RigidBoneIndex!=0)throw new InvalidDataException("Skinned draw root convention unsupported");
   if(!skin.TryGetValue(mesh.SkinningDataBufferIndex,out var buffer))throw new InvalidDataException("Missing skin buffer");
   var h=buffer.Header;int count=mesh.SkinningElementsCount;
   if((int)h.Format!=34||h.SubElementCount!=count||h.Stride!=count*4||h.GetRawData().Length!=h.Length*h.Stride)throw new InvalidDataException("Unknown skin encoding");
   var bytes=h.GetRawData();var ib=indices[mesh.IndexBufferIndex].Header.GetRawData();int width=mesh.Is32BitIndices?4:2;var used=new HashSet<int>();var bones=new HashSet<int>();
   for(int j=0;j<mesh.IndexCount;j++){
    int at=checked(mesh.IndexBufferOffset+(mesh.IndexBufferDrawOffset+j)*width);
    if(at<0||at>ib.Length-width)throw new InvalidDataException("Skin index-buffer bounds");
    int vertex=checked((width==4?(int)BitConverter.ToUInt32(ib,at):BitConverter.ToUInt16(ib,at))+mesh.IndexedVertexOffset);
    if(vertex<0||vertex>=h.Length)throw new InvalidDataException("Unknown skin vertex indexing");
    if(used.Add(vertex)){
     var weights=Decode(bytes,vertex*h.Stride,count,skeleton.Bones.Count);
     if(weights.Length>1)mixed++;
     foreach(var w in weights){bones.Add(w.bone);names.Add(skeleton.Bones[w.bone].Name);}
    }
    corners++;
   }
   rows.Add(new{draw=draws,vertices=used.Count,bones=bones.Select(i=>skeleton.Bones[i].Name).OrderBy(n=>n).ToArray(),influences=count});draws++;
  }
  if(draws==0)throw new InvalidDataException("No supported skin draws");
  // Freeze only after every referenced vertex has passed the bounded audit.
  foreach(var mesh in b.Blobs.OfType<MeshBlob>().Where(m=>m.SkinningElementsCount!=0)){mesh.SkinningElementsCount=0;mesh.SkinningDataBufferIndex=-1;}
  b.Blobs.RemoveAll(x=>x is SkinBufferBlob);
  // The native loader uses this count to enumerate buffers. Removed skin data
  // must not leave phantom buffers in the model header.
  foreach(var header in b.Blobs.OfType<ModelBlob>())header.BuffersCount=checked((ushort)b.Blobs.Count(x=>x is VertexBufferBlob||x is IndexBufferBlob||x is MorphBufferBlob||x is SkinBufferBlob));
  return new{status="EXPERIMENTAL_STATIC_BIND_POSE_ONLY",draws,checkedCorners=corners,mixedInfluenceVertices=mixed,bones=names.OrderBy(n=>n),meshes=rows,limits=new[]{"Preserves decoded source model-root rest positions; does not evaluate animated skin matrices","Steering wheel and paddles are fixed in this preview; no driver IK, steering rotation or exhaust flex","Requires visual fit confirmation before use; native materials remain approximations"}};
 }
 public static void Test(){
  var one=Convert.FromHexString("003CC04E");if(Decode(one,0,1,40).Single()!=(27,1f))throw new Exception("Half skin decode");
  var rounded=Decode(Convert.FromHexString("333BC04C662E004D"),0,2,40);if(rounded.Length!=2)throw new Exception("Half quantization tolerance");
  var mixed=Decode(Convert.FromHexString("0038804D0038404D"),0,2,40);if(mixed.Length!=2||mixed.Sum(w=>w.weight)!=1)throw new Exception("Mixed skin decode");
  foreach(var bad in new[]{Convert.FromHexString("0000C04E"),Convert.FromHexString("007EC04E"),Convert.FromHexString("003C007C")}){bool rejected=false;try{Decode(bad,0,1,40);}catch(InvalidDataException){rejected=true;}if(!rejected)throw new Exception("Malformed skin accepted");}
  Console.WriteLine("PASS: bounded half-float skin decoding, normalized mixed weights, invalid weight/bone rejection");
 }
 public static void Stage(string own,string sourceZip,string entry,string converted,string output){
  if(Directory.Exists(output))throw new IOException("Fresh output required");
  string Norm(string s)=>s.Replace('\\','/').ToLowerInvariant();
  string relative=Norm(entry);if(relative.StartsWith('/')||relative.Contains(':')||relative.Split('/').Contains(".."))throw new InvalidDataException("Unsafe source part path");
  using var z=ZipFile.OpenRead(sourceZip);var original=VisualRefinement.Entry(z,entry);var audit=Prepare(original);
  Bundle model;using(var f=File.OpenRead(converted))model=VisualRefinement.Read(f);MaterialBindings.Validate(model);
  if(model.Blobs.OfType<MeshBlob>().Any(m=>m.SkinningElementsCount!=0)||model.Blobs.OfType<SkinBufferBlob>().Any())throw new InvalidDataException("Preview still contains skinning");
  var source=new CarbinFile();var se=z.Entries.Single(e=>e.FullName.EndsWith(".carbin",StringComparison.OrdinalIgnoreCase));using(var ms=new MemoryStream()){using(var f=se.Open())f.CopyTo(ms);ms.Position=0;source.Load(ms);}
  var sourceModels=source.Scene.NonUpgradableParts.SelectMany(p=>p.Part.Models).Concat(source.Scene.UpgradableParts.SelectMany(p=>p.Upgrades.SelectMany(u=>u.Models))).Concat(source.Scene.UpgradableParts.SelectMany(p=>p.SharedModels.Select(s=>s.Model))).Where(m=>Norm(m.Path).EndsWith('/'+relative)).ToArray();
  if(sourceModels.Length==0||sourceModels.Any(m=>!m.Transform.IsIdentity))throw new InvalidDataException("Source part absent or scene placement not identity");
  if(sourceModels.Select(m=>(m.LODDetails.Value,m.DrawGroups.Value)).Distinct().Count()!=1)throw new InvalidDataException("Ambiguous source part visibility");
  var scene=new CarbinFile();var scenePath=Directory.GetFiles(own,"*.carbin",SearchOption.TopDirectoryOnly).Single();using(var f=File.OpenRead(scenePath))scene.Load(f);
  string path=@"game:\media\cars\"+scene.Scene.MediaName.ToLowerInvariant()+@"\source_shell\"+relative.Replace('/','\\');
  var all=scene.Scene.NonUpgradableParts.SelectMany(p=>p.Part.Models).Concat(scene.Scene.UpgradableParts.SelectMany(p=>p.Upgrades.SelectMany(u=>u.Models))).Concat(scene.Scene.UpgradableParts.SelectMany(p=>p.SharedModels.Select(s=>s.Model)));
  if(all.Any(m=>Norm(m.Path)==Norm(path)))throw new InvalidDataException("Part already linked; explicit replacement required");
  var src=sourceModels[0];var added=new CarRenderModel{Version=15,Path=path,Transform=Matrix4x4.Identity,LODDetails=new LODFlags((ushort)(src.LODDetails.Value&127)),DrawGroups=new DrawGroups(src.DrawGroups.Value&127),BoneId=0,BoneName="<root>",SnapToParent=false,AOSwatchPath=""};
  added.MaterialIndexes.AddRange(BodyPaintPolicy.Bindings(model));scene.Scene.NonUpgradableParts.Single(p=>p.Type.ToString()=="CarBody").Part.Models.Add(added);
  Directory.CreateDirectory(output);GeometryEquivalence.Run(sourceZip,entry,converted,Path.Combine(output,"geometry.json"));
  string dest=Path.Combine(output,"source_shell",relative.Replace('/',Path.DirectorySeparatorChar));Directory.CreateDirectory(Path.GetDirectoryName(dest)!);File.Copy(converted,dest);
  using(var f=File.Create(Path.Combine(output,Path.GetFileName(scenePath))))scene.Save(f);
  File.WriteAllText(Path.Combine(output,"attachment-report.json"),JsonSerializer.Serialize(new{status="STAGED_STATIC_ATTACHMENT_NOT_INSTALLED",source=entry,target=path,audit,limits=new[]{"Fixed model-root rest-pose preview; no steering rotation, paddle animation or exhaust flex","No native skeleton, physics, lighting or other existing model changed"}},new JsonSerializerOptions{WriteIndented=true}));
 }
}
