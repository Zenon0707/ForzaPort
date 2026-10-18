using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;

// Source-aware repair: FH6 SNORM Y/Z plus POSITION.W -> FH2 half XYZ.
// Uses indexed vertices actually referenced by each mesh; unsupported layouts fail.
public static class NormalRepair
{
    public record Sample(int BufferId, int Vertex, float X, float Y, float Z);
    public record OffsetState(MeshBlob.VertexBufferUsage Usage, uint Offset, uint Stride);
    public record Snapshot(List<Sample> Samples, List<OffsetState> Offsets);
    static int Id(BundleBlob b) => (int)(b.Metadatas.OfType<IdentifierMetadata>().FirstOrDefault()?.Id ?? throw new InvalidDataException("Missing blob ID"));
    public static Snapshot Capture(Bundle b)
    {
        var layouts = b.Blobs.OfType<VertexLayoutBlob>().ToDictionary(x => Id(x));
        var vertices = b.Blobs.OfType<VertexBufferBlob>().ToDictionary(x => Id(x));
        var indices = b.Blobs.OfType<IndexBufferBlob>().ToDictionary(x => Id(x));
        var samples = new Dictionary<(int,int),Sample>();
        var offsets = new List<OffsetState>();
        foreach (var mesh in b.Blobs.OfType<MeshBlob>())
        {
            var layout = layouts[mesh.VertexLayoutIndex];
            var normal = layout.Elements.FirstOrDefault(e => layout.SemanticNames[e.SemanticNameIndex] == "NORMAL" && e.SemanticIndex == 0);
            if (normal == null) continue;
            if ((int)normal.Format != 37 || normal.InputSlot != 1 || normal != layout.Elements.First(e => e.InputSlot == 1))
                throw new InvalidDataException("Normal repair requires leading slot-1 R16G16_SNORM");
            var position = layout.Elements.First(e => layout.SemanticNames[e.SemanticNameIndex] == "POSITION");
            if ((int)position.Format != 13 || position.InputSlot != 0)
                throw new InvalidDataException("Normal repair requires slot-0 SNORM16x4 POSITION");
            var pu = mesh.VertexBuffers.Single(e => e.InputSlot == 0);
            var nu = mesh.VertexBuffers.Single(e => e.InputSlot == 1);
            var pb = vertices[pu.Index].Header;
            var nb = vertices[nu.Index].Header;
            if (pb.Stride != pu.Stride || nb.Stride != nu.Stride || pb.Stride != 8 || nu.Offset % nb.Stride != 0)
                throw new InvalidDataException("Unresolved normal/position buffer stride or offset");
            offsets.Add(new(nu,nu.Offset,nu.Stride));
            var ib = indices[mesh.IndexBufferIndex].Header.GetRawData();
            int stride = mesh.Is32BitIndices ? 4 : 2;
            for (int j=0;j<mesh.IndexCount;j++)
            {
                int ia = checked(mesh.IndexBufferOffset + (mesh.IndexBufferDrawOffset+j)*stride);
                int v = checked((stride==4 ? (int)BitConverter.ToUInt32(ib,ia) : BitConverter.ToUInt16(ib,ia)) + mesh.IndexedVertexOffset);
                int pa = checked((int)pu.Offset + v*pb.Stride);
                int na = checked((int)nu.Offset + v*nb.Stride);
                float x = Math.Max(-1f,BitConverter.ToInt16(pb.GetRawData(),pa+6)/32767f);
                float y = Math.Max(-1f,BitConverter.ToInt16(nb.GetRawData(),na)/32767f);
                float z = Math.Max(-1f,BitConverter.ToInt16(nb.GetRawData(),na+2)/32767f);
                var s = new Sample(nu.Index,na/nb.Stride,x,y,z);
                var key = (s.BufferId,s.Vertex);
                if (samples.TryGetValue(key,out var previous) && previous != s)
                    throw new InvalidDataException("Conflicting position streams for a shared normal vertex");
                samples[key]=s;
            }
        }
        return new(samples.Values.ToList(),offsets);
    }
    public static void Apply(Bundle b, Snapshot source)
    {
        var vertices = b.Blobs.OfType<VertexBufferBlob>().ToDictionary(x => Id(x));
        foreach (var mesh in b.Blobs.OfType<MeshBlob>())
        {
            var layout = b.Blobs.OfType<VertexLayoutBlob>().Single(x=>Id(x)==mesh.VertexLayoutIndex);
            if (layout.Elements.Any(e=>layout.SemanticNames[e.SemanticNameIndex]=="NORMAL" && (int)e.Format!=10))
                throw new InvalidDataException("Non-main normal layout was not converted to FH2; refusing partial model");
        }
        foreach (var o in source.Offsets)
        {
            var stride = vertices[o.Usage.Index].Header.Stride;
            o.Usage.Offset=checked(o.Offset/o.Stride*stride);
        }
        foreach(var s in source.Samples)
        {
            var h=vertices[s.BufferId].Header;
            var data=h.GetRawData();
            int offset=checked(s.Vertex*h.Stride);
            foreach(var (value,index) in new[]{(s.X,0),(s.Y,1),(s.Z,2),(0f,3)})
                BitConverter.TryWriteBytes(data.AsSpan(offset+index*2,2),BitConverter.HalfToUInt16Bits((Half)value));
        }
    }
    public static void Verify(Bundle b, Snapshot source)
    {
        var vertices=b.Blobs.OfType<VertexBufferBlob>().ToDictionary(x=>Id(x));
        foreach(var s in source.Samples)
        {
            var h=vertices[s.BufferId].Header;
            int offset=checked(s.Vertex*h.Stride);
            foreach(var (value,index) in new[]{(s.X,0),(s.Y,1),(s.Z,2),(0f,3)})
                if(BitConverter.ToUInt16(h.GetRawData(),offset+index*2)!=BitConverter.HalfToUInt16Bits((Half)value))
                    throw new InvalidDataException("Serialized normal component does not match reconstructed source");
        }
    }
}
