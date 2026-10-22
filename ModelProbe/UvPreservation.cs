using System.Numerics;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;
using ForzaTools.Shared;

// Preserve actual source channels; never synthesize a UV set from a different one.
public static class UvPreservation {
    public static void Survey(string zip,string output){
        using var z=System.IO.Compression.ZipFile.OpenRead(zip);var rows=new List<object>();var bad=new List<object>();
        foreach(var e in z.Entries.Where(e=>e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase))){
            var b=VisualRefinement.Entry(z,e.FullName);
            foreach(var l in b.Blobs.OfType<VertexLayoutBlob>()){
                try{var attrs=Attributes(l);rows.Add(new{model=e.FullName,layout=Id(l),uvs=attrs.Select(a=>new{a.Channel,a.Format,a.Slot})});}
                catch(InvalidDataException error){bad.Add(new{model=e.FullName,layout=Id(l),reason=error.Message});}
            }
        }
        File.WriteAllText(output,System.Text.Json.JsonSerializer.Serialize(new{status="READ_ONLY_UV_LAYOUT_SURVEY",layouts=rows,unsupported=bad}));
    }
    public static void Flags(string zip,string output){
        using var z=System.IO.Compression.ZipFile.OpenRead(zip);var scene=new ForzaTools.CarScene.CarbinFile();using var ms=new MemoryStream();using(var s=z.Entries.Single(e=>e.FullName.EndsWith(".carbin",StringComparison.OrdinalIgnoreCase)).Open())s.CopyTo(ms);ms.Position=0;scene.Load(ms);
        var models=scene.Scene.NonUpgradableParts.SelectMany(p=>p.Part.Models).Concat(scene.Scene.UpgradableParts.SelectMany(p=>p.Upgrades.SelectMany(u=>u.Models).Concat(p.SharedModels.Select(s=>s.Model))));
        File.WriteAllText(output,System.Text.Json.JsonSerializer.Serialize(models.GroupBy(m=>(m.ReceivesDirt,m.ReceivesSplatter)).Select(g=>new{dirt=g.Key.ReceivesDirt,splatter=g.Key.ReceivesSplatter,count=g.Count(),examples=g.Take(2).Select(m=>m.Path)})));
    }
    const float Tolerance=1.1f/65535f;
    static int Id(BundleBlob b)=>(int)b.Metadatas.OfType<IdentifierMetadata>().Single().Id;
    record Attribute(short Channel,short Slot,int Offset,int Format);

    static int Size(int f)=>f switch {2=>16,6=>12,10 or 13 or 16=>8,24 or 28 or 34 or 35 or 37=>4,_=>throw new InvalidDataException("Unsupported UV stream format: "+f)};
    static List<Attribute> Attributes(VertexLayoutBlob layout){
        var cursor=new Dictionary<short,int>();var result=new List<Attribute>();
        foreach(var e in layout.Elements){
            int offset=e.AlignedByteOffset<0?cursor.GetValueOrDefault(e.InputSlot):e.AlignedByteOffset;
            cursor[e.InputSlot]=checked(offset+Size((int)e.Format));
            if(layout.SemanticNames[e.SemanticNameIndex]=="TEXCOORD")result.Add(new(e.SemanticIndex,e.InputSlot,offset,(int)e.Format));
        }
        if(result.Any(a=>a.Channel<0||a.Channel>4)||result.Select(a=>a.Channel).Distinct().Count()!=result.Count)throw new InvalidDataException("Unsupported/duplicate UV channel");
        return result;
    }
    static int Index(MeshBlob m,byte[] data,int corner){
        int size=m.Is32BitIndices?4:2,at=checked(m.IndexBufferOffset+(m.IndexBufferDrawOffset+corner)*size);
        if(at<0||at>data.Length-size)throw new InvalidDataException("UV index bounds");
        return checked((size==4?(int)BitConverter.ToUInt32(data,at):BitConverter.ToUInt16(data,at))+m.IndexedVertexOffset);
    }
    static Vector2 Read(MeshBlob mesh,Attribute a,int index,Dictionary<int,VertexBufferBlob> buffers){
        var u=mesh.VertexBuffers.Single(x=>x.InputSlot==a.Slot);var data=buffers[u.Index].Header.GetRawData();
        int at=checked((int)u.Offset+index*(int)u.Stride+a.Offset);
        if(at<0||at>data.Length-Size(a.Format))throw new InvalidDataException("UV vertex bounds");
        float Value(int k)=>a.Format switch {
            35=>BitConverter.ToUInt16(data,at+2*k)/65535f,
            13 or 37=>Math.Max(-1f,BitConverter.ToInt16(data,at+2*k)/32767f),
            34 or 10=>(float)BitConverter.UInt16BitsToHalf(BitConverter.ToUInt16(data,at+2*k)),
            16 or 2 or 6=>BitConverter.ToSingle(data,at+4*k),
            _=>throw new InvalidDataException("Unsupported source UV encoding: "+a.Format)};
        var v=new Vector2(Value(0),Value(1));
        if(!float.IsFinite(v.X)||!float.IsFinite(v.Y))throw new InvalidDataException("Nonfinite UV");
        return v;
    }
    static T Clone<T>(T blob) where T:BundleBlob {
        var b=new Bundle{VersionMajor=1};b.Blobs.Add(blob);using var ms=new MemoryStream();b.SerializeConverted(ms);ms.Position=0;
        var copy=new Bundle();copy.Load(ms);return copy.Blobs.OfType<T>().Single();
    }
    static int FreshBuffer(Bundle b)=>b.Blobs.Where(x=>x is VertexBufferBlob||x is IndexBufferBlob||x is SkinBufferBlob||x is MorphBufferBlob).Select(Id).DefaultIfEmpty(-1).Max()+1;

    public static void Test(){
        Bundle Make(bool fourth){
            var b=new Bundle{VersionMajor=1};
            var layout=new VertexLayoutBlob{Tag=Bundle.TAG_BLOB_VertexLayout,VersionMajor=1,VersionMinor=1};layout.Metadatas.Add(new IdentifierMetadata{Tag=BundleMetadata.TAG_METADATA_Identifier,Id=0});layout.SemanticNames.Add("NORMAL");layout.SemanticNames.Add("TEXCOORD");layout.Elements.Add(new D3D12_INPUT_LAYOUT_DESC{SemanticNameIndex=0,SemanticIndex=0,InputSlot=1,Format=(DXGI_FORMAT)10,AlignedByteOffset=0});layout.PackedFormats.Add((DXGI_FORMAT)9);
            foreach(short channel in fourth?new short[]{0,4}:new short[]{0}){layout.Elements.Add(new D3D12_INPUT_LAYOUT_DESC{SemanticNameIndex=1,SemanticIndex=channel,InputSlot=1,Format=(DXGI_FORMAT)35,AlignedByteOffset=channel==0?8:12});layout.PackedFormats.Add((DXGI_FORMAT)46);layout.Flags|=1u<<channel;}
            int stride=fourth?16:12;var data=new byte[3*stride];for(int i=0;i<3;i++){for(int k=0;k<8;k++)data[i*stride+k]=(byte)(k+31);BitConverter.TryWriteBytes(data.AsSpan(i*stride+8,2),(ushort)(i*10000));BitConverter.TryWriteBytes(data.AsSpan(i*stride+10,2),(ushort)32768);if(fourth){BitConverter.TryWriteBytes(data.AsSpan(i*stride+12,2),(ushort)(20000+i*5000));BitConverter.TryWriteBytes(data.AsSpan(i*stride+14,2),(ushort)50000);}}
            var vb=new VertexBufferBlob{Tag=Bundle.TAG_BLOB_VertexBuffer,VersionMajor=1};vb.Metadatas.Add(new IdentifierMetadata{Tag=BundleMetadata.TAG_METADATA_Identifier,Id=0});vb.Header.SetRawData(data,3,(ushort)stride);
            var ib=new IndexBufferBlob{Tag=Bundle.TAG_BLOB_IndexBuffer,VersionMajor=1};ib.Metadatas.Add(new IdentifierMetadata{Tag=BundleMetadata.TAG_METADATA_Identifier,Id=1});ib.Header.SetRawData(new byte[]{0,0,0,0,1,0,0,0,2,0,0,0},3,4);
            var mesh=new MeshBlob{Tag=Bundle.TAG_BLOB_Mesh,VersionMajor=1,VersionMinor=7,IndexBufferIndex=1,IndexCount=3,VertexLayoutIndex=0,Is32BitIndices=true,IsNotShadow=true,TexCoordTransforms=Enumerable.Repeat(new Vector4(0,1,0,1),5).ToArray()};mesh.TexCoordTransforms[4]=new Vector4(.2f,.6f,.1f,.8f);mesh.VertexBuffers.Add(new MeshBlob.VertexBufferUsage{Index=0,InputSlot=1,Stride=(uint)stride});
            var pos=new VertexBufferBlob{Tag=Bundle.TAG_BLOB_VertexBuffer,VersionMajor=1};pos.Metadatas.Add(new IdentifierMetadata{Tag=BundleMetadata.TAG_METADATA_Identifier,Id=2});pos.Header.SetRawData(Enumerable.Range(0,36).Select(i=>(byte)i).ToArray(),3,12);mesh.VertexBuffers.Add(new MeshBlob.VertexBufferUsage{Index=2,InputSlot=0,Stride=12});b.Blobs.AddRange(new BundleBlob[]{layout,vb,ib,pos,mesh});return b;
        }
        var source=Make(true);var target=Make(false);var indices=target.Blobs.OfType<IndexBufferBlob>().Single().Header.GetRawData().ToArray();Apply(source,target);Validate(source,target);
        if(!Enumerable.Range(0,36).Select(i=>(byte)i).SequenceEqual(target.Blobs.OfType<VertexBufferBlob>().Single(v=>Id(v)==2).Header.GetRawData())||!indices.SequenceEqual(target.Blobs.OfType<IndexBufferBlob>().Single().Header.GetRawData())||Attributes(target.Blobs.OfType<VertexLayoutBlob>().Last()).Count!=2)throw new Exception("UV restoration damaged indices or lost channel4");
        using(var ms=new MemoryStream()){target.SerializeConverted(ms);ms.Position=0;var saved=new Bundle();saved.Load(ms);Validate(source,saved);}
        int stableBuffers=target.Blobs.OfType<VertexBufferBlob>().Count();Apply(source,target);if(target.Blobs.OfType<VertexBufferBlob>().Count()!=stableBuffers)throw new Exception("UV pass not idempotent");var mesh=target.Blobs.OfType<MeshBlob>().Single();var buffer=target.Blobs.OfType<VertexBufferBlob>().Single(v=>Id(v)==mesh.VertexBuffers.Single(u=>u.InputSlot==1).Index);var bytes=buffer.Header.GetRawData();for(int k=0;k<8;k++)if(bytes[k]!=(byte)(k+31))throw new Exception("Normal bytes changed by UV repair");bytes[12]^=128;buffer.Header.SetRawData(bytes,3,buffer.Header.Stride);bool refused=false;try{Validate(source,target);}catch(InvalidDataException){refused=true;}if(!refused)throw new Exception("UV corruption accepted");
        var offset=Make(true);var offsetBuffer=offset.Blobs.OfType<VertexBufferBlob>().Single(v=>Id(v)==0);var packed=offsetBuffer.Header.GetRawData();offsetBuffer.Header.SetRawData(new byte[16].Concat(packed).ToArray(),4,16);offset.Blobs.OfType<MeshBlob>().Single().VertexBuffers.Single(u=>u.InputSlot==1).Offset=16;Apply(offset,Make(false));
        var compact=Make(true);var compactLayout=compact.Blobs.OfType<VertexLayoutBlob>().Single();compactLayout.Elements[0].Format=(DXGI_FORMAT)37;foreach(var e in compactLayout.Elements)e.AlignedByteOffset=-1;
        var compactBuffer=compact.Blobs.OfType<VertexBufferBlob>().Single(v=>Id(v)==0);var full=compactBuffer.Header.GetRawData();var packedUvs=new byte[36];for(int i=0;i<3;i++){Array.Copy(full,i*16,packedUvs,i*12,4);Array.Copy(full,i*16+8,packedUvs,i*12+4,8);}compactBuffer.Header.SetRawData(packedUvs,3,12);compact.Blobs.OfType<MeshBlob>().Single().VertexBuffers.Single(u=>u.InputSlot==1).Stride=12;Apply(compact,Make(false));
        var half=Make(false);half.Blobs.OfType<VertexLayoutBlob>().Single().Elements[1].Format=(DXGI_FORMAT)34;var halfBuffer=half.Blobs.OfType<VertexBufferBlob>().Single(v=>Id(v)==0);var halfData=halfBuffer.Header.GetRawData();for(int i=0;i<3;i++){BitConverter.TryWriteBytes(halfData.AsSpan(i*12+8,2),BitConverter.HalfToUInt16Bits((Half).25f));BitConverter.TryWriteBytes(halfData.AsSpan(i*12+10,2),BitConverter.HalfToUInt16Bits((Half).75f));}halfBuffer.Header.SetRawData(halfData,3,12);Apply(half,Make(false));
        var transforms=Make(true);transforms.Blobs.OfType<MeshBlob>().Single().TexCoordTransforms[0]=Vector4.Zero;var matching=Make(true);Apply(transforms,matching);if(matching.Blobs.OfType<MeshBlob>().Single().TexCoordTransforms[0]!=Vector4.Zero)throw new Exception("Zero UV transform not preserved");
        Console.WriteLine("PASS: source UV4 restored, UV0/transforms and index bytes preserved, serialization parity, UV corruption rejected");
    }

    public static object Apply(Bundle source,Bundle target){
        var sm=source.Blobs.OfType<MeshBlob>().ToArray();var tm=target.Blobs.OfType<MeshBlob>().ToArray();
        if(sm.Length!=tm.Length)throw new InvalidDataException("UV draw correspondence");
        var sl=source.Blobs.OfType<VertexLayoutBlob>().ToDictionary(Id);var tl=target.Blobs.OfType<VertexLayoutBlob>().ToDictionary(Id);
        var sv=source.Blobs.OfType<VertexBufferBlob>().ToDictionary(Id);var tv=target.Blobs.OfType<VertexBufferBlob>().ToDictionary(Id);
        var si=source.Blobs.OfType<IndexBufferBlob>().ToDictionary(Id);var ti=target.Blobs.OfType<IndexBufferBlob>().ToDictionary(Id);
        int restored=0;long samples=0;var rows=new List<object>();
        for(int draw=0;draw<sm.Length;draw++){
            var a=sm[draw];var b=tm[draw];var src=Attributes(sl[a.VertexLayoutIndex]);if(src.Count==0)continue;
            var layout=tl[b.VertexLayoutIndex];var dst=Attributes(layout);
            if(a.IndexCount!=b.IndexCount)throw new InvalidDataException("UV topology changed");
            var ai=si[a.IndexBufferIndex].Header.GetRawData();var bi=ti[b.IndexBufferIndex].Header.GetRawData();
            var values=new Dictionary<(int vertex,short channel),Vector2>();bool changed=src.Any(x=>!dst.Any(y=>y.Channel==x.Channel));
            var usage=b.VertexBuffers.Single(x=>x.InputSlot==1);
            if(usage.Stride==0||usage.Offset%usage.Stride!=0||dst.Any(x=>x.Slot!=1))throw new InvalidDataException("Unsupported target UV stream placement");
            foreach(var attr in src)for(int j=0;j<a.IndexCount;j++){
                int ia=Index(a,ai,j),ib=Index(b,bi,j);var v=Read(a,attr,ia,sv);
                if(v.X<0||v.X>1||v.Y<0||v.Y>1)throw new InvalidDataException("Source UV outside native UNORM range; explicit transform adapter required");
                int physical=checked((int)(usage.Offset/usage.Stride)+ib);var key=(physical,attr.Channel);
                if(values.TryGetValue(key,out var old)&&Vector2.Distance(old,v)>Tolerance)throw new InvalidDataException("Conflicting shared UV vertices");values[key]=v;
                var existing=dst.SingleOrDefault(x=>x.Channel==attr.Channel);
                if(existing!=null&&Vector2.Distance(Read(b,existing,ib,tv),v)>Tolerance)changed=true;samples++;
            }
            if(a.TexCoordTransforms==null||a.TexCoordTransforms.Length!=5||a.TexCoordTransforms.Any(v=>!float.IsFinite(v.X+v.Y+v.Z+v.W)))throw new InvalidDataException("Source UV transforms missing/nonfinite");
            b.TexCoordTransforms=a.TexCoordTransforms.ToArray();
            if(changed){
                var next=Clone(layout);int stride=checked((int)usage.Stride);
                foreach(var attr in src.Where(x=>!dst.Any(y=>y.Channel==x.Channel)).OrderBy(x=>x.Channel)){
                    int name=next.SemanticNames.IndexOf("TEXCOORD");if(name<0){name=next.SemanticNames.Count;next.SemanticNames.Add("TEXCOORD");}
                    next.Elements.Add(new D3D12_INPUT_LAYOUT_DESC{SemanticNameIndex=(short)name,SemanticIndex=attr.Channel,InputSlot=1,AlignedByteOffset=stride,Format=(DXGI_FORMAT)35});next.PackedFormats.Add((DXGI_FORMAT)46);next.Flags|=1u<<attr.Channel;stride+=4;restored++;
                }
                int layoutId=tl.Keys.Max()+1;next.Metadatas.OfType<IdentifierMetadata>().Single().Id=(uint)layoutId;target.Blobs.Add(next);tl[layoutId]=next;b.VertexLayoutIndex=layoutId;
                var buffer=Clone(tv[usage.Index]);var old=buffer.Header.GetRawData();if(old.Length%usage.Stride!=0)throw new InvalidDataException("Target UV buffer stride bounds");int count=old.Length/checked((int)usage.Stride);var data=new byte[checked(count*stride)];
                for(int v=0;v<count;v++)Array.Copy(old,v*(int)usage.Stride,data,v*stride,(int)usage.Stride);
                var outputAttrs=Attributes(next);
                foreach(var sample in values){var attr=outputAttrs.Single(x=>x.Channel==sample.Key.channel);if(attr.Format!=35)throw new InvalidDataException("Target UV must use native UNORM16");int at=checked(sample.Key.vertex*stride+attr.Offset);if(at<0||at>data.Length-4)throw new InvalidDataException("UV output bounds");BitConverter.TryWriteBytes(data.AsSpan(at,2),(ushort)MathF.Round(sample.Value.X*65535));BitConverter.TryWriteBytes(data.AsSpan(at+2,2),(ushort)MathF.Round(sample.Value.Y*65535));}
                int id=FreshBuffer(target);buffer.Metadatas.OfType<IdentifierMetadata>().Single().Id=(uint)id;buffer.Header.SetRawData(data,count,checked((ushort)stride));buffer.Header.SubElementCount=checked((byte)next.Elements.Count(e=>e.InputSlot==1));target.Blobs.Add(buffer);tv[id]=buffer;usage.Index=id;usage.Offset=usage.Offset/usage.Stride*(uint)stride;usage.Stride=(uint)stride;
            }
            rows.Add(new{mesh=draw,sourceChannels=src.Select(x=>x.Channel).ToArray(),restoredBuffer=changed});
        }
        foreach(var h in target.Blobs.OfType<ModelBlob>()){h.BuffersCount=checked((ushort)target.Blobs.Count(x=>x is VertexBufferBlob||x is IndexBufferBlob||x is SkinBufferBlob||x is MorphBufferBlob));h.VertexLayoutCount=checked((ushort)target.Blobs.OfType<VertexLayoutBlob>().Count());}
        Validate(source,target);
        return new{status="SOURCE_UV_CHANNELS_PRESERVED_RUNTIME_UNPROVEN",samples,restoredChannels=restored,meshes=rows,limits="Source UV0-4 and transforms verified; shader dirt appearance, paint projection and glass vinyl require gameplay acceptance"};
    }
    public static void Validate(Bundle source,Bundle target){
        var sm=source.Blobs.OfType<MeshBlob>().ToArray();var tm=target.Blobs.OfType<MeshBlob>().ToArray();if(sm.Length!=tm.Length)throw new InvalidDataException("UV mesh inventory");
        var sl=source.Blobs.OfType<VertexLayoutBlob>().ToDictionary(Id);var tl=target.Blobs.OfType<VertexLayoutBlob>().ToDictionary(Id);
        var sv=source.Blobs.OfType<VertexBufferBlob>().ToDictionary(Id);var tv=target.Blobs.OfType<VertexBufferBlob>().ToDictionary(Id);var si=source.Blobs.OfType<IndexBufferBlob>().ToDictionary(Id);var ti=target.Blobs.OfType<IndexBufferBlob>().ToDictionary(Id);
        for(int i=0;i<sm.Length;i++){
            var a=sm[i];var b=tm[i];var attrs=Attributes(sl[a.VertexLayoutIndex]);if(attrs.Count==0)continue;var dst=Attributes(tl[b.VertexLayoutIndex]);
            if(a.IndexCount!=b.IndexCount||a.TexCoordTransforms==null||b.TexCoordTransforms==null||!a.TexCoordTransforms.SequenceEqual(b.TexCoordTransforms))throw new InvalidDataException("UV transforms/topology differ");
            foreach(var uv in attrs){var mapped=dst.SingleOrDefault(x=>x.Channel==uv.Channel)??throw new InvalidDataException("Source UV channel lost: "+uv.Channel);for(int j=0;j<a.IndexCount;j++)if(Vector2.Distance(Read(a,uv,Index(a,si[a.IndexBufferIndex].Header.GetRawData(),j),sv),Read(b,mapped,Index(b,ti[b.IndexBufferIndex].Header.GetRawData(),j),tv))>Tolerance)throw new InvalidDataException("Source UV coordinate changed");}
        }
    }
}
