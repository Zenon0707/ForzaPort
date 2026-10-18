using System.Numerics;
using System.Text.Json;
using System.IO.Compression;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;
using ForzaTechStudio.Services;
public static class MotionPass {
static Bundle Read(string p){using var f=File.OpenRead(p);return VisualRefinement.Read(f);}
static Matrix4x4 World(SkeletonBlob s,int i){var m=Matrix4x4.Identity;while(i>=0){m*=s.Bones[i].Matrix;i=s.Bones[i].ParentId;}return m;}
static float[] Array(Matrix4x4 m)=>new[]{m.M11,m.M12,m.M13,m.M14,m.M21,m.M22,m.M23,m.M24,m.M31,m.M32,m.M33,m.M34,m.M41,m.M42,m.M43,m.M44};
static byte[] TransformBytes(Matrix4x4 m){if(!Matrix4x4.Decompose(m,out var scale,out var q,out var pos))throw new InvalidDataException("Decompose");q=Quaternion.Normalize(q);using var ms=new MemoryStream();using(var w=new BinaryWriter(ms,System.Text.Encoding.UTF8,true)){w.Write(7u);foreach(float v in new[]{pos.X,pos.Y,pos.Z,q.X,q.Y,q.Z,q.W,scale.X,0,0,0,scale.Y,0,0,0,scale.Z})w.Write(v);}return ms.ToArray();}
static void Save(Bundle b,string p){MaterialBindings.Validate(b);Directory.CreateDirectory(Path.GetDirectoryName(p)!);using(var f=File.Create(p))b.SerializeConverted(f);MaterialBindings.Validate(Read(p));}
public static void Build(string nativeGranny,string currentGranny,string sourceZip,string nativeZip,string root,string output,bool flipWheel=false){
if(Directory.Exists(output))throw new IOException("Stage exists");Directory.CreateDirectory(output);using var src=ZipFile.OpenRead(sourceZip);using var nat=ZipFile.OpenRead(nativeZip);
var original=new GrannyParserService().Parse(nativeGranny).Skeletons.Single().Bones;var current=new GrannyParserService().Parse(currentGranny).Skeletons.Single().Bones;
var source=VisualRefinement.Entry(src,src.Entries.Single(e=>e.FullName.EndsWith("_skeleton.modelbin",StringComparison.OrdinalIgnoreCase)).FullName).Blobs.OfType<SkeletonBlob>().Single();
var names=new Dictionary<string,string>{{"boneSteeringWheel","boneSteeringWheelSpindle"},{"boneSteeringWheelSpindle","boneSteeringWheelSpindle"},{"boneWiperL","boneWiperL"},{"boneWiperR","boneWiperR"},{"boneWiperBladeL","boneWiperL_blade"},{"boneWiperBladeR","boneWiperR_blade"},{"boneFuel","boneFuel"},{"boneSpeed","boneSpeed"},{"boneTach","boneTach"},{"boneTemp","boneTempEngine"}};
var worlds=current.Select(b=>b.WorldTransform).ToArray();var targets=new Dictionary<string,Matrix4x4>();
for(int i=0;i<current.Count;i++)if(names.TryGetValue(current[i].Name,out var sourceName)){
 var native=original.Single(b=>b.Name==current[i].Name);var si=source.Bones.FindIndex(b=>b.Name==sourceName);if(si<0)throw new InvalidDataException(sourceName);var target=native.WorldTransform;target.Translation=World(source,si).Translation;worlds[i]=target;targets[current[i].Name]=target;
}
var rows=new List<object>();for(int i=0;i<current.Count;i++){
 var b=current[i];var parent=b.ParentIndex<0?Matrix4x4.Identity:worlds[b.ParentIndex];if(!Matrix4x4.Invert(parent,out var pi)||!Matrix4x4.Invert(worlds[i],out var wi))throw new InvalidDataException("Singular");byte[] inv=Array(wi).SelectMany(BitConverter.GetBytes).ToArray();var local=worlds[i]*pi;var native=original.Single(n=>n.Name==b.Name);var delta=local.Translation-native.LocalTransform.ToMatrix().Translation;
 rows.Add(new{name=b.Name,section=b.SourceSection,localOffset=b.LocalTransformOffset,inverseOffset=b.InverseWorldOffset,localBytes=Convert.ToBase64String(TransformBytes(local)),inverseBytes=Convert.ToBase64String(inv),world=Array(worlds[i]),positionDelta=new[]{delta.X,delta.Y,delta.Z},motion=names.ContainsKey(b.Name)});
}
File.WriteAllText(Path.Combine(output,"bind-plan.json"),JsonSerializer.Serialize(rows,new JsonSerializerOptions{WriteIndented=true}));
var flat=Read(Path.Combine(root,"prototype_yaris/scene/toy_yarisgr_21_skeleton.modelbin"));var sk=flat.Blobs.OfType<SkeletonBlob>().Single();var oldWorlds=sk.Bones.Select((b,i)=>World(sk,i)).ToArray();
for(int i=0;i<sk.Bones.Count;i++)if(targets.TryGetValue(sk.Bones[i].Name,out var target)){var parent=sk.Bones[i].ParentId<0?Matrix4x4.Identity:World(sk,sk.Bones[i].ParentId);Matrix4x4.Invert(parent,out var inverse);sk.Bones[i].Matrix=target*inverse;}
Save(flat,Path.Combine(output,"prototype_yaris/scene/toy_yarisgr_21_skeleton.modelbin"));
var records=new List<object>();foreach(var rel in new[]{"Scene/Interior/Dash/steeringWheel_a.modelbin","Scene/Exterior/Engine/wipers_a.modelbin","Scene/Interior/Dash/dashStructure_a.modelbin"}){
 var b=Read(Path.Combine(root,"prototype_yaris",rel));var ob=VisualRefinement.Entry(src,rel);var os=ob.Blobs.OfType<SkeletonBlob>().Single();var currentSk=b.Blobs.OfType<SkeletonBlob>().Single();var od=ob.Blobs.OfType<MeshBlob>().ToArray();var draws=b.Blobs.OfType<MeshBlob>().ToArray();if(od.Length!=draws.Length)throw new InvalidDataException("Draw correspondence");var buffers=b.Blobs.OfType<VertexBufferBlob>().ToDictionary(x=>(int)x.Metadatas.OfType<IdentifierMetadata>().Single().Id);var indices=b.Blobs.OfType<IndexBufferBlob>().ToDictionary(x=>(int)x.Metadatas.OfType<IdentifierMetadata>().Single().Id);var edits=new Dictionary<(int,int),Vector3>();var normalDone=new HashSet<(int,int)>();int count=0;
 for(int k=0;k<draws.Length;k++){
 var old=od[k];string sn=os.Bones[old.RigidBoneIndex].Name;string name=sn=="boneTempEngine"?"boneTemp":sn=="boneWiperL_blade"?"boneWiperBladeL":sn=="boneWiperR_blade"?"boneWiperBladeR":sn;if(!targets.TryGetValue(name,out var desired))continue;var d=draws[k];if(d.SkinningElementsCount!=0)throw new InvalidDataException("Skin not supported");Matrix4x4.Invert(desired,out var inverse);var transform=World(currentSk,d.RigidBoneIndex)*inverse;if(flipWheel&&rel.Contains("steeringWheel")){var sw=World(os,old.RigidBoneIndex);Matrix4x4.Invert(sw,out var si);transform=World(currentSk,d.RigidBoneIndex)*si*Matrix4x4.CreateRotationX(MathF.PI)*sw*inverse;}var u=d.VertexBuffers.Single(v=>v.InputSlot==0);if(u.Stride!=12)throw new InvalidDataException("Position format");var data=buffers[u.Index].Header.GetRawData();var ib=indices[d.IndexBufferIndex].Header.GetRawData();int size=d.Is32BitIndices?4:2;
 for(int j=0;j<d.IndexCount;j++){int at=d.IndexBufferOffset+(d.IndexBufferDrawOffset+j)*size;int ix=(size==4?(int)BitConverter.ToUInt32(ib,at):BitConverter.ToUInt16(ib,at))+d.IndexedVertexOffset;int off=(int)u.Offset+ix*12;var value=Vector3.Transform(new Vector3(BitConverter.ToSingle(data,off),BitConverter.ToSingle(data,off+4),BitConverter.ToSingle(data,off+8)),transform);var key=(u.Index,off);if(edits.TryGetValue(key,out var previous)&&Vector3.Distance(previous,value)>.0001f)throw new InvalidDataException("Shared motion vertex");edits[key]=value;}
 IntegrationPass.RebaseNormals(b,d,transform,normalDone);d.RigidBoneIndex=(short)sk.Bones.FindIndex(v=>v.Name==name);if(d.RigidBoneIndex<0)throw new InvalidDataException(name);count++;
 }
 foreach(var edit in edits){var vb=buffers[edit.Key.Item1];var data=vb.Header.GetRawData();int off=edit.Key.Item2;for(int k=0;k<3;k++)BitConverter.TryWriteBytes(data.AsSpan(off+k*4,4),k==0?edit.Value.X:k==1?edit.Value.Y:edit.Value.Z);vb.Header.SetRawData(data,vb.Header.Length,vb.Header.Stride);}
 for(int k=0;k<b.Blobs.Count;k++)if(b.Blobs[k] is SkeletonBlob)b.Blobs[k]=sk;Save(b,Path.Combine(output,"prototype_yaris",rel));records.Add(new{model=rel,reboundDraws=count});
}
File.WriteAllText(Path.Combine(output,"motion-report.json"),JsonSerializer.Serialize(new{status="staged_runtime_unproven",records,steering=flipWheel?"180 degree source-local X correction, native motion axes/pivot preserved":"native axes at source pivot",wipers="native channels restored; source rest geometry retained",indicators="handled separately by IndicatorRegionPass",driver="RHD donor clips retained; full source IK retarget remains pending"},new JsonSerializerOptions{WriteIndented=true}));
}
}



