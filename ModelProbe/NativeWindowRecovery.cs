using System.IO.Compression;
using System.Numerics;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;
using ForzaTools.Shared;
public static class NativeWindowRecovery {
internal static string SafeRelative(string value){var rel=value.Replace('\\','/');if(rel.StartsWith('/')||rel.Contains(':')||rel.Split('/').Contains(".."))throw new InvalidDataException("Unsafe source model path");return rel;}
static string Shader(MaterialBlob m)=>m.Bundle?.Blobs.OfType<MaterialResourceBlob>().FirstOrDefault()?.Path.Replace('/','\\').ToLowerInvariant()??"";
internal static string Geometry(Bundle b)=>string.Join("|",b.Blobs.Where(v=>v is VertexBufferBlob||v is IndexBufferBlob).Select(v=>{var w=new Bundle{VersionMajor=1};w.Blobs.Add(v);using var ms=new MemoryStream();w.SerializeConverted(ms);return Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(ms.ToArray()));}));
public static void Build(string sourceZip,string nativeZip,string root,string output){
 if(Directory.Exists(output))throw new IOException("Fresh output required");
 using var source=ZipFile.OpenRead(sourceZip);using var native=ZipFile.OpenRead(nativeZip);var rows=new List<object>();
 foreach(var entry in source.Entries.Where(e=>e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase)&&e.FullName.Contains("windows",StringComparison.OrdinalIgnoreCase))){
  var rel=SafeRelative(entry.FullName);var path=Path.Combine(root,rel);if(!File.Exists(path))continue;
  var original=VisualRefinement.Entry(source,entry.FullName);Bundle b;using(var f=File.OpenRead(path))b=VisualRefinement.Read(f);var geometry=Geometry(b);var changed=new List<object>();
  bool interior=rel.Contains("interiorwindows",StringComparison.OrdinalIgnoreCase);bool front=Path.GetFileName(rel).Equals(interior?"glassFInt_a.modelbin":"glassF_a.modelbin",StringComparison.OrdinalIgnoreCase);
  string wanted=front?(interior?"gls_windsheild_interior":"gls_windsheild"):(interior?"gls_window_interior":"gls_window");
  var matches=native.Entries.Where(e=>e.FullName.EndsWith("/"+Path.GetFileName(rel),StringComparison.OrdinalIgnoreCase)).ToArray();if(matches.Length!=1)throw new InvalidDataException("Native window model missing/ambiguous: "+rel);
  var nb=VisualRefinement.Entry(native,matches[0].FullName);var templates=nb.Blobs.OfType<MaterialBlob>().Where(m=>Shader(m).EndsWith("\\"+wanted+".materialbin")).ToArray();if(templates.Length!=1)throw new InvalidDataException("Native window role missing/ambiguous: "+wanted);
  var template=templates[0];var nativeDraw=nb.Blobs.OfType<MeshBlob>().First(m=>m.MaterialId==MaterialBindings.Id(template)&&m.IsNotShadow);
  foreach(var sm in original.Blobs.OfType<MaterialBlob>()){
   var shader=Shader(sm);if(!shader.Contains("\\glass\\glass_window_side.")&&!shader.Contains("\\glass\\glass_windshield."))continue;
   short id=MaterialBindings.Id(sm);int at=b.Blobs.FindIndex(v=>v is MaterialBlob mat&&MaterialBindings.Id(mat)==id);if(at<0)throw new InvalidDataException("Window material identity missing");
   var current=(MaterialBlob)b.Blobs[at];if(!Shader(current).EndsWith("\\gls_clear.materialbin"))throw new InvalidDataException("Expected generic-glass baseline");
   var replacement=MaterialBindings.CloneWithId(template,id);
   // Keep existing scene material-name associations while using native role parameters.
   replacement.Metadatas.OfType<NameMetadata>().Single().Name=current.Metadatas.OfType<NameMetadata>().Single().Name;b.Blobs[at]=replacement;
   foreach(var draw in b.Blobs.OfType<MeshBlob>().Where(m=>m.MaterialId==id&&m.IsNotShadow)){
    draw.IsOpaque=nativeDraw.IsOpaque;draw.IsTransparent=nativeDraw.IsTransparent;draw.IsDecal=nativeDraw.IsDecal;draw.IsAlphaToCoverage=nativeDraw.IsAlphaToCoverage;draw.BucketOrder=nativeDraw.BucketOrder;
   }
   changed.Add(new{material=id,nativeRole=wanted});
  }
  if(changed.Count==0)continue;MaterialBindings.Validate(b);if(Geometry(b)!=geometry)throw new InvalidDataException("Window geometry changed");
  var dest=Path.Combine(output,rel);Directory.CreateDirectory(Path.GetDirectoryName(dest)!);using(var f=File.Create(dest))b.SerializeConverted(f);
  Bundle check;using(var f=File.OpenRead(dest))check=VisualRefinement.Read(f);MaterialBindings.Validate(check);if(Geometry(check)!=geometry)throw new InvalidDataException("Window geometry readback differs");rows.Add(new{model=rel,changed,geometryBuffersUnchanged=true});
 }
 if(rows.Count==0)throw new InvalidDataException("No windows repaired");
 File.WriteAllText(Path.Combine(output,"native-window-report.json"),JsonSerializer.Serialize(new{status="STAGED_REQUIRES_SHADER_LAYOUT_AUDIT",models=rows,limitations="Native donor glass finish; source tint/defrost detail not translated. Run native shader-contract audit and apply required layout repairs before installation. In-game transparency and reflections require testing."},new JsonSerializerOptions{WriteIndented=true}));
}
}
