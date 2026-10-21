using System.IO.Compression;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;

public static class StockWheelPreview
{
    // Structural source conversion: no previously converted wheels or recipe cache.
    public static void ConvertSource(string sourceZip,string sourceEntry,string nativeZip,string nativeEntry,string output){
        if(Directory.Exists(output))throw new IOException("Fresh wheel output required");
        using var sz=ZipFile.OpenRead(sourceZip);using var nz=ZipFile.OpenRead(nativeZip);
        var source=VisualRefinement.Entry(sz,sourceEntry);var model=VisualRefinement.Entry(sz,sourceEntry);var native=VisualRefinement.Entry(nz,nativeEntry);
        var original=source.Blobs.OfType<MeshBlob>().ToArray();
        if(original.Length==0||original.Any(m=>m.SkinningElementsCount!=0))throw new InvalidDataException("Unsupported empty/skinned stock rim");
        string Shader(MaterialBlob m)=>m.Bundle?.Blobs.OfType<MaterialResourceBlob>().Single().Path.Replace('/','\\').ToLowerInvariant()??"";
        var templates=nz.Entries.Where(e=>e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase)&&e.FullName.Contains("wheel",StringComparison.OrdinalIgnoreCase))
            .SelectMany(e=>VisualRefinement.Entry(nz,e.FullName).Blobs.OfType<MaterialBlob>()).ToArray();
        MaterialBlob Template(string suffix)=>templates.FirstOrDefault(m=>Shader(m).EndsWith("\\"+suffix)&&!m.Bundle.Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters).Any(p=>p.Value is TextureParameter))
            ??throw new InvalidDataException("Texture-free native wheel template missing: "+suffix);
        MaterialBlob SharedTemplate(string entry){
            using var library=ZipFile.OpenRead(Path.Combine(Path.GetDirectoryName(nativeZip)!,"_library/Materials.zip"));
            var defaults=VisualRefinement.Entry(library,entry).Blobs.OfType<MaterialShaderParameterBlob>().Single();
            var material=MaterialBindings.CloneWithId(templates.OrderBy(Shader,StringComparer.Ordinal).First(),0);
            material.Bundle.Blobs.OfType<MaterialResourceBlob>().Single().Path=@"game:\media\cars\_library\materials\"+entry.Replace('/','\\');
            var wrapper=new Bundle{VersionMajor=1};wrapper.Blobs.Add(defaults);using var ms=new MemoryStream();wrapper.SerializeConverted(ms);ms.Position=0;
            material.Bundle.Blobs.RemoveAll(b=>b is MaterialShaderParameterBlob);material.Bundle.Blobs.Add(VisualRefinement.Read(ms).Blobs.OfType<MaterialShaderParameterBlob>().Single());
            foreach(var texture in material.Bundle.Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters).Select(p=>p.Value).OfType<TextureParameter>()){
                string path=texture.Path.Replace('\\','/').ToLowerInvariant();
                if(path.Contains("..")||!(path.StartsWith("game:/media/_library/")||path.StartsWith("game:/media/cars/_library/")))throw new InvalidDataException("Native default requires a non-shared texture dependency");
            }
            return material;
        }
        var matte=templates.FirstOrDefault(m=>Shader(m).EndsWith("\\paint_matteblack.materialbin")&&!m.Bundle.Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters).Any(p=>p.Value is TextureParameter))
            ??SharedTemplate("wheelmaterials/paint_matteblack.materialbin");
        MaterialBlob rubber=null;
        var mapping=new List<object>();var flatIds=new HashSet<short>();
        var normals=NormalRepair.Capture(model);var result=new ForzaTechStudio.Services.ConversionResult();
        new ForzaTechStudio.Services.ModelbinConversionService().ConvertModelbinBundle(model,ForzaTechStudio.Services.ForzaGameTarget.FH2,result,new ForzaTechStudio.Services.ConversionOptions{SourceDetectedGame="FH6",SourceModelbinFileName=sourceEntry});
        if(result.Errors.Count>0)throw new InvalidDataException(string.Join(";",result.Errors));
        NormalRepair.Apply(model,normals);PositionRepair.Apply(source,model,null);
        var draws=model.Blobs.OfType<MeshBlob>().ToArray();if(draws.Length!=original.Length)throw new InvalidDataException("Source wheel mesh loss");
        foreach(var old in model.Blobs.OfType<MaterialBlob>().ToArray()){
            var src=source.Blobs.OfType<MaterialBlob>().Single(m=>MaterialBindings.Id(m)==MaterialBindings.Id(old));var shader=Shader(src);
            var template=shader.Contains("wheelblur")||shader.Contains("wheel_blur")?Template("wheel_blur.materialbin"):
                shader.Contains("backfacinggeo")?Template("backfacinggeo.materialbin"):
                IsTyreShader(shader)?templates.FirstOrDefault(m=>Shader(m)==shader)
                    ??(shader.EndsWith("\\rubber.materialbin")?(rubber??=SharedTemplate("basematerials/rubber_smooth.materialbin"))
                        :throw new InvalidDataException("Native tyre material role missing: "+shader)):matte;
            model.Blobs[model.Blobs.IndexOf(old)]=MaterialBindings.CloneWithId(template,MaterialBindings.Id(old));
            mapping.Add(new{id=MaterialBindings.Id(old),source=shader,target=Shader(template)});if(ReferenceEquals(template,matte))flatIds.Add(MaterialBindings.Id(old));
        }
        for(int i=0;i<draws.Length;i++){
            draws[i].MaterialId=original[i].MaterialId;
            draws[i].MaterialGroups=new(){new short[]{draws[i].MaterialId}};
            if(draws[i].IsNotShadow&&flatIds.Contains(draws[i].MaterialId)){draws[i].IsOpaque=true;draws[i].IsTransparent=false;draws[i].IsDecal=false;draws[i].IsAlphaToCoverage=false;}
        }
        RemapSkeleton(source,model,native.Blobs.OfType<SkeletonBlob>().Single());MaterialBindings.Validate(model);
        Directory.CreateDirectory(output);var file=Path.Combine(output,"wheel.modelbin");using(var f=File.Create(file))model.SerializeConverted(f);
        Bundle check;using(var f=File.OpenRead(file))check=VisualRefinement.Read(f);MaterialBindings.Validate(check);
        if(!check.Blobs.OfType<MeshBlob>().Select(m=>m.MaterialId).SequenceEqual(original.Select(m=>m.MaterialId)))throw new InvalidDataException("Serialized wheel material assignments lost");
        GeometryEquivalence.Run(sourceZip,sourceEntry,file,Path.Combine(output,"geometry.json"));
        File.WriteAllText(Path.Combine(output,"wheel-conversion.json"),JsonSerializer.Serialize(new{status="SOURCE_STOCK_WHEEL_CONVERTED_RUNTIME_UNPROVEN",sourceEntry,nativeEntry,sourceDraws=original.Length,outputDraws=draws.Length,materials=mapping,geometryVerified=true,limitations=new[]{"Deterministic native matte rim finish; shared native shader defaults where necessary; source finish detail is not preserved; generic rubber uses native smooth-rubber defaults","Source morph payload retained; motion, morph scale and native rendering require gameplay verification"}},new JsonSerializerOptions{WriteIndented=true}));
    }
    public static bool IsTyreShader(string shader){
        var name=shader.Replace('\\','/').Split('/').Last().ToLowerInvariant();
        return name.Contains("rubber")||name.Contains("tire")||name.Contains("tyre");
    }
    public static void TestMaterialRoles(){
        if(!IsTyreShader(@"game:\rubber_sidewall.materialbin")||!IsTyreShader("game:/TIRE.materialbin")||IsTyreShader("game:/rubber_directory/paint.materialbin"))throw new Exception("Wheel material role classification failed");
        Console.WriteLine("PASS: tyre roles remain separate from flattened rim finishes");
    }
    public static void StageRestPose(string input,string output){
        if(Directory.Exists(output))throw new IOException("Fresh output required");var b=new Bundle();using(var f=File.OpenRead(input))b.Load(f);MaterialBindings.Validate(b);
        var meshes=b.Blobs.OfType<MeshBlob>().ToArray();if(meshes.Length==0||meshes.Any(m=>m.SkinningElementsCount!=0))throw new InvalidDataException("Rigid wheel required");
        if(!b.Blobs.OfType<MorphBufferBlob>().Any()||!meshes.Any(m=>m.MorphTargetCount>0))throw new InvalidDataException("No retained morph state to disable");
        // Keep the named controller channels for the stock-wheel animation lookup,
        // but detach these draws from their morph buffers.
        var geometry=NativeWindowRecovery.Geometry(b);int removed=b.Blobs.RemoveAll(v=>v is MorphBufferBlob);
        foreach(var mesh in meshes){mesh.MorphTargetCount=0;mesh.MorphDataBufferIndex=-1;mesh.IsMorphDamage=false;}
        foreach(var header in b.Blobs.OfType<ModelBlob>())header.BuffersCount=checked((ushort)b.Blobs.Count(v=>v is VertexBufferBlob||v is IndexBufferBlob||v is MorphBufferBlob||v is SkinBufferBlob));
        MaterialBindings.Validate(b);Directory.CreateDirectory(output);var path=Path.Combine(output,"wheel.modelbin");using(var f=File.Create(path))b.SerializeConverted(f);
        var check=new Bundle();using(var f=File.OpenRead(path))check.Load(f);MaterialBindings.Validate(check);
        if(check.Blobs.OfType<MeshBlob>().Count()!=meshes.Length||check.Blobs.OfType<MeshBlob>().Any(m=>m.MorphTargetCount!=0||m.MorphDataBufferIndex!=-1)||check.Blobs.Any(v=>v is MorphBufferBlob)||NativeWindowRecovery.Geometry(check)!=geometry)throw new InvalidDataException("Rest-pose readback differs");
        File.WriteAllText(Path.Combine(output,"rest-pose-report.json"),JsonSerializer.Serialize(new{status="STAGED_STATIC_MORPH_DIAGNOSTIC_RUNTIME_UNPROVEN",draws=meshes.Length,removedMorphBlobs=removed,positionAndIndexBuffersUnchanged=true,limitations="Static stock wheel only; motion blur and morph-driven width/profile adjustments disabled. Does not prove engine visibility at speed."},new JsonSerializerOptions{WriteIndented=true}));
    }
    // Explicit diagnostic only: reuse the lowest retained rigid LOD where removal
    // of unsupported blur draws left holes. Does not translate motion shaders.
    public static void StageLodFallback(string input,string output){
        if(Directory.Exists(output))throw new IOException("Output exists");
        var model=new Bundle();using(var f=File.OpenRead(input))model.Load(f);
        var meshes=model.Blobs.OfType<MeshBlob>().ToArray();
        if(meshes.Length==0||meshes.Any(m=>m.SkinningElementsCount!=0))throw new InvalidDataException("Rigid wheel required");
        int coverage=meshes.Aggregate(0,(bits,m)=>bits|m.LODFlags),missing=0x7f&~coverage;
        if(coverage!=0x1f||missing!=0x60)throw new InvalidDataException("Diagnostic requires exactly the known LOD4/5 gap");
        int lowest=Enumerable.Range(0,7).Where(i=>(coverage&(1<<i))!=0).DefaultIfEmpty(-1).Max();
        if(lowest<0)throw new InvalidDataException("No retained LOD");
        var selected=meshes.Where(m=>(m.LODFlags&(1<<lowest))!=0).ToArray();
        if(!selected.Any(m=>m.IsNotShadow))throw new InvalidDataException("No visible fallback draw");
        foreach(var m in selected)m.LODFlags=checked((ushort)(m.LODFlags|missing));
        MaterialBindings.Validate(model);Directory.CreateDirectory(output);
        using(var f=File.Create(Path.Combine(output,"wheel.modelbin")))model.SerializeConverted(f);
        var check=new Bundle();using(var f=File.OpenRead(Path.Combine(output,"wheel.modelbin")))check.Load(f);
        MaterialBindings.Validate(check);
        if(check.Blobs.OfType<MeshBlob>().Count()!=meshes.Length||check.Blobs.OfType<MeshBlob>().Aggregate(0,(bits,m)=>bits|m.LODFlags)!=0x7f)throw new InvalidDataException("LOD fallback readback failed");
        File.WriteAllText(Path.Combine(output,"lod-fallback.json"),JsonSerializer.Serialize(new{status="STAGED_DIAGNOSTIC_RUNTIME_UNPROVEN",coverageBefore=coverage,missingFlags=missing,fallbackFlag=1<<lowest,changedDraws=selected.Length,meshCount=meshes.Length,limitations="Only LOD selection flags changed; no motion shader or texture correction. Static low-detail fallback may remain sharp in motion."},new JsonSerializerOptions{WriteIndented=true}));
    }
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
