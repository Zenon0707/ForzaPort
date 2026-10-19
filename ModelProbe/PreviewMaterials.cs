using System.Text.Json;
using System.Numerics;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;

// Preview mappings are approximations, separate from the strict material translator.
// Unsupported source parameters always remain visible in the build report.
public static class PreviewMaterials
{
    public record Rule(string SourceContains,string Target,string Reason);
    public record Profile(Rule[] Rules);
    public static Rule[] Load()
    {
        var path=Path.Combine(AppContext.BaseDirectory,"profiles","preview-materials.json");
        return JsonSerializer.Deserialize<Profile>(File.ReadAllText(path),new JsonSerializerOptions{PropertyNameCaseInsensitive=true})!.Rules;
    }
    public static (string target,string status,string reason) Choose(string shader,Rule[] rules)
    {
        var normalized=shader.Replace('/','\\').ToLowerInvariant();
        foreach(var rule in rules)if(normalized.Contains(rule.SourceContains.ToLowerInvariant()))return(rule.Target,"approximation",rule.Reason);
        return("plastic","unsupported_fallback","No explicit shader rule; neutral native plastic preview only");
    }
    public static (string target,string status,string reason) Choose(MaterialBlob source,Rule[] rules){
        string shader=source.Bundle!.Blobs.OfType<MaterialResourceBlob>().Single().Path.Replace('/','\\');
        bool tagged=source.Metadatas.OfType<NameMetadata>().Any(n=>n.Name.TrimEnd('\0').StartsWith("plastic_",StringComparison.OrdinalIgnoreCase));
        var color=source.Bundle.Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters).SingleOrDefault(p=>p.NameHash==0x53A946B6)?.Value;
        if(shader.EndsWith(@"\anodizedmetal.materialbin",StringComparison.OrdinalIgnoreCase)&&tagged&&color is Vector4 c&&c.X>=0&&c.Y>=0&&c.Z>=0&&Math.Max(c.X,Math.Max(c.Y,c.Z))<.15f)
            return("plastic","approximation","Explicit dark plastic-labelled anodized trim uses native charcoal plastic, not generic reflective steel; no carbon-weave claim");
        return Choose(shader,rules);
    }
    public static void Test(){
        var source=new MaterialBlob{Bundle=new Bundle()};source.Metadatas.Add(new NameMetadata{Name="plastic_smooth"});source.Bundle.Blobs.Add(new MaterialResourceBlob{Path=@"game:\materials\metal\anodizedmetal.materialbin"});
        var parameters=new MaterialShaderParameterBlob();var color=new ShaderParameter{NameHash=0x53A946B6,Type=ShaderParameterType.Color,Value=new Vector4(.05f,.05f,.05f,1)};parameters.Parameters.Add(color);source.Bundle.Blobs.Add(parameters);
        var rules=new[]{new Rule(@"\metal\","metal","generic metal")};if(Choose(source,rules).target!="plastic")throw new Exception("Dark trim role");color.Value=Vector4.One;if(Choose(source,rules).target!="metal")throw new Exception("Bright metal changed");
        Console.WriteLine("PASS: explicit dark plastic trim and bright metal isolation");
    }
}
