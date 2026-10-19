using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;
using ForzaTools.CarScene;
public static class BodyPaintPolicy {
 public static bool Secondary(MaterialBlob m)=>m.Metadatas.OfType<NameMetadata>().Any(n=>System.Text.RegularExpressions.Regex.IsMatch(n.Name.TrimEnd('\0'),@"^carpaint(?:[_ ]?(?:secondary|2))$",System.Text.RegularExpressions.RegexOptions.IgnoreCase));
 public static bool Paint(MaterialBlob m)=>m.Bundle?.Blobs.OfType<MaterialResourceBlob>().Any(r=>r.Path.Replace('/','\\').EndsWith(@"\carpaint.materialbin",StringComparison.OrdinalIgnoreCase))==true;
 public static List<MaterialIndexEntry> Bindings(Bundle b)=>b.Blobs.OfType<MaterialBlob>().Where(Paint).Select(m=>m.Metadatas.OfType<NameMetadata>().Single().Name.TrimEnd('\0')).Distinct(StringComparer.OrdinalIgnoreCase).Select(n=>new MaterialIndexEntry{Key=n,Value=1}).ToList();
 public static void Test(){
  foreach(short id in new short[]{0,1,10}){
   var m=new MaterialBlob{Bundle=new Bundle()};m.Metadatas.Add(new IdentifierMetadata{Tag=BundleMetadata.TAG_METADATA_Identifier,Id=(uint)id});m.Metadatas.Add(new NameMetadata{Tag=BundleMetadata.TAG_METADATA_Name,Name="carpaint"});m.Bundle.Blobs.Add(new MaterialResourceBlob{Path=@"game:\media\cars\_library\materials\basematerials\carpaint.materialbin"});var b=new Bundle();b.Blobs.Add(m);if(Bindings(b).Single().Value!=1)throw new Exception("Material ID leaked into paint group");
  }
  var secondary=new MaterialBlob();secondary.Metadatas.Add(new NameMetadata{Name="carPaint_secondary"});if(!Secondary(secondary))throw new Exception("Secondary name missed");secondary.Metadatas.OfType<NameMetadata>().Single().Name="glass_window";if(Secondary(secondary))throw new Exception("Window relabelled as paint");
  Console.WriteLine("PASS: paint group remains 1 for material IDs 0, 1 and 10");
 }
}
