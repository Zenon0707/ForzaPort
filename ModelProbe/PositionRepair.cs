using System.Numerics;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;
public static class PositionRepair {
static int Id(BundleBlob b)=>(int)b.Metadatas.OfType<IdentifierMetadata>().First().Id;
public static object Apply(Bundle source,Bundle target,Bundle native) {
var srcVB=source.Blobs.OfType<VertexBufferBlob>().ToDictionary(Id);var dstVB=target.Blobs.OfType<VertexBufferBlob>().ToDictionary(Id);
var ib=source.Blobs.OfType<IndexBufferBlob>().ToDictionary(Id);var sm=source.Blobs.OfType<MeshBlob>().ToArray();var dm=target.Blobs.OfType<MeshBlob>().ToArray();
var samples=new Dictionary<(int,int),Vector3>();var variants=new Dictionary<(int,Vector4,Vector4),int>();var counts=new Dictionary<int,int>();var used=new HashSet<int>();int splitBuffers=0;
int ClonePositionBuffer(int id){var wrapper=new Bundle{VersionMajor=1,VersionMinor=0};wrapper.Blobs.Add(dstVB[id]);using var stream=new MemoryStream();wrapper.SerializeConverted(stream);stream.Position=0;var copy=new Bundle();copy.Load(stream);var vb=copy.Blobs.OfType<VertexBufferBlob>().Single();int fresh=target.Blobs.Where(x=>x is VertexBufferBlob||x is IndexBufferBlob||x is MorphBufferBlob||x is SkinBufferBlob).Select(Id).DefaultIfEmpty(-1).Max()+1;vb.Metadatas.OfType<IdentifierMetadata>().Single().Id=(uint)fresh;target.Blobs.Add(vb);dstVB[fresh]=vb;splitBuffers++;return fresh;}

for(int i=0;i<sm.Length;i++) {
 var m=sm[i];var u=m.VertexBuffers.Single(v=>v.InputSlot==0);var h=srcVB[u.Index].Header;if(h.Stride!=8||u.Stride!=8||u.Offset%8!=0)throw new InvalidDataException("Unsupported packed position stream");
 var key=(u.Index,m.PositionScale,m.PositionTranslate);if(!variants.TryGetValue(key,out int targetId)){targetId=used.Add(u.Index)?u.Index:ClonePositionBuffer(u.Index);variants[key]=targetId;}counts[targetId]=h.Length;
 var bytes=h.GetRawData();var indices=ib[m.IndexBufferIndex].Header.GetRawData();int size=m.Is32BitIndices?4:2;
 for(int j=0;j<m.IndexCount;j++){
 int at=m.IndexBufferOffset+(m.IndexBufferDrawOffset+j)*size;int v=(size==4?(int)BitConverter.ToUInt32(indices,at):BitConverter.ToUInt16(indices,at))+m.IndexedVertexOffset;int physical=(int)(u.Offset/8)+v;int off=physical*8;
 float D(int n)=>Math.Max(-1f,BitConverter.ToInt16(bytes,off+n*2)/32767f);
 var pos=new Vector3(D(0)*m.PositionScale.X+m.PositionTranslate.X,D(1)*m.PositionScale.Y+m.PositionTranslate.Y,D(2)*m.PositionScale.Z+m.PositionTranslate.Z);
 if(!float.IsFinite(pos.X+pos.Y+pos.Z))throw new InvalidDataException("Nonfinite position");
 if(samples.TryGetValue((targetId,physical),out var old)&&Vector3.Distance(old,pos)>1e-5)throw new InvalidDataException("Conflicting shared position transform");samples[(targetId,physical)]=pos;
 }
 var du=dm[i].VertexBuffers.Single(v=>v.InputSlot==0);du.Index=targetId;du.Offset=u.Offset/8*12;du.Stride=12;dm[i].PositionScale=Vector4.One;dm[i].PositionTranslate=Vector4.Zero;
}
foreach(var group in samples.GroupBy(s=>s.Key.Item1)){
 var count=counts[group.Key];var data=new byte[count*12];foreach(var s in group){int o=s.Key.Item2*12;BitConverter.TryWriteBytes(data.AsSpan(o,4),s.Value.X);BitConverter.TryWriteBytes(data.AsSpan(o+4,4),s.Value.Y);BitConverter.TryWriteBytes(data.AsSpan(o+8,4),s.Value.Z);}dstVB[group.Key].Header.SetRawData(data,count,12);
}
foreach(var header in target.Blobs.OfType<ModelBlob>())header.BuffersCount=checked((ushort)target.Blobs.Count(x=>x is VertexBufferBlob||x is IndexBufferBlob||x is MorphBufferBlob||x is SkinBufferBlob));
foreach(var l in target.Blobs.OfType<VertexLayoutBlob>())for(int i=0;i<l.Elements.Count;i++)if(l.SemanticNames[l.Elements[i].SemanticNameIndex]=="POSITION"){l.Elements[i].Format=(ForzaTools.Shared.DXGI_FORMAT)6;l.PackedFormats[i]=(ForzaTools.Shared.DXGI_FORMAT)3;}
var min=new Vector3(float.PositiveInfinity);var max=new Vector3(float.NegativeInfinity);foreach(var v in samples.Values){min=Vector3.Min(min,v);max=Vector3.Max(max,v);}
if(native==null){var extent=max-min;if(extent.X>10||extent.Y>10||extent.Z>10||min.Length()>20||max.Length()>20)throw new InvalidDataException("Decoded car-part bounds exceed prototype limits");return new{splitPositionBuffers=splitBuffers,vertices=samples.Count,min=new[]{min.X,min.Y,min.Z},max=new[]{max.X,max.Y,max.Z},validation="finite decoded source positions; no native geometric reference"};}
var nv=native.Blobs.OfType<VertexBufferBlob>().ToDictionary(Id);var nmin=new Vector3(float.PositiveInfinity);var nmax=new Vector3(float.NegativeInfinity);
foreach(var mesh in native.Blobs.OfType<MeshBlob>()) {var u=mesh.VertexBuffers.Single(v=>v.InputSlot==0);var h=nv[u.Index].Header;if(h.Stride!=12)throw new InvalidDataException("Native position stride is not float3");var d=h.GetRawData();for(int at=(int)u.Offset;at+12<=d.Length;at+=12){var v=new Vector3(BitConverter.ToSingle(d,at),BitConverter.ToSingle(d,at+4),BitConverter.ToSingle(d,at+8));nmin=Vector3.Min(nmin,v);nmax=Vector3.Max(nmax,v);}}
float error=Math.Max(Vector3.Distance(min,nmin),Vector3.Distance(max,nmax));if(error>0.01f)throw new InvalidDataException($"Bounds differ from native reference by {error} metres");
return new{splitPositionBuffers=splitBuffers,vertices=samples.Count,min=new[]{min.X,min.Y,min.Z},max=new[]{max.X,max.Y,max.Z},nativeMin=new[]{nmin.X,nmin.Y,nmin.Z},nativeMax=new[]{nmax.X,nmax.Y,nmax.Z},boundsErrorMetres=error};
}
}
