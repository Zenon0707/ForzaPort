using System.IO.Compression;
namespace ForzaTechStudio.Services;
// Headless adapters: no game index and no UI. Asset ZIP reads support standard ZIP only.
public enum ForzaGameTarget { FH2, FM5, FM6, FH3, FM7, FH4, FH5, FM2023, FH6 }
public class ConversionResult
{
    public string OutputPath { get; set; }
    public bool Success { get; set; }
    public List<string> Log { get; } = [];
    public List<string> Warnings { get; } = [];
    public List<string> Errors { get; } = [];
}
public static class ConversionService
{
    public static string GetGameSettingsId(ForzaGameTarget target) => target.ToString();
}
public static class GameAssetDatabaseService
{
    public static bool DatabaseExists(string id) => false;
    public static string LookupByPath(string id, string path) => throw new NotSupportedException("No game asset index in headless probe");
    public static string LookupFile(string id, string name) => throw new NotSupportedException("No game asset index in headless probe");
}
public sealed class CustomZipFile : IDisposable
{
    private readonly ZipArchive archive;
    public record Entry(string Name, ZipArchiveEntry Native);
    public CustomZipFile(string path) { archive = ZipFile.OpenRead(path); }
    public IEnumerable<Entry> GetEntries() => archive.Entries.Select(e => new Entry(e.FullName, e));
    public byte[] ExtractToMemory(Entry entry)
    {
        using var output = new MemoryStream();
        using var input = entry.Native.Open();
        input.CopyTo(output);
        return output.ToArray();
    }
    public void Dispose() => archive.Dispose();
}
