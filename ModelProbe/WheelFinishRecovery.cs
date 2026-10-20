using System.IO.Compression;
using System.Numerics;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;

// Explicit source-wheel stage. Native wheel-used finish, retained morphs and blur geometry.
public static class WheelFinishRecovery {
static string Shader(MaterialBlob m)=>m.Bundle?.Blobs.OfType<MaterialResourceBlob>().Single().Path.Replace('/','\\').ToLowerInvariant()??"";
static IEnumerable<ShaderParameter> P(MaterialBlob m)=>m.Bundle?.Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters)??Enumerable.Empty<ShaderParameter>();
static Bundle Read(string path){using var f=File.OpenRead(path);return VisualRefinement.Read(f);}
static string Motion(Bundle b)=>string.Join("|",b.Blobs.OfType<MorphBufferBlob>().Select(v=>Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(v.Header.GetRawData()))));
public static void Flatten(string input,string nativeModel,short nativeId,string output){
 if(Directory.Exists(output))throw new IOException("Fresh output required");var b=Read(input);var native=Read(nativeModel);MaterialBindings.Validate(b);var template=native.Blobs.OfType<MaterialBlob>().Single(m=>MaterialBindings.Id(m)==nativeId);
 if(!Shader(template).EndsWith(@"\wheelmaterials\paint_matteblack.materialbin")||P(template).Any(p=>p.Value is TextureParameter))throw new InvalidDataException("Verified texture-free native matte-black rim instance required");
 var meshes=b.Blobs.OfType<MeshBlob>().ToArray();if(meshes.Length==0||meshes.Any(m=>m.SkinningElementsCount!=0))throw new InvalidDataException("Rigid wheel required");
 var geometry=NativeWindowRecovery.Geometry(b);var motion=Motion(b);var names=b.Blobs.OfType<MorphBlob>().SelectMany(m=>m.Strings).ToArray();var rows=new List<short>();
 foreach(var old in b.Blobs.OfType<MaterialBlob>().ToArray()){
  if(Shader(old).Contains("wheel_blur")||Shader(old).Contains("backfacinggeo"))continue;
  short id=MaterialBindings.Id(old);var copy=MaterialBindings.CloneWithId(template,id);copy.Metadatas.OfType<NameMetadata>().Single().Name=old.Metadatas.OfType<NameMetadata>().Single().Name;b.Blobs[b.Blobs.IndexOf(old)]=copy;
  foreach(var mesh in meshes.Where(m=>m.MaterialId==id&&m.IsNotShadow)){mesh.IsOpaque=true;mesh.IsTransparent=false;mesh.IsDecal=false;mesh.IsAlphaToCoverage=false;}
  rows.Add(id);
 }
 if(rows.Count==0)throw new InvalidDataException("No rim finishes to flatten");MaterialBindings.Validate(b);Directory.CreateDirectory(output);var dest=Path.Combine(output,"wheel.modelbin");using(var f=File.Create(dest))b.SerializeConverted(f);var check=Read(dest);MaterialBindings.Validate(check);
 if(NativeWindowRecovery.Geometry(check)!=geometry||Motion(check)!=motion||!names.SequenceEqual(check.Blobs.OfType<MorphBlob>().SelectMany(m=>m.Strings))||check.Blobs.OfType<MeshBlob>().Count()!=meshes.Length)throw new InvalidDataException("Flat finish changed geometry/morph state");
 if(check.Blobs.OfType<MaterialBlob>().Where(m=>rows.Contains(MaterialBindings.Id(m))).Any(m=>Shader(m)!=Shader(template)||P(m).Any(p=>p.Value is TextureParameter)))throw new InvalidDataException("Flat finish readback differs");
 File.WriteAllText(Path.Combine(output,"flat-finish-report.json"),JsonSerializer.Serialize(new{status="STAGED_MATTE_RIM_FINISH_RUNTIME_UNPROVEN",draws=meshes.Length,flattenedMaterialIds=rows,nativeShader=Shader(template),geometryUnchanged=true,morphStateUnchanged=true,blurMaterialsPreserved=true,limitations="Rim finish flattened to native matte black; coloured inserts, carbon detail and badges intentionally lost. This does not merge geometry or remove wheel morphs."},new JsonSerializerOptions{WriteIndented=true}));
}
// Retained command name fails closed: source 0x38B56360 is not a universal visible base colour.
public static void Stage(string sourceFile,string convertedFile,string nativeZip,string output)=>throw new InvalidDataException("Source wheel-colour recipe rejected by runtime feedback; use the explicit --wheel-flat-finish policy");
}
