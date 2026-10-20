using System.Numerics;
using System.Text.Json;
using System.IO.Compression;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;
public static class WheelAudit {
public static void Motion(string input,string output){
 var rows=new List<object>();
 void Inspect(Stream f,string name){var b=new Bundle();b.Load(f);rows.Add(new{file=name,headers=b.Blobs.OfType<ModelBlob>().Select(h=>new{h.MeshCount,h.BuffersCount,h.VertexLayoutCount,h.LODFlags,h.MinLOD,h.MaxLOD}),morphNames=b.Blobs.OfType<MorphBlob>().SelectMany(m=>m.Strings),morphBuffers=b.Blobs.OfType<MorphBufferBlob>().Select(m=>new{id=m.Metadatas.OfType<IdentifierMetadata>().Single().Id,m.VersionMajor,m.VersionMinor,m.Header.Length,m.Header.Stride,m.Header.SubElementCount,format=(int)m.Header.Format,hash=Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(m.Header.GetRawData()))}),meshes=b.Blobs.OfType<MeshBlob>().Select(m=>new{names=m.Metadatas.OfType<NameMetadata>().Select(n=>n.Name),m.MaterialId,m.LODFlags,m.RigidBoneIndex,m.MorphDataBufferIndex,m.MorphTargetCount,m.IsMorphDamage,m.SourceMeshIndex,m.SkinningDataBufferIndex,m.SkinningElementsCount,m.IsNotShadow,m.IsOpaque,m.IsTransparent,m.IndexCount,m.VertexLayoutIndex})});}
 if(input.EndsWith(".zip",StringComparison.OrdinalIgnoreCase)){using var z=ZipFile.OpenRead(input);foreach(var e in z.Entries.Where(e=>e.FullName.EndsWith("_wheel_LF.modelbin",StringComparison.OrdinalIgnoreCase)||e.FullName.EndsWith("_wheelLF.modelbin",StringComparison.OrdinalIgnoreCase))){using var ms=new MemoryStream();using(var f=e.Open())f.CopyTo(ms);ms.Position=0;Inspect(ms,e.FullName);}}
 else{using var f=File.OpenRead(input);Inspect(f,input);}
 File.WriteAllText(output,JsonSerializer.Serialize(rows,new JsonSerializerOptions{WriteIndented=true}));
}
public static void Run(string input,string output){
var rows=new List<object>();
void Inspect(Stream stream,string name){var b=new Bundle();b.Load(stream);var sk=b.Blobs.OfType<SkeletonBlob>().Single();var vb=b.Blobs.OfType<VertexBufferBlob>().ToDictionary(v=>(int)v.Metadatas.OfType<IdentifierMetadata>().Single().Id);var ib=b.Blobs.OfType<IndexBufferBlob>().ToDictionary(v=>(int)v.Metadatas.OfType<IdentifierMetadata>().Single().Id);
foreach(var m in b.Blobs.OfType<MeshBlob>()){
var u=m.VertexBuffers.Single(v=>v.InputSlot==0);var data=vb[u.Index].Header.GetRawData();var indices=ib[m.IndexBufferIndex].Header.GetRawData();var min=new Vector3(float.PositiveInfinity);var max=new Vector3(float.NegativeInfinity);int size=m.Is32BitIndices?4:2;
for(int j=0;j<m.IndexCount;j++){int at=m.IndexBufferOffset+(m.IndexBufferDrawOffset+j)*size;int idx=(size==4?(int)BitConverter.ToUInt32(indices,at):BitConverter.ToUInt16(indices,at))+m.IndexedVertexOffset;int o=(int)u.Offset+idx*(int)u.Stride;Vector3 p;
if(u.Stride==8){float D(int k)=>Math.Max(-1f,BitConverter.ToInt16(data,o+k*2)/32767f);p=new Vector3(D(0)*m.PositionScale.X+m.PositionTranslate.X,D(1)*m.PositionScale.Y+m.PositionTranslate.Y,D(2)*m.PositionScale.Z+m.PositionTranslate.Z);}else if(u.Stride==12)p=new Vector3(BitConverter.ToSingle(data,o),BitConverter.ToSingle(data,o+4),BitConverter.ToSingle(data,o+8));else throw new InvalidDataException("Unsupported wheel position layout");min=Vector3.Min(min,p);max=Vector3.Max(max,p);}
rows.Add(new{file=name,shader=b.Blobs.OfType<MaterialBlob>().FirstOrDefault(x=>(int)x.Metadatas.OfType<IdentifierMetadata>().Single().Id==m.MaterialId)?.Bundle?.Blobs.OfType<MaterialResourceBlob>().FirstOrDefault()?.Path,material=m.MaterialId,m.IsOpaque,m.IsTransparent,m.IsShadow,m.IsNotShadow,m.IsDecal,m.BucketOrder,lodFlags=m.LODFlags,minLOD=m.LODLevel1,maxLOD=m.LODLevel2,nameSuffix=m.NameSuffix,bone=m.RigidBoneIndex,boneName=sk.Bones[m.RigidBoneIndex].Name,skinning=m.SkinningElementsCount,indices=m.IndexCount,min=new[]{min.X,min.Y,min.Z},max=new[]{max.X,max.Y,max.Z},bones=sk.Bones.Select(x=>new{x.Name,x.ParentId,matrix=new[]{x.Matrix.M11,x.Matrix.M12,x.Matrix.M13,x.Matrix.M21,x.Matrix.M22,x.Matrix.M23,x.Matrix.M31,x.Matrix.M32,x.Matrix.M33,x.Matrix.M41,x.Matrix.M42,x.Matrix.M43}})});
}}
if(input.EndsWith(".zip",StringComparison.OrdinalIgnoreCase)){using var z=ZipFile.OpenRead(input);foreach(var e in z.Entries.Where(e=>e.FullName.EndsWith("_wheel_LF.modelbin",StringComparison.OrdinalIgnoreCase)||e.FullName.EndsWith("_WheelLF.modelbin",StringComparison.OrdinalIgnoreCase))){using var f=e.Open();using var ms=new MemoryStream();f.CopyTo(ms);ms.Position=0;Inspect(ms,e.FullName);}}else{using var f=File.OpenRead(input);Inspect(f,input);}
File.WriteAllText(output,JsonSerializer.Serialize(rows,new JsonSerializerOptions{WriteIndented=true}));
}}
