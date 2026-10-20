using System.Text.Json;
using ForzaTools.CarScene;
public static class VisualChoicePruning {
 public static void Stage(string input,string planPath,string output){
 if(File.Exists(output))throw new IOException("Fresh output required");

 using var plan=JsonDocument.Parse(File.ReadAllText(planPath));var c=new CarbinFile();using(var f=File.OpenRead(input))c.Load(f);
 var aliases=new Dictionary<string,string>{{"FrontBumper","CarBodyFrontBumper"},{"RearBumper","CarBodyRearBumper"},{"Hood","CarBodyHood"},{"SideSkirts","CarBodySideSkirt"},{"RearWing","RearWing"}};
 int removed=0;foreach(var part in c.Scene.UpgradableParts){if(!aliases.TryGetValue(part.Type.ToString(),out var table))continue;table="List_Upgrade"+table;
 var ids=plan.RootElement.GetProperty("choices").EnumerateArray().Where(r=>r.GetProperty("table").GetString()==table&&r.GetProperty("action").GetString()=="withhold-unconverted-donor-choice").Select(r=>r.GetProperty("targetPart").GetInt32()).ToHashSet();
 if(part.Upgrades.Any(u=>u.IsStock&&ids.Contains(u.Id)))throw new InvalidDataException("Cannot remove stock branch");
 removed+=part.Upgrades.RemoveAll(u=>ids.Contains(u.Id));foreach(var shared in part.SharedModels)shared.UpgradeIds.RemoveAll(i=>ids.Contains(i));part.SharedModels.RemoveAll(s=>s.UpgradeIds.Count==0);
 }
 using(var f=File.Create(output))c.Save(f);var check=new CarbinFile();using(var f=File.OpenRead(output))check.Load(f);if(check.Scene.Ordinal!=c.Scene.Ordinal)throw new InvalidDataException("Scene identity changed");Console.WriteLine("Removed conditional branches: "+removed);

 }
}
