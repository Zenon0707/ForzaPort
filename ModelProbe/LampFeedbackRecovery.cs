using System.IO.Compression;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;

// Explicit evidence-backed overrides; masked multi-function lamps stay unresolved.
public static class LampFeedbackRecovery {
static string Unchanged(Bundle b,HashSet<short> ids)=>string.Join("|",b.Blobs.Where(v=>!(v is MaterialBlob mat&&ids.Contains(MaterialBindings.Id(mat)))&&!(v is MeshBlob mesh&&ids.Contains(mesh.MaterialId))).Select(v=>{var wrapper=new Bundle{VersionMajor=1};wrapper.Blobs.Add(v);using var ms=new MemoryStream();wrapper.SerializeConverted(ms);return Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(ms.ToArray()));}));
public static void Stage(string planFile){
 using var doc=JsonDocument.Parse(File.ReadAllText(planFile));var plan=doc.RootElement;string root=plan.GetProperty("root").GetString(),output=plan.GetProperty("output").GetString();
 if(Directory.Exists(output))throw new IOException("Fresh output required");var rows=new List<object>();
 foreach(var item in plan.GetProperty("models").EnumerateArray()){
  string rel=NativeWindowRecovery.SafeRelative(item.GetProperty("relative").GetString());Bundle b;using(var f=File.OpenRead(Path.Combine(root,rel)))b=VisualRefinement.Read(f);
  var ids=item.GetProperty("materials").EnumerateArray().Select(op=>op.GetProperty("id").GetInt16()).ToHashSet();if(ids.Count!=item.GetProperty("materials").GetArrayLength())throw new InvalidDataException("Duplicate material target");
  var geometry=NativeWindowRecovery.Geometry(b);var unaffected=Unchanged(b,ids);var changed=new List<object>();
  foreach(var op in item.GetProperty("materials").EnumerateArray()){
   short id=op.GetProperty("id").GetInt16();int at=b.Blobs.FindIndex(v=>v is MaterialBlob m&&MaterialBindings.Id(m)==id);if(at<0)throw new InvalidDataException("Missing target material");var current=(MaterialBlob)b.Blobs[at];
   if(op.TryGetProperty("libraryMaterial",out var library)){
    var resource=current.Bundle.Blobs.OfType<MaterialResourceBlob>().Single();if(!resource.Path.EndsWith("\\gls_clear.materialbin",StringComparison.OrdinalIgnoreCase))throw new InvalidDataException("Lens baseline changed");
    if(library.GetString()!=@"game:\media\cars\_library\materials\basematerials\gls_red.materialbin")throw new InvalidDataException("Unsupported lens override");resource.Path=library.GetString();
    foreach(var mesh in b.Blobs.OfType<MeshBlob>().Where(m=>m.MaterialId==id&&m.IsNotShadow)){mesh.IsOpaque=false;mesh.IsTransparent=true;mesh.IsDecal=false;mesh.IsAlphaToCoverage=false;}
   }else{
    using var z=ZipFile.OpenRead(op.GetProperty("nativeZip").GetString());var native=VisualRefinement.Entry(z,op.GetProperty("nativeModel").GetString());short nativeId=op.GetProperty("nativeMaterialId").GetInt16();var template=native.Blobs.OfType<MaterialBlob>().Single(m=>MaterialBindings.Id(m)==nativeId);
    if(op.TryGetProperty("nativeState",out var stateElement)){int state=stateElement.GetInt32();if(!template.Bundle.Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters).Any(p=>p.NameHash==0x493073A0&&p.Value is int value&&value==state))throw new InvalidDataException("Native channel differs from plan");}
    else if(!op.TryGetProperty("nativeClearLens",out var lens)||!lens.GetBoolean()||!rel.Contains("headlight",StringComparison.OrdinalIgnoreCase)||!current.Bundle.Blobs.OfType<MaterialResourceBlob>().Single().Path.EndsWith(@"\gls_clear.materialbin",StringComparison.OrdinalIgnoreCase)||!template.Bundle.Blobs.OfType<MaterialResourceBlob>().Single().Path.EndsWith(@"\gls_clear.materialbin",StringComparison.OrdinalIgnoreCase)||!native.Blobs.OfType<MeshBlob>().Any(m=>m.MaterialId==nativeId&&m.IsNotShadow&&m.IsTransparent&&!m.IsOpaque))throw new InvalidDataException("Explicit transparent native headlamp lens required when no emission state is supplied");
    var copy=MaterialBindings.CloneWithId(template,id);copy.Metadatas.OfType<NameMetadata>().Single().Name=current.Metadatas.OfType<NameMetadata>().Single().Name;b.Blobs[at]=copy;
    var draw=native.Blobs.OfType<MeshBlob>().First(m=>m.MaterialId==nativeId&&m.IsNotShadow);
    foreach(var mesh in b.Blobs.OfType<MeshBlob>().Where(m=>m.MaterialId==id&&m.IsNotShadow)){mesh.IsOpaque=draw.IsOpaque;mesh.IsTransparent=draw.IsTransparent;mesh.IsDecal=draw.IsDecal;mesh.IsAlphaToCoverage=draw.IsAlphaToCoverage;mesh.BucketOrder=draw.BucketOrder;}
   }
   changed.Add(new{material=id,reason=op.GetProperty("reason").GetString()});
  }
  MaterialBindings.Validate(b);if(NativeWindowRecovery.Geometry(b)!=geometry)throw new InvalidDataException("Geometry changed");var dest=Path.Combine(output,rel);Directory.CreateDirectory(Path.GetDirectoryName(dest)!);using(var f=File.Create(dest))b.SerializeConverted(f);
  using(var f=File.OpenRead(dest)){var check=VisualRefinement.Read(f);MaterialBindings.Validate(check);if(NativeWindowRecovery.Geometry(check)!=geometry)throw new InvalidDataException("Geometry readback changed");if(Unchanged(check,ids)!=unaffected)throw new InvalidDataException("Untargeted material/draw data changed");}
  rows.Add(new{model=rel,changed,geometryUnchanged=true,untargetedBlobsPreserved=true});
 }
 File.WriteAllText(Path.Combine(output,"feedback-report.json"),JsonSerializer.Serialize(new{status="STAGED_RUNTIME_UNPROVEN",models=rows,limitations="Explicit native donor overrides; Audi reverse is an unconfirmed masked-surface candidate. Other masked indicators and projection remain unsupported."},new JsonSerializerOptions{WriteIndented=true}));
}
}
