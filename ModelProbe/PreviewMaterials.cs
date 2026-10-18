using System.Text.Json;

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
}
