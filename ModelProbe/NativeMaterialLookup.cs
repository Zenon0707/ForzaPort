// Deterministic native recipe discovery. Basename similarity alone never selects an ambiguous recipe.
public static class NativeMaterialLookup {
 static string Norm(string s)=>s.Replace('\\','/').ToLowerInvariant();
 public static string Find(IEnumerable<string> entries,string name){
  var matches=entries.Where(e=>Norm(e).Split('/').Last()==Norm(name).Split('/').Last()&&!Norm(e).StartsWith("r&d")).ToArray();
  var preferred=matches.Where(e=>Norm(e).StartsWith("basematerials/")).ToArray();
  if(preferred.Length==1)return preferred[0];
  return matches.Length==1?matches[0]:null;
 }
 public static void Test(){
  if(Find(new[]{"interior/Foo.materialbin","basematerials/foo.materialbin"},"FOO.materialbin")!="basematerials/foo.materialbin")throw new Exception("Native base precedence");
  if(Find(new[]{"interior/foo.materialbin","exterior/foo.materialbin"},"foo.materialbin")!=null)throw new Exception("Ambiguous recipe accepted");
  if(Find(new[]{"r&d_donotuse/foo.materialbin"},"foo.materialbin")!=null)throw new Exception("Research recipe accepted");
  if(Find(new[]{"interior/bar.materialbin"},"bar.materialbin")!="interior/bar.materialbin")throw new Exception("Unique recipe missed");
  Console.WriteLine("PASS: native base preference, unique lookup, ambiguity rejection and research exclusion");
 }
}
