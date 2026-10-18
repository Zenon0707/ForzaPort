using System.Numerics;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;
public static class IndicatorRegionPass {
static Bundle Read(string p){using var f=File.OpenRead(p);return VisualRefinement.Read(f);}
public static void Build(string root,string before,string output){
if(Directory.Exists(output))throw new IOException("Stage exists");Directory.CreateDirectory(output);var report=new List<object>();foreach(string side in new[]{"L","R"}){
 string rel=$"prototype_yaris/scene/Exterior/PrimaryLights/headlight{side}_a.modelbin";var b=Read(Path.Combine(root,rel));var original=Read(Path.Combine(before,rel));var amber=b.Blobs.OfType<MaterialBlob>().Single(m=>MaterialBindings.Id(m)==7);short id=(short)b.Blobs.OfType<MaterialBlob>().Count();b.Blobs.Add(MaterialBindings.CloneWithId(amber,id));int mi=b.Blobs.FindIndex(x=>x is MaterialBlob m&&MaterialBindings.Id(m)==7);b.Blobs[mi]=MaterialBindings.CloneWithId(original.Blobs.OfType<MaterialBlob>().Single(m=>MaterialBindings.Id(m)==7),7);
 var vb=b.Blobs.OfType<VertexBufferBlob>().ToDictionary(x=>(int)x.Metadatas.OfType<IdentifierMetadata>().Single().Id);var ib=b.Blobs.OfType<IndexBufferBlob>().ToDictionary(x=>(int)x.Metadatas.OfType<IdentifierMetadata>().Single().Id);var centre=new Vector3(side=="L"?-.49562f:.49562f,.56469f,1.84887f);int total=0,draws=0;var regions=new List<object>();short reflector=(short)(side=="L"?7:6);
 foreach(var m in b.Blobs.OfType<MeshBlob>().Where(m=>m.MaterialId==reflector&&m.IsNotShadow&&(m.LODFlags&3)!=0).ToArray()){
  var u=m.VertexBuffers.Single(v=>v.InputSlot==0);if(u.Stride!=12)throw new InvalidDataException("Float positions required");var vertices=vb[u.Index].Header.GetRawData();var buffer=ib[m.IndexBufferIndex];var indices=buffer.Header.GetRawData();int size=m.Is32BitIndices?4:2;if(buffer.Header.Stride!=size)throw new InvalidDataException("Index stride");using var selected=new MemoryStream();int triangles=0;
  for(int j=0;j<m.IndexCount;j+=3){var points=new Vector3[3];for(int k=0;k<3;k++){int at=m.IndexBufferOffset+(m.IndexBufferDrawOffset+j+k)*size;int ix=(size==4?(int)BitConverter.ToUInt32(indices,at):BitConverter.ToUInt16(indices,at))+m.IndexedVertexOffset;int off=(int)u.Offset+ix*12;points[k]=new Vector3(BitConverter.ToSingle(vertices,off),BitConverter.ToSingle(vertices,off+4),BitConverter.ToSingle(vertices,off+8));}var centroid=(points[0]+points[1]+points[2])/3; if(points.Any(p=>Vector3.Distance(p,centre)>.045f))continue;int start=m.IndexBufferOffset+(m.IndexBufferDrawOffset+j)*size;selected.Write(indices,start,3*size);triangles++;}
  if(triangles==0)continue;var wrapper=new Bundle{VersionMajor=1};wrapper.Blobs.Add(m);using var ms=new MemoryStream();wrapper.SerializeConverted(ms);ms.Position=0;var copy=VisualRefinement.Read(ms).Blobs.OfType<MeshBlob>().Single();copy.LODFlags=127;copy.MaterialId=id;copy.MaterialGroups=new(){new short[]{id}};copy.IndexBufferOffset=indices.Length;copy.IndexBufferDrawOffset=0;copy.IndexCount=triangles*3;copy.IsOpaque=false;copy.IsTransparent=true;copy.IsShadow=false;copy.IsNotShadow=true;copy.IsDecal=false;copy.BucketOrder=2;copy.NameSuffix="indicator-inner-region";var tail=selected.ToArray();var combined=new byte[indices.Length+tail.Length];indices.CopyTo(combined,0);tail.CopyTo(combined,indices.Length);buffer.Header.SetRawData(combined,combined.Length/size,(ushort)size);b.Blobs.Add(copy);regions.Add(new{m.LODFlags,triangles,originalTriangles=m.IndexCount/3});draws++;total+=triangles;
 }
 if(total==0)throw new InvalidDataException("Empty authored indicator region");foreach(var h in b.Blobs.OfType<ModelBlob>()){h.MeshCount=(ushort)b.Blobs.OfType<MeshBlob>().Count();h.MaterialCount=(ushort)b.Blobs.OfType<MaterialBlob>().Count();}MaterialBindings.Validate(b);var dest=Path.Combine(output,rel);Directory.CreateDirectory(Path.GetDirectoryName(dest)!);using(var f=File.Create(dest))b.SerializeConverted(f);MaterialBindings.Validate(Read(dest));report.Add(new{side,centre,radiusMetres=.045,draws,triangles=total,regions,restored="original chrome reflector7",preserved="DRL9 and projector0"});
}File.WriteAllText(Path.Combine(output,"indicator-region-report.json"),JsonSerializer.Serialize(report,new JsonSerializerOptions{WriteIndented=true}));
}
}


