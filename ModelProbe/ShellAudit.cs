using System.Numerics;
using System.Text.Json;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;
public static class ShellAudit {
 public static void ProbeMaterial(string modelPath,short id,string nativeZip,string nativeEntry,short nativeId,string output) {
  if(File.Exists(output))throw new IOException("Fresh diagnostic output required");
  using var f=File.OpenRead(modelPath);var b=VisualRefinement.Read(f);using var zip=System.IO.Compression.ZipFile.OpenRead(nativeZip);
  var template=VisualRefinement.Entry(zip,nativeEntry).Blobs.OfType<MaterialBlob>().Single(m=>MaterialBindings.Id(m)==nativeId);
  int at=b.Blobs.FindIndex(x=>x is MaterialBlob m&&MaterialBindings.Id(m)==id);if(at<0)throw new InvalidDataException("Material absent");
  var before=b.Blobs.OfType<VertexBufferBlob>().Select(x=>Convert.ToHexString(x.Header.GetRawData())).ToArray();var indices=b.Blobs.OfType<IndexBufferBlob>().Select(x=>Convert.ToHexString(x.Header.GetRawData())).ToArray();
  b.Blobs[at]=MaterialBindings.CloneWithId(template,id);MaterialBindings.Validate(b);using(var dest=File.Create(output))b.SerializeConverted(dest);
  using var read=File.OpenRead(output);var check=VisualRefinement.Read(read);MaterialBindings.Validate(check);
  if(!before.SequenceEqual(check.Blobs.OfType<VertexBufferBlob>().Select(x=>Convert.ToHexString(x.Header.GetRawData())))||!indices.SequenceEqual(check.Blobs.OfType<IndexBufferBlob>().Select(x=>Convert.ToHexString(x.Header.GetRawData()))))throw new InvalidDataException("Diagnostic changed geometry");
 }
 public static void TextureFromDds(string sourceZip,string entry,string ddsPath,string outputZip) {
  if(File.Exists(outputZip))throw new IOException("Fresh output required");var dds=File.ReadAllBytes(ddsPath);
  if(dds.Length<148||BitConverter.ToUInt32(dds,0)!=0x20534444||BitConverter.ToUInt32(dds,84)!=0x30315844||(BitConverter.ToUInt32(dds,128)!=98&&BitConverter.ToUInt32(dds,128)!=80))throw new InvalidDataException("BC7/BC4 DX10 DDS required");
  uint height=BitConverter.ToUInt32(dds,12),width=BitConverter.ToUInt32(dds,16);uint fmt=BitConverter.ToUInt32(dds,128);int size=checked((int)(((width+3)/4)*((height+3)/4)*(fmt==80?8u:16u)));if(width==0||height==0||dds.Length!=148+size)throw new InvalidDataException("One complete BC7 mip required");
  using var z=System.IO.Compression.ZipFile.OpenRead(sourceZip);var b=VisualRefinement.Entry(z,entry);var t=b.Blobs.OfType<TextureContentBlob>().Single();var h=t.Metadatas.OfType<ForzaTools.Bundles.Metadata.TextureContentHeaderMetadata>().Single();h.ParseWithBlobVersion(t.VersionMajor,t.VersionMinor);var p=h.PCHeader??throw new InvalidDataException("PC template required");
  if(p.Slices.Count!=1||p.Slices[0].Mips.Count!=1||p.Transcoding!=0||(int)p.Slices[0].Encoding!=(fmt==80?3:9))throw new InvalidDataException("Single BC7 PC mip required");p.Width=width;p.Height=height;p.NumMips=1;p.Slices[0].Mips[0].BlobOffset=0;p.Slices[0].Mips[0].BlobSize=(uint)size;t.Data=dds[148..];
  using var target=System.IO.Compression.ZipFile.Open(outputZip,System.IO.Compression.ZipArchiveMode.Create);var e=target.CreateEntry(entry);using var bytes=new MemoryStream();b.SerializeConverted(bytes);bytes.Position=0;using var stream=e.Open();bytes.CopyTo(stream);
 }
 public static void Run(string zipPath,string entry,string output) {
  using var zip=System.IO.Compression.ZipFile.OpenRead(zipPath);
  var b=VisualRefinement.Entry(zip,entry);
  int Id(ForzaTools.Bundles.BundleBlob x)=>(int)x.Metadatas.OfType<IdentifierMetadata>().Single().Id;
  var vb=b.Blobs.OfType<VertexBufferBlob>().ToDictionary(Id);
  var ib=b.Blobs.OfType<IndexBufferBlob>().ToDictionary(Id);
  var skeleton=b.Blobs.OfType<SkeletonBlob>().Single();
  var rows=new List<object>();
  foreach(var m in b.Blobs.OfType<MeshBlob>()) {
   var usage=m.VertexBuffers.Single(u=>u.InputSlot==0);var vertices=vb[usage.Index].Header.GetRawData();var indices=ib[m.IndexBufferIndex].Header.GetRawData();
   var transform=Matrix4x4.Identity;int bone=m.RigidBoneIndex;var seen=new HashSet<int>();while(bone>=0){if(!seen.Add(bone)||bone>=skeleton.Bones.Count)throw new InvalidDataException("Invalid bone");transform*=skeleton.Bones[bone].Matrix;bone=skeleton.Bones[bone].ParentId;}
   var min=new Vector3(float.PositiveInfinity);var max=new Vector3(float.NegativeInfinity);int highCorners=0;
   for(int j=0;j<m.IndexCount;j++) {int size=m.Is32BitIndices?4:2;int io=m.IndexBufferOffset+(m.IndexBufferDrawOffset+j)*size;int index=(size==4?(int)BitConverter.ToUInt32(indices,io):BitConverter.ToUInt16(indices,io))+m.IndexedVertexOffset;int offset=checked((int)usage.Offset+index*(int)usage.Stride);Vector3 p;
    if(usage.Stride==8){float D(int k)=>Math.Max(-1f,BitConverter.ToInt16(vertices,offset+k*2)/32767f);p=new(D(0)*m.PositionScale.X+m.PositionTranslate.X,D(1)*m.PositionScale.Y+m.PositionTranslate.Y,D(2)*m.PositionScale.Z+m.PositionTranslate.Z);}
    else if(usage.Stride==12)p=new(BitConverter.ToSingle(vertices,offset),BitConverter.ToSingle(vertices,offset+4),BitConverter.ToSingle(vertices,offset+8));else throw new InvalidDataException("Position format");
    p=Vector3.Transform(p,transform);min=Vector3.Min(min,p);max=Vector3.Max(max,p);if(p.Y>0.9f)highCorners++;
   }
   rows.Add(new{name=m.Metadatas.OfType<NameMetadata>().FirstOrDefault()?.Name,m.MaterialId,m.MaterialGroups,m.VertexLayoutIndex,m.LODFlags,m.LODLevel1,m.LODLevel2,m.IndexCount,m.IsOpaque,m.IsTransparent,m.IsShadow,m.IsNotShadow,bone=m.RigidBoneIndex,min=new[]{min.X,min.Y,min.Z},max=new[]{max.X,max.Y,max.Z},highCorners});
  }
  File.WriteAllText(output,JsonSerializer.Serialize(new{entry,layouts=b.Blobs.OfType<VertexLayoutBlob>().Select(l=>new{id=Id(l),elements=l.Elements.Select(e=>new{semantic=l.SemanticNames[e.SemanticNameIndex],e.SemanticIndex,e.InputSlot,e.Format,e.AlignedByteOffset})}),model=b.Blobs.OfType<ModelBlob>().Select(x=>new{x.MeshCount,x.MinLOD,x.MaxLOD,x.LODFlags,x.VisibilityFlags}),meshes=rows},new JsonSerializerOptions{WriteIndented=true}));
 }
}
