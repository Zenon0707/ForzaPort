using System.IO.Compression;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;

public static class Fh5MaterialRepair {
 public static void Stage(string installed,string candidateRoot,string output){
 if(Directory.Exists(output))throw new IOException("Fresh material repair output required");

 var rows=new List<object>();
 foreach(var path in Directory.GetFiles(candidateRoot,"*.modelbin",SearchOption.AllDirectories)){
  var rel=Path.GetRelativePath(candidateRoot,path);if(!rel.Replace('\\','/').Contains("/interior/",StringComparison.OrdinalIgnoreCase))continue;
  string baseline=Path.Combine(installed,rel);if(!File.Exists(baseline))throw new InvalidDataException("Installed material model missing");
  Bundle before,candidate;using(var f=File.OpenRead(baseline))before=VisualRefinement.Read(f);using(var f=File.OpenRead(path))candidate=VisualRefinement.Read(f);
  var edits=new List<object>();
  foreach(var m in candidate.Blobs.OfType<MaterialBlob>()){
   string sh=m.Bundle!.Blobs.OfType<MaterialResourceBlob>().Single().Path.ToLowerInvariant();
   // Restrict this test to passive cabin finishes. Gauge/controller/glass/light recipes stay installed.
   if(!(sh.Contains("leather")||sh.Contains("fabric")||sh.Contains("plastic")||sh.Contains("screw")||sh.Contains("int_symbols_emissive")||sh.Contains("interior_lod1")))continue;
   short id=MaterialBindings.Id(m);int at=before.Blobs.FindIndex(b=>b is MaterialBlob x&&MaterialBindings.Id(x)==id);if(at<0)throw new InvalidDataException("Material identity mismatch");
   var old=(MaterialBlob)before.Blobs[at];string oldShader=old.Bundle!.Blobs.OfType<MaterialResourceBlob>().Single().Path;
   var replacement=MaterialBindings.CloneWithId(m,id);
   var oldName=old.Metadatas.OfType<NameMetadata>().SingleOrDefault();var newName=replacement.Metadatas.OfType<NameMetadata>().SingleOrDefault();if(oldName!=null&&newName!=null)newName.Name=oldName.Name;
   byte[] Material(MaterialBlob value){var w=new Bundle{VersionMajor=1};w.Blobs.Add(value);using var stream=new MemoryStream();w.SerializeConverted(stream);return stream.ToArray();}
   if(Material(old).SequenceEqual(Material(replacement)))continue;
   before.Blobs[at]=replacement;edits.Add(new{id,oldShader,target=sh});
  }
  if(edits.Count==0)continue;
  MaterialBindings.Validate(before);string dest=Path.Combine(output,rel);Directory.CreateDirectory(Path.GetDirectoryName(dest)!);using(var f=File.Create(dest))before.SerializeConverted(f);
  Bundle check;using(var f=File.OpenRead(dest))check=VisualRefinement.Read(f);
  byte[] Other(Bundle b){var w=new Bundle{VersionMajor=1};w.Blobs.AddRange(b.Blobs.Where(v=>v is not MaterialBlob));using var stream=new MemoryStream();w.SerializeConverted(stream);return stream.ToArray();}
  Bundle original;using(var f=File.OpenRead(baseline))original=VisualRefinement.Read(f);if(!Other(original).SequenceEqual(Other(check)))throw new InvalidDataException("Nonmaterial blob changed");
  rows.Add(new{model=rel.Replace('\\','/'),inputSHA256=Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(File.ReadAllBytes(baseline))).ToLowerInvariant(),edits,nonmaterialBlobsExact=true});
 }
 Directory.CreateDirectory(output);File.WriteAllText(Path.Combine(output,"material-delta.json"),JsonSerializer.Serialize(rows,new JsonSerializerOptions{WriteIndented=true}));return;

 }
}
