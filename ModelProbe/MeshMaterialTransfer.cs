using System.IO.Compression;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
public static class MeshMaterialTransfer {
 public static int Restore(IReadOnlyList<MeshBlob> source,Bundle target){
  var draws=target.Blobs.OfType<MeshBlob>().ToArray();if(draws.Length!=source.Count)throw new InvalidDataException("Source/target draw count differs");var ids=target.Blobs.OfType<MaterialBlob>().Select(MaterialBindings.Id).ToHashSet();int changed=0;
  for(int i=0;i<draws.Length;i++){
   var s=source[i];var d=draws[i];if(s.IndexCount!=d.IndexCount)throw new InvalidDataException("Draw index counts differ");if(s.MaterialGroups.Count>1)throw new InvalidDataException("Multiple source material groups require an explicit policy");
   short id=s.MaterialId;if(id<0&&s.IsNotShadow)throw new InvalidDataException("Source colour draw has no material");if(id>=0&&!ids.Contains(id))throw new InvalidDataException("Source material absent from target table");
   if(d.MaterialId!=id)changed++;d.MaterialId=id;d.MaterialIds=new short[]{-1,id,-1,-1};d.MaterialGroups=new(){new short[]{id}};
  }
  MaterialBindings.Validate(target);return changed;
 }
 public static void Test(){
  var template=new MaterialBlob{Tag=Bundle.TAG_BLOB_MaterialInstance,VersionMajor=1,Bundle=new Bundle{VersionMajor=1}};template.Metadatas.Add(new ForzaTools.Bundles.Metadata.IdentifierMetadata{Tag=BundleMetadata.TAG_METADATA_Identifier,Id=0});var b=new Bundle();b.Blobs.Add(MaterialBindings.CloneWithId(template,0));b.Blobs.Add(MaterialBindings.CloneWithId(template,1));b.Blobs.Add(new MeshBlob{IndexCount=3,MaterialId=0,IsNotShadow=true});b.Blobs.Add(new MeshBlob{IndexCount=6,MaterialId=0,IsNotShadow=true});
  var source=new[]{new MeshBlob{IndexCount=3,MaterialId=1,IsNotShadow=true},new MeshBlob{IndexCount=6,MaterialId=0,IsNotShadow=true}};
  if(Restore(source,b)!=1||b.Blobs.OfType<MeshBlob>().First().MaterialId!=1)throw new Exception("Lost source material assignment");source[1].IndexCount=9;bool refused=false;try{Restore(source,b);}catch(InvalidDataException){refused=true;}if(!refused)throw new Exception("Draw mismatch accepted");Console.WriteLine("PASS: source material IDs restored and draw mismatch rejected");
 }
 public static void Stage(string sourceZip,string own,string output){
  if(Directory.Exists(output))throw new IOException("Fresh material-slot output required");using var source=ZipFile.OpenRead(sourceZip);var rows=new List<object>();
  foreach(var file in Directory.GetFiles(own,"*.modelbin",SearchOption.AllDirectories)){
   string rel=Path.GetRelativePath(own,file).Replace('\\','/');int marker=rel.IndexOf("source_shell/",StringComparison.OrdinalIgnoreCase);if(marker<0)continue;string sourcePath=rel[(marker+13)..];var entry=source.Entries.SingleOrDefault(e=>e.FullName.Equals(sourcePath,StringComparison.OrdinalIgnoreCase));if(entry==null)continue;
   var original=VisualRefinement.Entry(source,entry.FullName);var draws=original.Blobs.OfType<MeshBlob>().ToArray();Bundle b;using(var f=File.OpenRead(file))b=VisualRefinement.Read(f);
   if(rel.StartsWith("cockpit_detail/",StringComparison.OrdinalIgnoreCase)){int bit=CockpitLod.DetailBit(draws.Where(d=>d.IsNotShadow).Select(d=>d.LODFlags));draws=draws.Where(d=>(d.LODFlags&bit)!=0).ToArray();}
   byte[] Geometry(Bundle value){var wrapper=new Bundle{VersionMajor=1};wrapper.Blobs.AddRange(value.Blobs.Where(v=>v is not MeshBlob));using var ms=new MemoryStream();wrapper.SerializeConverted(ms);return ms.ToArray();}
   var before=Geometry(b);int changed=Restore(draws,b);if(changed==0)continue;var dest=Path.Combine(output,rel);Directory.CreateDirectory(Path.GetDirectoryName(dest)!);using(var f=File.Create(dest))b.SerializeConverted(f);
   Bundle check;using(var f=File.OpenRead(dest))check=VisualRefinement.Read(f);if(!before.SequenceEqual(Geometry(check)))throw new InvalidDataException("Material-slot repair changed geometry or material table");if(!check.Blobs.OfType<MeshBlob>().Select(d=>d.MaterialId).SequenceEqual(draws.Select(d=>d.MaterialId)))throw new InvalidDataException("Material slots changed during serialization");
   rows.Add(new{model=rel,changedDraws=changed,inputSHA256=Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(File.ReadAllBytes(file))).ToLowerInvariant(),geometryAndMaterialTableExact=true});
  }
  Directory.CreateDirectory(output);File.WriteAllText(Path.Combine(output,"slot-report.json"),JsonSerializer.Serialize(rows,new JsonSerializerOptions{WriteIndented=true}));
 }
}
