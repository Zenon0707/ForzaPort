using System.Numerics;
using ForzaTools.Bundles.Metadata;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;

public static class SingleYarisHood
{
    static Bundle Read(string path) { var b=new Bundle();using var f=File.OpenRead(path);b.Load(f);if(b.Blobs.Any(x=>x.Tag==0xBAD00000))throw new InvalidDataException("Unparsed model");return b; }
    public static void Build(string convertedYaris, string workingCorrado, string output)
    {
        if(Directory.Exists(output))throw new IOException("Output exists");
        var donor=Read(convertedYaris);var native=Read(workingCorrado);
        var skeleton=native.Blobs.OfType<SkeletonBlob>().Single();
        var materials=native.Blobs.OfType<MaterialBlob>().ToArray();
        var nativeMesh=native.Blobs.OfType<MeshBlob>().First();
        if(materials.Length==0)throw new InvalidDataException("No native material");
        var paintIndex=Array.FindIndex(materials,m=>m.Bundle?.Blobs.OfType<MaterialResourceBlob>().Any(r=>r.Path.EndsWith("\\carpaint.materialbin",StringComparison.OrdinalIgnoreCase))==true);
        if(paintIndex<0)throw new InvalidDataException("Native carpaint template missing");
        var paintId=checked((short)materials[paintIndex].Metadatas.OfType<IdentifierMetadata>().Single().Id);
        var ids=materials.Select(m=>m.Metadatas.OfType<IdentifierMetadata>().Single().Id).ToArray();
        if(ids.Distinct().Count()!=ids.Length||ids.Any(id=>id>=materials.Length))throw new InvalidDataException("Native material IDs are not a unique in-range table");
        var meshes=donor.Blobs.OfType<MeshBlob>().ToArray();
        if(meshes.Any(m=>m.SkinningElementsCount!=0))throw new InvalidDataException("Skinned mesh requires remap");
        // Bake source rigid-bone placement before rebinding to native root.
        var sourceSkeleton=donor.Blobs.OfType<SkeletonBlob>().Single();
        var boneIds=meshes.Select(m=>m.RigidBoneIndex).Distinct().ToArray();
        if(boneIds.Length!=1)throw new InvalidDataException("Single-part test requires one rigid bone");
        int boneId=boneIds[0];var placement=Matrix4x4.Identity;var visited=new HashSet<int>();
        while(boneId>=0){if(boneId>=sourceSkeleton.Bones.Count||!visited.Add(boneId))throw new InvalidDataException("Invalid bone hierarchy");placement*=sourceSkeleton.Bones[boneId].Matrix;boneId=sourceSkeleton.Bones[boneId].ParentId;}
        var positionIds=meshes.SelectMany(m=>m.VertexBuffers.Where(v=>v.InputSlot==0)).Select(v=>v.Index).ToHashSet();
        var minimum=new Vector3(float.PositiveInfinity);var maximum=new Vector3(float.NegativeInfinity);
        foreach(var vb in donor.Blobs.OfType<VertexBufferBlob>()){
            int id=(int)vb.Metadatas.OfType<IdentifierMetadata>().Single().Id;if(!positionIds.Contains(id))continue;
            if(vb.Header.Stride!=12)throw new InvalidDataException("Expected decoded float3 positions");
            var data=vb.Header.GetRawData();for(int o=0;o+12<=data.Length;o+=12){var v=Vector3.Transform(new Vector3(BitConverter.ToSingle(data,o),BitConverter.ToSingle(data,o+4),BitConverter.ToSingle(data,o+8)),placement);if(!float.IsFinite(v.X+v.Y+v.Z))throw new InvalidDataException("Nonfinite transformed position");minimum=Vector3.Min(minimum,v);maximum=Vector3.Max(maximum,v);BitConverter.TryWriteBytes(data.AsSpan(o,4),v.X);BitConverter.TryWriteBytes(data.AsSpan(o+4,4),v.Y);BitConverter.TryWriteBytes(data.AsSpan(o+8,4),v.Z);}vb.Header.SetRawData(data,vb.Header.Length,12);
        }
        // Explicit static diagnostic: bonnet follows native root after source placement is baked.
        foreach(var mesh in meshes){mesh.MaterialId=paintId;mesh.MaterialGroups=new(){new short[]{paintId}};mesh.RigidBoneIndex=nativeMesh.RigidBoneIndex;}
        donor.Blobs.RemoveAll(b=>b is MaterialBlob||b is SkeletonBlob);
        donor.Blobs.Add(skeleton);donor.Blobs.AddRange(materials);
        foreach(var model in donor.Blobs.OfType<ModelBlob>()){model.MaterialCount=checked((ushort)materials.Length);model.MeshCount=checked((ushort)meshes.Length);}
        Directory.CreateDirectory(output);var path=Path.Combine(output,Path.GetFileName(workingCorrado));
        using(var f=File.Create(path))donor.SerializeConverted(f);
        var check=Read(path);
        if(check.Blobs.OfType<MeshBlob>().Any(m=>m.MaterialId!=paintId||m.RigidBoneIndex!=nativeMesh.RigidBoneIndex))throw new InvalidDataException("Binding roundtrip failed");
        if(!check.Blobs.OfType<VertexBufferBlob>().Select(v=>Convert.ToHexString(v.Header.GetRawData())).SequenceEqual(donor.Blobs.OfType<VertexBufferBlob>().Select(v=>Convert.ToHexString(v.Header.GetRawData()))))throw new InvalidDataException("Geometry changed during save");
        File.WriteAllText(Path.Combine(output,"report.json"),JsonSerializer.Serialize(new{test="single static Yaris body part on working Corrado",part=Path.GetFileName(convertedYaris),sourceBone=sourceSkeleton.Bones[boneIds[0]].Name,placementTranslation=new[]{placement.M41,placement.M42,placement.M43},bounds=new{min=new[]{minimum.X,minimum.Y,minimum.Z},max=new[]{maximum.X,maximum.Y,maximum.Z}},meshes=meshes.Length,materialSlots=materials.Length,paintIndex,paintId,rigidBone=skeleton.Bones[nativeMesh.RigidBoneIndex].Name,geometry="decoded Yaris float3 buffers transformed by source rigid-bone hierarchy; saved buffer bytes verified",limitations="Explicit native carpaint approximation; static bone binding; bonnet fit, source shading and runtime compatibility unvalidated; scene and animations unchanged"},new JsonSerializerOptions{WriteIndented=true}));
    }
}
