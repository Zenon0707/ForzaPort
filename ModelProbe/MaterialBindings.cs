using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;

public static class MaterialBindings
{
    public static short Id(MaterialBlob m)=>checked((short)m.Metadatas.OfType<IdentifierMetadata>().Single().Id);
    // Clone the entire template: mutating a shared template would corrupt every replacement's ID.
    public static MaterialBlob CloneWithId(MaterialBlob template,short sourceId)
    {
        if(sourceId<0)throw new InvalidDataException("Negative material ID");
        var wrapper=new Bundle{VersionMajor=1,VersionMinor=0};wrapper.Blobs.Add(template);
        using var stream=new MemoryStream();wrapper.SerializeConverted(stream);stream.Position=0;var copy=new Bundle();copy.Load(stream);
        var result=copy.Blobs.OfType<MaterialBlob>().Single();result.Metadatas.OfType<IdentifierMetadata>().Single().Id=(uint)sourceId;return result;
    }
    public static void SelfTest()
    {
        var template=new MaterialBlob{Tag=Bundle.TAG_BLOB_MaterialInstance,VersionMajor=1,Bundle=new Bundle{VersionMajor=1}};
        template.Metadatas.Add(new IdentifierMetadata{Tag=BundleMetadata.TAG_METADATA_Identifier,Id=7});
        var a=CloneWithId(template,0);var b=CloneWithId(template,1);
        if(Id(template)!=7||Id(a)!=0||Id(b)!=1||ReferenceEquals(a,b))throw new Exception("Clone ID isolation failed");
        var model=new Bundle();model.Blobs.Add(a);model.Blobs.Add(b);var mesh=new MeshBlob{MaterialId=1,IsNotShadow=true};model.Blobs.Add(mesh);Validate(model);
        a.Metadatas.OfType<IdentifierMetadata>().Single().Id=1;
        bool rejected=false;try{Validate(model);}catch(InvalidDataException){rejected=true;}if(!rejected)throw new Exception("Duplicate IDs accepted");
        a.Metadatas.OfType<IdentifierMetadata>().Single().Id=0;mesh.MaterialId=-1;rejected=false;try{Validate(model);}catch(InvalidDataException){rejected=true;}if(!rejected)throw new Exception("Missing colour binding accepted");
        mesh.IsNotShadow=false;mesh.IsShadow=true;Validate(model);
        var header=new ModelBlob{MeshCount=1,MaterialCount=1};model.Blobs.Add(header);rejected=false;try{Validate(model);}catch(InvalidDataException){rejected=true;}if(!rejected)throw new Exception("Stale model material count accepted");header.MaterialCount=2;Validate(model);header.MeshCount=2;rejected=false;try{Validate(model);}catch(InvalidDataException){rejected=true;}if(!rejected)throw new Exception("Stale mesh count accepted");
        header.MeshCount=1;model.Blobs.Add(new VertexBufferBlob());rejected=false;try{Validate(model);}catch(InvalidDataException){rejected=true;}if(!rejected)throw new Exception("Phantom/missing buffer count accepted");header.BuffersCount=1;Validate(model);
        model.Blobs.Add(new VertexLayoutBlob());rejected=false;try{Validate(model);}catch(InvalidDataException){rejected=true;}if(!rejected)throw new Exception("Stale vertex-layout count accepted");header.VertexLayoutCount=1;Validate(model);
        Console.WriteLine("PASS: clone isolation, material binding guards, stale material/mesh/buffer/layout header rejection, native shadow-only support");
    }
    public static void Validate(Bundle b)
    {
        var materials=b.Blobs.OfType<MaterialBlob>().ToArray();var ids=materials.Select(Id).ToArray();
        foreach(var header in b.Blobs.OfType<ModelBlob>()){if(header.MaterialCount!=materials.Length)throw new InvalidDataException($"Model material header {header.MaterialCount} differs from actual {materials.Length}");if(header.MeshCount!=b.Blobs.OfType<MeshBlob>().Count())throw new InvalidDataException("Model mesh header differs from actual draws");if(header.BuffersCount!=b.Blobs.Count(x=>x is VertexBufferBlob||x is IndexBufferBlob||x is MorphBufferBlob||x is SkinBufferBlob))throw new InvalidDataException("Model buffer header differs from actual buffers");if(header.VertexLayoutCount!=b.Blobs.OfType<VertexLayoutBlob>().Count())throw new InvalidDataException("Model vertex-layout header differs from actual layouts");}
        if(ids.Distinct().Count()!=ids.Length||ids.Any(i=>i<0||i>=ids.Length))throw new InvalidDataException("Duplicate or out-of-range material table IDs");
        foreach(var mesh in b.Blobs.OfType<MeshBlob>()){
            // Native FH2 shadow-only draws legitimately carry -1. Colour draws require a real ID.
            if(mesh.MaterialId==-1&&mesh.IsShadow&&!mesh.IsNotShadow)continue;
            if(!ids.Contains(mesh.MaterialId))throw new InvalidDataException("Unresolved colour mesh material ID");
        }
    }
}
