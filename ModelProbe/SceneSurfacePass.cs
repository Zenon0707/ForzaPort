using System.IO.Compression;
using System.Text.Json;
using ForzaTools.CarScene;

// FH2 and inspected FH6 scenes use the same explicit 0/1 participation fields.
// Unknown bitmasks are reported; they are never collapsed into a guessed boolean.
public static class SceneSurfacePass {
    static IEnumerable<CarRenderModel> Models(CarbinFile c)=>c.Scene.NonUpgradableParts.SelectMany(p=>p.Part.Models).Concat(c.Scene.UpgradableParts.SelectMany(p=>p.Upgrades.SelectMany(u=>u.Models).Concat(p.SharedModels.Select(s=>s.Model))));
    static string Norm(string p)=>p.Replace('\\','/').ToLowerInvariant();
    static string SourceKey(string path){
        var parts=Norm(path).Split('/');if(parts.Length<6||parts[0]!="game:"||parts[1]!="media"||parts[2]!="cars"||parts.Skip(4).Any(p=>p==".."||p.Contains(':')))throw new InvalidDataException("Unsafe source surface reference");return string.Join('/',parts.Skip(4));
    }
    public static object Apply(CarbinFile source,CarbinFile target){
        var src=Models(source).GroupBy(m=>SourceKey(m.Path)).ToDictionary(g=>g.Key,g=>g.ToArray());var rows=new List<object>();var unsupported=new List<object>();
        foreach(var model in Models(target)){
            var path=Norm(model.Path);var marker=path.Contains("/source_shell/")?"/source_shell/":path.Contains("/source_upgrades/")?"/source_upgrades/":null;if(marker==null)continue;
            string key=path[(path.IndexOf(marker,StringComparison.Ordinal)+marker.Length)..];
            if(!src.TryGetValue(key,out var candidates)){unsupported.Add(new{model=model.Path,reason="No exact source surface association"});continue;}
            var flags=candidates.Select(m=>(m.ReceivesDirt,m.ReceivesSplatter)).Distinct().ToArray();
            if(flags.Length!=1||flags[0].ReceivesDirt>1||model.Version<11){unsupported.Add(new{model=model.Path,reason="Ambiguous or unsupported source dirt participation mask/version"});continue;}
            uint before=model.ReceivesDirt;bool splatter=model.ReceivesSplatter;
            model.ReceivesDirt=flags[0].ReceivesDirt;model.ReceivesSplatter=flags[0].ReceivesSplatter;
            rows.Add(new{model=model.Path,beforeDirt=before,afterDirt=model.ReceivesDirt,beforeSplatter=splatter,afterSplatter=model.ReceivesSplatter});
        }
        return new{status="SOURCE_DIRT_PARTICIPATION_STAGED_RUNTIME_UNPROVEN",models=rows,unsupported,limitations=new[]{"Source 0/1 scene participation restored; native dirt shaders remain approximations.","Source UV channels are independently validated in the model conversion pass; in-game dirt accumulation and vinyl projection remain untested."}};
    }
    public static void Stage(string archive,string own,string output){
        if(Directory.Exists(output))throw new IOException("Fresh surface stage required");
        using var z=ZipFile.OpenRead(archive);var source=new CarbinFile();using(var f=z.Entries.Single(e=>e.FullName.EndsWith(".carbin",StringComparison.OrdinalIgnoreCase)).Open()){using var ms=new MemoryStream();f.CopyTo(ms);ms.Position=0;source.Load(ms);}
        string path=Directory.GetFiles(own,"*.carbin").Single();var target=new CarbinFile();using(var f=File.OpenRead(path))target.Load(f);
        var report=Apply(source,target);var expected=Models(target).Select(m=>(m.Path,m.ReceivesDirt,m.ReceivesSplatter)).ToArray();
        Directory.CreateDirectory(output);string result=Path.Combine(output,Path.GetFileName(path));using(var f=File.Create(result))target.Save(f);
        var check=new CarbinFile();using(var f=File.OpenRead(result))check.Load(f);
        if(check.Scene.Ordinal!=target.Scene.Ordinal||!expected.SequenceEqual(Models(check).Select(m=>(m.Path,m.ReceivesDirt,m.ReceivesSplatter))))throw new InvalidDataException("Surface flags/identity changed on serialization");
        File.WriteAllText(Path.Combine(output,"report.json"),JsonSerializer.Serialize(report,new JsonSerializerOptions{WriteIndented=true}));
    }
    public static void Test(){
        CarbinFile Make(string path,uint dirt,bool splatter){var c=new CarbinFile{Scene=new Scene{Version=5,Series=GameSeries.Horizon,MediaName="TEST",SkeletonPath=""}};c.Scene.UpgradableParts.Add(new UpgradablePart{Version=2,Type=CCarParts.FrontBumper,Upgrades=new(){new Upgrade{Version=2,Id=7,CarBodyId=8,IsStock=true,Models=new(){new CarRenderModel{Version=15,Path=path,BoneName="<root>",ReceivesDirt=dirt,ReceivesSplatter=splatter}}}}});return c;}
        var source=Make("game:/media/cars/SOURCE/scene/body.modelbin",1,true);var target=Make("game:/media/cars/TARGET/source_upgrades/scene/body.modelbin",0,false);Apply(source,target);if(Models(target).Single().ReceivesDirt!=1||!Models(target).Single().ReceivesSplatter||target.Scene.UpgradableParts.Single().Upgrades.Single().CarBodyId!=8)throw new Exception("Surface participation or kit owner lost");
        Models(source).Single().ReceivesDirt=0;Apply(source,target);if(Models(target).Single().ReceivesDirt!=0)throw new Exception("Source dirt exclusion lost");
        Models(source).Single().ReceivesDirt=32;Apply(source,target);if(Models(target).Single().ReceivesDirt!=0)throw new Exception("Unknown source mask guessed");
        Console.WriteLine("PASS: source dirt/splatter restored, explicit exclusions retained, unknown masks refused, kit owner preserved");
    }
}
