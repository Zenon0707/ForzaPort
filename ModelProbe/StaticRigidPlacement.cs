using System.Numerics;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;

public static class StaticRigidPlacement
{
    static int Id(BundleBlob b)=>(int)b.Metadatas.OfType<IdentifierMetadata>().Single().Id;
    static int Offset(VertexLayoutBlob layout,D3D12_INPUT_LAYOUT_DESC wanted){int cursor=0;foreach(var e in layout.Elements.Where(e=>e.InputSlot==wanted.InputSlot)){int start=e.AlignedByteOffset<0?cursor:e.AlignedByteOffset;if(ReferenceEquals(e,wanted))return start;int size=(int)e.Format switch{2=>16,6=>12,10 or 13 or 16=>8,28 or 34 or 35 or 37 or 41 or 42=>4,49 or 54 or 57=>2,_=>throw new InvalidDataException("Unknown vertex element size "+e.Format)};cursor=start+size;}throw new InvalidDataException("Element absent");}
    public static void Bake(Bundle target,SkeletonBlob native)
    {
        var meshes=target.Blobs.OfType<MeshBlob>().ToArray();if(meshes.Length==0)return;
        if(meshes.Any(m=>m.SkinningElementsCount!=0))return; // Explicitly retained unresolved; caller records this limitation.
        var skeleton=target.Blobs.OfType<SkeletonBlob>().Single();var vb=target.Blobs.OfType<VertexBufferBlob>().ToDictionary(Id);var ib=target.Blobs.OfType<IndexBufferBlob>().ToDictionary(Id);
        var changes=new Dictionary<(int,int),Vector3>();var directions=new Dictionary<(int,int),(Vector3 value,int format)>();var layouts=target.Blobs.OfType<VertexLayoutBlob>().ToDictionary(Id);
        foreach(var mesh in meshes){
            int bone=mesh.RigidBoneIndex;var transform=Matrix4x4.Identity;var seen=new HashSet<int>();
            while(bone>=0){if(bone>=skeleton.Bones.Count||!seen.Add(bone))throw new InvalidDataException("Invalid source skeleton");transform*=skeleton.Bones[bone].Matrix;bone=skeleton.Bones[bone].ParentId;}
            if(!Matrix4x4.Invert(transform,out var inverse))throw new InvalidDataException("Singular rigid bone");var normalMatrix=Matrix4x4.Transpose(inverse);
            var usage=mesh.VertexBuffers.Single(v=>v.InputSlot==0);if(usage.Stride!=12)throw new InvalidDataException("Float3 required");var data=vb[usage.Index].Header.GetRawData();var indices=ib[mesh.IndexBufferIndex].Header.GetRawData();int size=mesh.Is32BitIndices?4:2;
            for(int j=0;j<mesh.IndexCount;j++){int at=checked(mesh.IndexBufferOffset+(mesh.IndexBufferDrawOffset+j)*size);int index=checked((size==4?(int)BitConverter.ToUInt32(indices,at):BitConverter.ToUInt16(indices,at))+mesh.IndexedVertexOffset);int offset=checked((int)usage.Offset+index*12);var p=Vector3.Transform(new Vector3(BitConverter.ToSingle(data,offset),BitConverter.ToSingle(data,offset+4),BitConverter.ToSingle(data,offset+8)),transform);var key=(usage.Index,offset);if(changes.TryGetValue(key,out var old)&&Vector3.Distance(old,p)>0.00001f)throw new InvalidDataException("Shared vertex bone conflict");changes[key]=p;
                if(mesh.IsShadow&&!mesh.IsNotShadow)continue;var layout=layouts[mesh.VertexLayoutIndex];foreach(var element in layout.Elements){var semantic=layout.SemanticNames[element.SemanticNameIndex];if(semantic!="NORMAL"&&semantic!="TANGENT")continue;var u=mesh.VertexBuffers.Single(v=>v.InputSlot==element.InputSlot);int no=checked((int)u.Offset+index*(int)u.Stride+Offset(layout,element));int fmt=(int)element.Format;if(fmt!=10&&fmt!=6&&fmt!=2)throw new InvalidDataException("Unsupported normal/tangent format "+fmt);var bytes=vb[u.Index].Header.GetRawData();float Read(int k)=>fmt==10?(float)BitConverter.UInt16BitsToHalf(BitConverter.ToUInt16(bytes,no+k*2)):BitConverter.ToSingle(bytes,no+k*4);var direction=new Vector3(Read(0),Read(1),Read(2));direction=Vector3.TransformNormal(direction,semantic=="NORMAL"?normalMatrix:transform);if(direction.LengthSquared()>0.000001f)direction=Vector3.Normalize(direction);var nk=(u.Index,no);if(directions.TryGetValue(nk,out var previous)&&Vector3.Distance(previous.value,direction)>0.002f)throw new InvalidDataException("Shared normal transform conflict");directions[nk]=(direction,fmt);}
            }
            mesh.RigidBoneIndex=checked((short)native.Bones.FindIndex(b=>b.Name=="root"));if(mesh.RigidBoneIndex<0)throw new InvalidDataException("Native root missing");
        }
        foreach(var group in changes.GroupBy(c=>c.Key.Item1)){var buffer=vb[group.Key];var data=buffer.Header.GetRawData();foreach(var change in group){int o=change.Key.Item2;BitConverter.TryWriteBytes(data.AsSpan(o,4),change.Value.X);BitConverter.TryWriteBytes(data.AsSpan(o+4,4),change.Value.Y);BitConverter.TryWriteBytes(data.AsSpan(o+8,4),change.Value.Z);}buffer.Header.SetRawData(data,buffer.Header.Length,12);}
        foreach(var group in directions.GroupBy(c=>c.Key.Item1)){var buffer=vb[group.Key];var data=buffer.Header.GetRawData();foreach(var change in group){int o=change.Key.Item2;var v=change.Value.value;var values=new[]{v.X,v.Y,v.Z};for(int k=0;k<3;k++){if(change.Value.format==10)BitConverter.TryWriteBytes(data.AsSpan(o+k*2,2),BitConverter.HalfToUInt16Bits((Half)values[k]));else BitConverter.TryWriteBytes(data.AsSpan(o+k*4,4),values[k]);}}buffer.Header.SetRawData(data,buffer.Header.Length,buffer.Header.Stride);}
        for(int i=0;i<target.Blobs.Count;i++)if(target.Blobs[i] is SkeletonBlob)target.Blobs[i]=native;
    }
}
