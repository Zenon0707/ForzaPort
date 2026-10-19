using System.IO.Compression;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.CarScene;
public static class ShellSurfacePass {
 public static void Run(string ownRoot,string sourceZip,string nativeZip,string output){
  if(Directory.Exists(output))throw new IOException("Fresh surface output required");Directory.CreateDirectory(output);
  using var source=ZipFile.OpenRead(sourceZip);using var native=ZipFile.OpenRead(nativeZip);
  var hood=native.Entries.Single(e=>e.FullName.Replace('\\','/').EndsWith("/hood/hood_a.modelbin",StringComparison.OrdinalIgnoreCase));var paint=VisualRefinement.Entry(native,hood.FullName).Blobs.OfType<MaterialBlob>().Single(BodyPaintPolicy.Paint);
  var sceneFile=Directory.GetFiles(ownRoot,"*.carbin",SearchOption.TopDirectoryOnly).Single();var scene=new CarbinFile();using(var f=File.OpenRead(sceneFile))scene.Load(f);
  var models=scene.Scene.NonUpgradableParts.SelectMany(p=>p.Part.Models).Concat(scene.Scene.UpgradableParts.SelectMany(p=>p.Upgrades.SelectMany(u=>u.Models))).Concat(scene.Scene.UpgradableParts.SelectMany(p=>p.SharedModels.Select(s=>s.Model))).ToArray();
  var rows=new List<object>();int bindings=0;
  foreach(var g in models.Where(m=>m.Path.Replace('\\','/').Contains("/source_shell/",StringComparison.OrdinalIgnoreCase)).GroupBy(m=>m.Path,StringComparer.OrdinalIgnoreCase)){
   string norm=g.Key.Replace('\\','/');string rel=norm[(norm.IndexOf("/source_shell/",StringComparison.OrdinalIgnoreCase)+14)..];var src=VisualRefinement.Entry(source,rel);string local=Path.Combine(ownRoot,"source_shell",rel.Replace('/',Path.DirectorySeparatorChar));Bundle b;using(var f=File.OpenRead(local))b=VisualRefinement.Read(f);
   string[] Geometry(Bundle x)=>x.Blobs.OfType<VertexBufferBlob>().Select(v=>Convert.ToHexString(v.Header.GetRawData())).Concat(x.Blobs.OfType<IndexBufferBlob>().Select(v=>Convert.ToHexString(v.Header.GetRawData()))).ToArray();var before=Geometry(b);var changed=new List<short>();
   foreach(var m in src.Blobs.OfType<MaterialBlob>().Where(BodyPaintPolicy.Secondary)){
    short id=MaterialBindings.Id(m);int at=b.Blobs.FindIndex(x=>x is MaterialBlob mat&&MaterialBindings.Id(mat)==id);if(at<0)throw new InvalidDataException("Secondary material missing");
    b.Blobs[at]=MaterialBindings.CloneWithId(paint,id);foreach(var draw in b.Blobs.OfType<MeshBlob>().Where(x=>x.MaterialId==id)){draw.IsOpaque=true;draw.IsTransparent=false;draw.IsDecal=false;draw.IsAlphaToCoverage=false;}changed.Add(id);
   }
   MaterialBindings.Validate(b);var entries=BodyPaintPolicy.Bindings(b);
   foreach(var model in g){model.MaterialIndexes.RemoveAll(i=>i.Key.StartsWith("carpaint",StringComparison.OrdinalIgnoreCase)||entries.Any(p=>p.Key.Equals(i.Key,StringComparison.OrdinalIgnoreCase)));model.MaterialIndexes.AddRange(entries.Select(e=>new MaterialIndexEntry{Key=e.Key,Value=e.Value}));bindings+=entries.Count;}
   if(changed.Count>0){var target=Path.Combine(output,"source_shell",rel.Replace('/',Path.DirectorySeparatorChar));Directory.CreateDirectory(Path.GetDirectoryName(target)!);using(var f=File.Create(target))b.SerializeConverted(f);using var checkFile=File.OpenRead(target);var check=VisualRefinement.Read(checkFile);MaterialBindings.Validate(check);if(!before.SequenceEqual(Geometry(check)))throw new InvalidDataException("Surface patch changed geometry");}
   rows.Add(new{model=rel,inputSHA256=Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(File.ReadAllBytes(local))).ToLowerInvariant(),secondarySlots=changed,paintBindings=entries.Select(e=>new{e.Key,e.Value})});
  }
  if(rows.Count==0)throw new InvalidDataException("No source shell models");string dest=Path.Combine(output,Path.GetFileName(sceneFile));using(var f=File.Create(dest))scene.Save(f);
  var read=new CarbinFile();using(var f=File.OpenRead(dest))read.Load(f);if(read.Scene.Ordinal!=scene.Scene.Ordinal)throw new InvalidDataException("Identity changed");
  File.WriteAllText(Path.Combine(output,"surface-report.json"),JsonSerializer.Serialize(new{status="STAGED_SURFACE_FIX_RUNTIME_UNVERIFIED",bindings,inputSceneSHA256=Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(File.ReadAllBytes(sceneFile))).ToLowerInvariant(),sourceSHA256=Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(File.ReadAllBytes(sourceZip))).ToLowerInvariant(),models=rows,policy="Native material name -> paint group 1; explicitly named source secondary paint uses primary native paint. Genuine windows not relabelled."},new JsonSerializerOptions{WriteIndented=true}));
 }
}
