using System.Numerics;
using System.Text.Json;
using System.IO.Compression;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;
using ForzaTechStudio.Services;

public static class SteeringRecovery {
 static Bundle Read(string p){using var f=File.OpenRead(p);return VisualRefinement.Read(f);}
 static int Id(BundleBlob b)=>(int)b.Metadatas.OfType<IdentifierMetadata>().Single().Id;
 static Matrix4x4 World(SkeletonBlob s,int i){var m=Matrix4x4.Identity;var seen=new HashSet<int>();while(i>=0){if(i>=s.Bones.Count||!seen.Add(i))throw new InvalidDataException("Bone hierarchy");m*=s.Bones[i].Matrix;i=s.Bones[i].ParentId;}return m;}
 static float[] Values(Matrix4x4 m)=>new[]{m.M11,m.M12,m.M13,m.M14,m.M21,m.M22,m.M23,m.M24,m.M31,m.M32,m.M33,m.M34,m.M41,m.M42,m.M43,m.M44};
 static byte[] LocalBytes(Matrix4x4 m){if(!Matrix4x4.Decompose(m,out var scale,out var rot,out var pos))throw new InvalidDataException("Local decomposition");rot=Quaternion.Normalize(rot);using var ms=new MemoryStream();using(var w=new BinaryWriter(ms,System.Text.Encoding.UTF8,true)){w.Write(7u);foreach(var v in new[]{pos.X,pos.Y,pos.Z,rot.X,rot.Y,rot.Z,rot.W,scale.X,0,0,0,scale.Y,0,0,0,scale.Z})w.Write(v);}return ms.ToArray();}
 static void Save(Bundle b,string p){MaterialBindings.Validate(b);using(var f=File.Create(p))b.SerializeConverted(f);MaterialBindings.Validate(Read(p));}
 public static void Stage(string sourceZip,string currentModel,string flatPath,string grannyPath,string output){
  if(Directory.Exists(output))throw new IOException("Fresh steering stage required");Directory.CreateDirectory(output);
  using var src=ZipFile.OpenRead(sourceZip);var source=VisualRefinement.Entry(src,src.Entries.Single(e=>e.FullName.EndsWith("/steeringwheel_a.modelbin",StringComparison.OrdinalIgnoreCase)).FullName);
  var sourceSk=source.Blobs.OfType<SkeletonBlob>().Single();int sourcePivot=sourceSk.Bones.FindIndex(b=>b.Name=="boneSteeringWheelSpindle");if(sourcePivot<0)throw new InvalidDataException("Missing source spindle");
  bool frozenSource=source.Blobs.OfType<MeshBlob>().Any(m=>m.SkinningElementsCount!=0);if(frozenSource)SkinBindPose.Prepare(source);
  foreach(var draw in source.Blobs.OfType<MeshBlob>()){
   if(draw.SkinningElementsCount!=0)throw new InvalidDataException("Skinned wheel requires separate adapter");
   if(frozenSource)continue; // Explicit bind-pose wheel geometry; all draws follow the native spindle.
   int at=draw.RigidBoneIndex;var seen=new HashSet<int>();while(at!=sourcePivot){if(at<0||at>=sourceSk.Bones.Count||!seen.Add(at))throw new InvalidDataException("Wheel draw outside steering subtree");at=sourceSk.Bones[at].ParentId;}
  }
  var b=Read(currentModel);var embedded=b.Blobs.OfType<SkeletonBlob>().Single();var flat=Read(flatPath);var sk=flat.Blobs.OfType<SkeletonBlob>().Single();int pivot=sk.Bones.FindIndex(x=>x.Name=="boneSteeringWheelSpindle");if(pivot<0)throw new InvalidDataException("Missing native spindle");
  var desired=World(sk,pivot);desired.Translation=World(sourceSk,sourcePivot).Translation;if(!Matrix4x4.Invert(desired,out var inverse))throw new InvalidDataException("Singular spindle");
  var meshes=b.Blobs.OfType<MeshBlob>().ToArray();if(meshes.Length!=source.Blobs.OfType<MeshBlob>().Count()||meshes.Any(m=>m.SkinningElementsCount!=0))throw new InvalidDataException("Wheel correspondence");
  var buffers=b.Blobs.OfType<VertexBufferBlob>().ToDictionary(Id);var indices=b.Blobs.OfType<IndexBufferBlob>().ToDictionary(Id);var edits=new Dictionary<(int,int),Vector3>();var original=new List<(Vector3 position,int buffer,int offset)>();var normalDone=new HashSet<(int,int)>();
  foreach(var mesh in meshes){var transform=World(embedded,mesh.RigidBoneIndex)*inverse;var usage=mesh.VertexBuffers.Single(v=>v.InputSlot==0);if(usage.Stride!=12)throw new InvalidDataException("Wheel requires float3 positions");var data=buffers[usage.Index].Header.GetRawData();var ib=indices[mesh.IndexBufferIndex].Header.GetRawData();int size=mesh.Is32BitIndices?4:2;
   for(int j=0;j<mesh.IndexCount;j++){int at=checked(mesh.IndexBufferOffset+(mesh.IndexBufferDrawOffset+j)*size);int ix=checked((size==4?(int)BitConverter.ToUInt32(ib,at):BitConverter.ToUInt16(ib,at))+mesh.IndexedVertexOffset);int off=checked((int)usage.Offset+ix*12);var value=new Vector3(BitConverter.ToSingle(data,off),BitConverter.ToSingle(data,off+4),BitConverter.ToSingle(data,off+8));var rest=Vector3.Transform(value,World(embedded,mesh.RigidBoneIndex));var next=Vector3.Transform(value,transform);var key=(usage.Index,off);if(edits.TryGetValue(key,out var previous)&&Vector3.Distance(previous,next)>1e-5f)throw new InvalidDataException("Shared wheel transform conflict");edits[key]=next;original.Add((rest,usage.Index,off));}
   IntegrationPass.RebaseNormals(b,mesh,transform,normalDone);mesh.RigidBoneIndex=(short)pivot;
  }
  foreach(var group in edits.GroupBy(k=>k.Key.Item1)){var vb=buffers[group.Key];var data=vb.Header.GetRawData();foreach(var edit in group){int at=edit.Key.Item2;BitConverter.TryWriteBytes(data.AsSpan(at,4),edit.Value.X);BitConverter.TryWriteBytes(data.AsSpan(at+4,4),edit.Value.Y);BitConverter.TryWriteBytes(data.AsSpan(at+8,4),edit.Value.Z);}vb.Header.SetRawData(data,vb.Header.Length,vb.Header.Stride);}
  if(!Matrix4x4.Invert(World(sk,sk.Bones[pivot].ParentId),out var pi))throw new InvalidDataException("Native parent singular");sk.Bones[pivot].Matrix=desired*pi;
  for(int i=0;i<b.Blobs.Count;i++)if(b.Blobs[i] is SkeletonBlob)b.Blobs[i]=sk;
  Save(b,Path.Combine(output,"steeringwheel_a.modelbin"));Save(flat,Path.Combine(output,"skeleton.modelbin"));
  var reread=Read(Path.Combine(output,"steeringwheel_a.modelbin"));var rv=reread.Blobs.OfType<VertexBufferBlob>().ToDictionary(Id);float error=0;
  foreach(var point in original){var raw=rv[point.buffer].Header.GetRawData();var local=new Vector3(BitConverter.ToSingle(raw,point.offset),BitConverter.ToSingle(raw,point.offset+4),BitConverter.ToSingle(raw,point.offset+8));error=Math.Max(error,Vector3.Distance(point.position,Vector3.Transform(local,desired)));}if(error>1e-5f)throw new InvalidDataException("Wheel rest geometry moved");
  var parsed=new GrannyParserService().Parse(grannyPath);if(!parsed.IsValid||parsed.Skeletons.Count!=1)throw new InvalidDataException("Native Granny skeleton not decoded");var bones=parsed.Skeletons[0].Bones;var worlds=new Matrix4x4[bones.Count];var rows=new List<object>();var affected=new bool[bones.Count];bool found=false;
  for(int i=0;i<bones.Count;i++){var bone=bones[i];if(bone.ParentIndex>=i)throw new InvalidDataException("Native parent order");var parent=bone.ParentIndex<0?Matrix4x4.Identity:worlds[bone.ParentIndex];var world=bone.LocalTransform.ToMatrix()*parent;bool moving=bone.Name=="boneSteeringWheel";
   if(moving){world.Translation=desired.Translation;found=true;}worlds[i]=world;affected[i]=moving||(bone.ParentIndex>=0&&affected[bone.ParentIndex]);
   if(!Matrix4x4.Invert(parent,out var parentInverse)||!Matrix4x4.Invert(world,out var wi))throw new InvalidDataException("Singular native bind");
   if(bone.LocalTransformOffset<=0||bone.InverseWorldOffset<=0)throw new InvalidDataException("Missing typed offsets");
   rows.Add(new{name=bone.Name,section=bone.SourceSection,localOffset=bone.LocalTransformOffset,inverseOffset=bone.InverseWorldOffset,localBytes=moving?Convert.ToBase64String(LocalBytes(world*parentInverse)):"",inverseBytes=affected[i]?Convert.ToBase64String(Values(wi).SelectMany(BitConverter.GetBytes).ToArray()):"",world=Values(world)});
  }
  if(!found)throw new InvalidDataException("Native steering controller bone absent");
  File.WriteAllText(Path.Combine(output,"bind-plan.json"),JsonSerializer.Serialize(new{bones=rows},new JsonSerializerOptions{WriteIndented=true}));
  File.WriteAllText(Path.Combine(output,"report.json"),JsonSerializer.Serialize(new{status="STAGED_STEERING_RUNTIME_UNPROVEN",draws=meshes.Length,checkedCorners=original.Count,maxRestPositionError=error,sourcePivot=Values(World(sourceSk,sourcePivot)),targetPivot=Values(desired),limitations=new[]{"Native steering axes retained at source pivot; rotation range requires runtime test","Paddles follow the wheel; independent paddle clips not translated","Driver IK and visibility require separate validation","Native GR2 bind-plan must be applied and re-read before installation"}},new JsonSerializerOptions{WriteIndented=true}));
 }
}
