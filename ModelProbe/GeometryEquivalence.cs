using System.IO.Compression;
using System.Numerics;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;

public static class GeometryEquivalence
{
    static int Id(BundleBlob b)=>(int)b.Metadatas.OfType<IdentifierMetadata>().Single().Id;
    static Bundle Read(Stream s){var b=new Bundle();b.Load(s);if(b.Blobs.Any(x=>x.Tag==0xBAD00000))throw new InvalidDataException("Unparsed bundle");return b;}
    static Matrix4x4 Placement(SkeletonBlob s,int id){var m=Matrix4x4.Identity;var seen=new HashSet<int>();while(id>=0){if(id>=s.Bones.Count||!seen.Add(id))throw new InvalidDataException("Invalid bone hierarchy");m*=s.Bones[id].Matrix;id=s.Bones[id].ParentId;}return m;}
    public static void Run(string zip,string entry,string converted,string report,bool flipSourceX=false)
    {
        if(File.Exists(report))throw new IOException("Report exists");
        using var z=ZipFile.OpenRead(zip);var e=z.Entries.Single(x=>x.FullName.Replace('\\','/').Equals(entry.Replace('\\','/'),StringComparison.OrdinalIgnoreCase));
        using var f=e.Open();using var stream=new MemoryStream();f.CopyTo(stream);stream.Position=0;var source=Read(stream);
        using var t=File.OpenRead(converted);var target=Read(t);
        var sm=source.Blobs.OfType<MeshBlob>().ToArray();var tm=target.Blobs.OfType<MeshBlob>().ToArray();if(sm.Length!=tm.Length)throw new InvalidDataException("Mesh count changed");
        var sv=source.Blobs.OfType<VertexBufferBlob>().ToDictionary(Id);var tv=target.Blobs.OfType<VertexBufferBlob>().ToDictionary(Id);
        var si=source.Blobs.OfType<IndexBufferBlob>().ToDictionary(Id);var ti=target.Blobs.OfType<IndexBufferBlob>().ToDictionary(Id);
        var ss=source.Blobs.OfType<SkeletonBlob>().Single();var ts=target.Blobs.OfType<SkeletonBlob>().Single();
        var rows=new List<object>();float maximum=0;long checkedCorners=0;
        for(int i=0;i<sm.Length;i++){
            var a=sm[i];var b=tm[i];if(a.IndexCount!=b.IndexCount||a.Topology!=b.Topology)throw new InvalidDataException("Topology/count changed");
            var au=a.VertexBuffers.Single(x=>x.InputSlot==0);var bu=b.VertexBuffers.Single(x=>x.InputSlot==0);
            if(au.Stride!=8||bu.Stride!=12)throw new InvalidDataException("Unsupported position layout");
            var av=sv[au.Index].Header.GetRawData();var bv=tv[bu.Index].Header.GetRawData();var ai=si[a.IndexBufferIndex].Header.GetRawData();var bi=ti[b.IndexBufferIndex].Header.GetRawData();
            var am=Placement(ss,a.RigidBoneIndex);var bm=Placement(ts,b.RigidBoneIndex);float error=0;int mismatch=0;
            int Index(MeshBlob mesh,byte[] bytes,int corner){int size=mesh.Is32BitIndices?4:2;int off=checked(mesh.IndexBufferOffset+(mesh.IndexBufferDrawOffset+corner)*size);return checked((size==4?(int)BitConverter.ToUInt32(bytes,off):BitConverter.ToUInt16(bytes,off))+mesh.IndexedVertexOffset);}
            for(int j=0;j<a.IndexCount;j++){
                int ia=Index(a,ai,j),ib=Index(b,bi,j);if(ia!=ib)mismatch++;
                int ao=checked((int)au.Offset+ia*8),bo=checked((int)bu.Offset+ib*12);
                float D(int k)=>Math.Max(-1f,BitConverter.ToInt16(av,ao+k*2)/32767f);
                if(flipSourceX&&j==0)am=Matrix4x4.CreateRotationX(MathF.PI)*am;var expected=Vector3.Transform(new Vector3(D(0)*a.PositionScale.X+a.PositionTranslate.X,D(1)*a.PositionScale.Y+a.PositionTranslate.Y,D(2)*a.PositionScale.Z+a.PositionTranslate.Z),am);
                var actual=Vector3.Transform(new Vector3(BitConverter.ToSingle(bv,bo),BitConverter.ToSingle(bv,bo+4),BitConverter.ToSingle(bv,bo+8)),bm);
                float distance=Vector3.Distance(expected,actual);if(!float.IsFinite(distance))throw new InvalidDataException("Nonfinite vertex");error=Math.Max(error,distance);checkedCorners++;
            }
            if(mismatch!=0||error>0.00001f)throw new InvalidDataException($"Mesh {i} differs: {mismatch} indices, {error} metres");
            maximum=Math.Max(maximum,error);rows.Add(new{mesh=i,name=a.Metadatas.OfType<NameMetadata>().FirstOrDefault()?.Name,corners=a.IndexCount,maximumPositionErrorMetres=error,indexMismatches=mismatch});
        }
        File.WriteAllText(report,JsonSerializer.Serialize(new{status="pass",scope="every indexed triangle corner and rigid-bone world position; excludes runtime morphing, normals and material fidelity",checkedCorners,maximumPositionErrorMetres=maximum,meshes=rows},new JsonSerializerOptions{WriteIndented=true}));
        Console.WriteLine($"PASS: {checkedCorners} indexed corners; maximum position error {maximum} m");
    }
}

