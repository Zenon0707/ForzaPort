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
    // FH5 position-only shadow layouts use the ordinal mesh index with an unsigned -1 ID.
    // Translate only this observed case; do not guess when a named layout has another ID.
    public static int NormalizeFh5LayoutIds(Bundle b)
    {
        var layouts=b.Blobs.OfType<VertexLayoutBlob>().ToArray();var changes=new List<(IdentifierMetadata,uint)>();
        for(int i=0;i<layouts.Length;i++){
            var layout=layouts[i];var id=layout.Metadatas.OfType<IdentifierMetadata>().Single();
            if(id.Id==(uint)i)continue;
            if(id.Id!=uint.MaxValue||layout.Elements.Count!=1||layout.Elements[0].SemanticNameIndex<0||layout.Elements[0].SemanticNameIndex>=layout.SemanticNames.Count||layout.SemanticNames[layout.Elements[0].SemanticNameIndex]!="POSITION"||layout.Elements[0].SemanticIndex!=0||layout.Elements[0].InputSlot!=0)throw new InvalidDataException("Unverified FH5 layout-ID mapping");
            changes.Add((id,(uint)i));
        }
        if(b.Blobs.OfType<MeshBlob>().Any(m=>m.VertexLayoutIndex<0||m.VertexLayoutIndex>=layouts.Length))throw new InvalidDataException("FH5 mesh layout ordinal outside inventory");
        foreach(var change in changes)change.Item1.Id=change.Item2;return changes.Count;
    }
    public static void TestFh5LayoutIds(){
        Bundle Make(string semantic,uint id){var b=new Bundle();var v=new VertexLayoutBlob();v.SemanticNames.Add(semantic);v.Elements.Add(new D3D12_INPUT_LAYOUT_DESC{SemanticNameIndex=0,SemanticIndex=0,InputSlot=0});v.Metadatas.Add(new IdentifierMetadata{Id=id});b.Blobs.Add(v);b.Blobs.Add(new MeshBlob{VertexLayoutIndex=0});return b;}
        var good=Make("POSITION",uint.MaxValue);if(NormalizeFh5LayoutIds(good)!=1||NormalizeFh5LayoutIds(good)!=0)throw new Exception("FH5 shadow layout normalization/idempotence");
        foreach(var bad in new[]{Make("NORMAL",uint.MaxValue),Make("POSITION",7)}){bool rejected=false;try{NormalizeFh5LayoutIds(bad);}catch(InvalidDataException){rejected=true;}if(!rejected)throw new Exception("Unverified FH5 layout accepted");}
        Console.WriteLine("PASS: FH5 position-only sentinel layouts, idempotence and ambiguous-ID rejection");
    }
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
