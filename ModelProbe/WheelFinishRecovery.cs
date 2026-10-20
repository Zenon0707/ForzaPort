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
public static void Stage(string sourceFile,string convertedFile,string nativeZip,string output){
 if(Directory.Exists(output))throw new IOException("Fresh output required");var src=Read(sourceFile);var b=Read(convertedFile);MaterialBindings.Validate(b);
 var sm=src.Blobs.OfType<MeshBlob>().ToArray();var meshes=b.Blobs.OfType<MeshBlob>().ToArray();if(sm.Length!=meshes.Length||!sm.Select(m=>m.IndexCount).SequenceEqual(meshes.Select(m=>m.IndexCount)))throw new InvalidDataException("Complete source draw correspondence required; omitted motion proxies are not accepted");
 if(meshes.Any(m=>m.SkinningElementsCount!=0))throw new InvalidDataException("Rigid wheel required");
 // Source normals must already have been reconstructed, including omitted-normal X.
 var normalSnapshot=NormalRepair.Capture(src);var vertices=b.Blobs.OfType<VertexBufferBlob>().ToDictionary(v=>(int)v.Metadatas.OfType<IdentifierMetadata>().Single().Id);int mismatches=0;float maxNormalError=0;foreach(var sample in normalSnapshot.Samples){var h=vertices[sample.BufferId].Header;int at=sample.Vertex*h.Stride;var expected=new[]{sample.X,sample.Y,sample.Z};for(int i=0;i<3;i++){var actual=BitConverter.ToUInt16(h.GetRawData(),at+i*2);if(actual!=BitConverter.HalfToUInt16Bits((Half)expected[i])){mismatches++;maxNormalError=Math.Max(maxNormalError,Math.Abs((float)BitConverter.UInt16BitsToHalf(actual)-expected[i]));}}}Console.WriteLine($"Normal samples {normalSnapshot.Samples.Count}; mismatched components {mismatches}; max error {maxNormalError}");
 if(!float.IsFinite(maxNormalError)||maxNormalError>.001f)throw new InvalidDataException("Converted wheel normals differ from source beyond half-precision tolerance");
 var geometry=NativeWindowRecovery.Geometry(b);var motion=Motion(b);
 using var z=ZipFile.OpenRead(nativeZip);var entry=z.Entries.Single(e=>e.FullName.EndsWith("_wheelLF.modelbin",StringComparison.OrdinalIgnoreCase)||e.FullName.EndsWith("_wheel_LF.modelbin",StringComparison.OrdinalIgnoreCase));var native=VisualRefinement.Entry(z,entry.FullName);
 var templates=native.Blobs.OfType<MaterialBlob>().ToArray();var painted=templates.First(m=>Shader(m).EndsWith(@"\metalpainted_001.materialbin")&&P(m).Any(p=>p.NameHash==0xEF5CCE09&&p.Value is Vector4));
 var blur=templates.First(m=>Shader(m).EndsWith(@"\wheel_blur.materialbin"));var frame=templates.First(m=>Shader(m).EndsWith(@"\backfacinggeo.materialbin"));var originals=src.Blobs.OfType<MaterialBlob>().ToDictionary(MaterialBindings.Id);var rows=new List<object>();
 foreach(var old in b.Blobs.OfType<MaterialBlob>().ToArray()){
  short id=MaterialBindings.Id(old);var original=originals[id];var sh=Shader(original);MaterialBlob template=null;Vector4? color=null;string reason="";
  if(sh.EndsWith(@"\wheelpaint.materialbin")){var p=P(original).SingleOrDefault(p=>p.NameHash==0x38B56360);if(p?.Value is not Vector4 c||!float.IsFinite(c.X)||!float.IsFinite(c.Y)||!float.IsFinite(c.Z)||c.X<0||c.Y<0||c.Z<0||c.X>1||c.Y>1||c.Z>1)throw new InvalidDataException("Missing/invalid source wheel base colour");template=painted;color=c;reason="Source wheel base colour with native wheel-used painted-metal finish; flake/clearcoat approximated";}
  else if(sh.Contains(@"\wheelblur")){template=blur;reason="Native stock-wheel blur material; original proxy geometry and morphs retained";}
  else if(sh.EndsWith(@"\blackhole.materialbin")||sh.EndsWith(@"\blackframe.materialbin")){template=frame;reason="Native wheel cavity material";}
  if(template==null)continue;var copy=MaterialBindings.CloneWithId(template,id);copy.Metadatas.OfType<NameMetadata>().Single().Name=old.Metadatas.OfType<NameMetadata>().Single().Name;if(color.HasValue)P(copy).Single(p=>p.NameHash==0xEF5CCE09).Value=color.Value;
  b.Blobs[b.Blobs.IndexOf(old)]=copy;
  if(sh.Contains(@"\wheelblur")){var draw=native.Blobs.OfType<MeshBlob>().First(m=>m.MaterialId==MaterialBindings.Id(template)&&m.IsNotShadow);foreach(var mesh in meshes.Where(m=>m.MaterialId==id&&m.IsNotShadow)){mesh.IsOpaque=draw.IsOpaque;mesh.IsTransparent=draw.IsTransparent;mesh.IsDecal=draw.IsDecal;mesh.IsAlphaToCoverage=draw.IsAlphaToCoverage;mesh.BucketOrder=draw.BucketOrder;}}
  rows.Add(new{id,source=sh,target=Shader(copy),sourceBaseColour=color.HasValue?new[]{color.Value.X,color.Value.Y,color.Value.Z,color.Value.W}:null,reason});
 }
 MaterialBindings.Validate(b);Directory.CreateDirectory(output);var dest=Path.Combine(output,"wheel.modelbin");using(var f=File.Create(dest))b.SerializeConverted(f);var check=Read(dest);MaterialBindings.Validate(check);if(NativeWindowRecovery.Geometry(check)!=geometry||Motion(check)!=motion||check.Blobs.OfType<MeshBlob>().Count()!=sm.Length)throw new InvalidDataException("Wheel geometry/morph readback changed");
 File.WriteAllText(Path.Combine(output,"wheel-finish-report.json"),JsonSerializer.Serialize(new{status="STAGED_COMPLETE_WHEEL_RUNTIME_UNPROVEN",draws=sm.Length,geometryUnchanged=true,morphBuffersUnchanged=true,sourceNormalSamples=normalSnapshot.Samples.Count,maximumSourceNormalComponentError=maxNormalError,sourceNormalTolerance=.001f,materials=rows,limitations="Native finish approximation; no exact source multilayer shading or verified runtime blur/visibility"},new JsonSerializerOptions{WriteIndented=true}));
}
}
