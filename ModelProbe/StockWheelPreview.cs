using System.IO.Compression;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;

public static class StockWheelPreview
{
    public static void RemapSkeleton(Bundle source,Bundle target,SkeletonBlob native){
        var sourceSkeleton=source.Blobs.OfType<SkeletonBlob>().Single();var sm=source.Blobs.OfType<MeshBlob>().ToArray();var tm=target.Blobs.OfType<MeshBlob>().ToArray();
        if(sm.Length!=tm.Length)throw new InvalidDataException("Wheel remap requires original mesh correspondence");
        for(int i=0;i<sm.Length;i++){
            if(sm[i].SkinningElementsCount!=0)throw new InvalidDataException("Skinned wheel mapping unsupported");
            string name=sourceSkeleton.Bones[sm[i].RigidBoneIndex].Name;var matches=native.Bones.Select((b,index)=>(b,index)).Where(x=>x.b.Name==name).ToArray();
            if(matches.Length!=1)throw new InvalidDataException("Missing/ambiguous native wheel bone: "+name);
            var src=sourceSkeleton.Bones[sm[i].RigidBoneIndex];var dst=matches[0].b;
            if(src.Matrix!=dst.Matrix)throw new InvalidDataException("Wheel bind transforms differ; explicit transform translation required");
            tm[i].RigidBoneIndex=checked((short)matches[0].index);
        }
        for(int i=0;i<target.Blobs.Count;i++)if(target.Blobs[i] is SkeletonBlob)target.Blobs[i]=native;
    }

    public static void Build(string donorZip,string convertedModel,string output,string nativeZip=null,bool motion=false)
    {
        if(Directory.Exists(output))throw new IOException("Output exists");
        using var z=ZipFile.OpenRead(donorZip);var entry=z.Entries.Single(e=>e.FullName.EndsWith("_WheelLF.modelbin",StringComparison.OrdinalIgnoreCase));
        var source=new Bundle();using(var input=entry.Open()){using var bytes=new MemoryStream();input.CopyTo(bytes);bytes.Position=0;source.Load(bytes);}
        var omitted=source.Blobs.OfType<MaterialBlob>().Where(m=>m.Bundle?.Blobs.OfType<MaterialResourceBlob>().Any(r=>r.Path.Replace('/','\\').Contains("\\wheelblur",StringComparison.OrdinalIgnoreCase))==true).Select(MaterialBindings.Id).ToHashSet();
        var model=new Bundle();using(var input=File.OpenRead(convertedModel))model.Load(input);
        if(nativeZip!=null){using var nz=ZipFile.OpenRead(nativeZip);var ne=nz.Entries.Single(e=>e.FullName.EndsWith("_wheel_LF.modelbin",StringComparison.OrdinalIgnoreCase)||e.FullName.EndsWith("_WheelLF.modelbin",StringComparison.OrdinalIgnoreCase));var native=new Bundle();using(var f=ne.Open()){using var ms=new MemoryStream();f.CopyTo(ms);ms.Position=0;native.Load(ms);}RemapSkeleton(source,model,native.Blobs.OfType<SkeletonBlob>().Single());}
        if(motion){if(nativeZip==null)throw new InvalidDataException("Native wheel required for motion material");using var nz=ZipFile.OpenRead(nativeZip);var ne=nz.Entries.Single(e=>e.FullName.EndsWith("_wheel_LF.modelbin",StringComparison.OrdinalIgnoreCase)||e.FullName.EndsWith("_WheelLF.modelbin",StringComparison.OrdinalIgnoreCase));var nb=new Bundle();using(var input=ne.Open()){using var ms=new MemoryStream();input.CopyTo(ms);ms.Position=0;nb.Load(ms);}var blur=nb.Blobs.OfType<MaterialBlob>().Where(m=>m.Bundle?.Blobs.OfType<MaterialResourceBlob>().Any(r=>r.Path.Replace('/','\\').EndsWith("\\wheel_blur.materialbin",StringComparison.OrdinalIgnoreCase))==true).OrderBy(MaterialBindings.Id).First();for(int i=0;i<model.Blobs.Count;i++)if(model.Blobs[i] is MaterialBlob mat&&omitted.Contains(MaterialBindings.Id(mat)))model.Blobs[i]=MaterialBindings.CloneWithId(blur,MaterialBindings.Id(mat));}
        int removed=motion?0:model.Blobs.RemoveAll(b=>b is MeshBlob mesh&&omitted.Contains(mesh.MaterialId));
        int count=model.Blobs.OfType<MeshBlob>().Count();if(count==0)throw new InvalidDataException("No wheel geometry retained");
        foreach(var header in model.Blobs.OfType<ModelBlob>())header.MeshCount=checked((ushort)count);
        MaterialBindings.Validate(model);Directory.CreateDirectory(output);
        using(var f=File.Create(Path.Combine(output,"wheel.modelbin")))model.SerializeConverted(f);
        var check=new Bundle();using(var f=File.OpenRead(Path.Combine(output,"wheel.modelbin")))check.Load(f);
        if(check.Blobs.OfType<MeshBlob>().Count()!=count)throw new InvalidDataException("Wheel mesh roundtrip failed");MaterialBindings.Validate(check);
        File.WriteAllText(Path.Combine(output,"wheel-preview.json"),JsonSerializer.Serialize(new{source=entry.FullName,retainedMeshes=count,omittedBlurMeshes=removed,scope="Source wheel geometry with native material approximations; source blur shaders unsupported, blur proxy draws omitted",limitations="Wheel-specific native skeleton binding restored when native archive supplied; scaling, reflection and rotation require runtime validation"},new JsonSerializerOptions{WriteIndented=true}));
    }
}
