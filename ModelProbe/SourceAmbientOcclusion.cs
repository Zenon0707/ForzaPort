using System.IO.Compression;
using System.Security.Cryptography;
using System.Text.Json;
using ForzaTools.CarScene;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;

// Stage only: Python converts every planned alpha texture before publishing this scene.
public static class SourceAmbientOcclusion {
 static string Norm(string p)=>p.Replace('\\','/').ToLowerInvariant();
 static IEnumerable<CarRenderModel> Models(CarbinFile c)=>c.Scene.NonUpgradableParts.SelectMany(p=>p.Part.Models).Concat(c.Scene.UpgradableParts.SelectMany(p=>p.Upgrades.SelectMany(u=>u.Models).Concat(p.SharedModels.Select(s=>s.Model))));
 static string Relative(string p){var parts=Norm(p).Split('/');if(parts.Length<6||parts[0]!="game:"||parts[1]!="media"||parts[2]!="cars"||parts.Skip(4).Any(x=>x==".."||x.Contains(':')))throw new InvalidDataException("Unsafe AO resource path");return string.Join('/',parts.Skip(4));}
 public static void Stage(string sourceZip,string own,string output)=>StageCore(sourceZip,own,output,Export);
 static void StageCore(string sourceZip,string own,string output,Action<ZipArchive,string,string> export){
  if(Directory.Exists(output))throw new IOException("Fresh AO output required");Directory.CreateDirectory(output);
  using var z=ZipFile.OpenRead(sourceZip);var src=new CarbinFile();using(var s=z.Entries.Single(e=>e.FullName.EndsWith(".carbin",StringComparison.OrdinalIgnoreCase)).Open()){using var m=new MemoryStream();s.CopyTo(m);m.Position=0;src.Load(m);}
  string sceneFile=Directory.GetFiles(own,"*.carbin").Single();var dst=new CarbinFile();using(var f=File.OpenRead(sceneFile))dst.Load(f);
  var sources=Models(src).GroupBy(m=>Relative(m.Path)).ToDictionary(g=>g.Key,g=>g.ToArray());var jobs=new Dictionary<string,object>();var bound=new List<object>();var skipped=new List<object>();
  foreach(var model in Models(dst)){
   string p=Norm(model.Path);string marker=p.Contains("/source_shell/")?"/source_shell/":p.Contains("/source_upgrades/")?"/source_upgrades/":null;if(marker==null)continue;
   string rel=p[(p.IndexOf(marker,StringComparison.Ordinal)+marker.Length)..];
   if(!sources.TryGetValue(rel,out var matches)){skipped.Add(new{model=model.Path,reason="No exact source scene model"});continue;}
   var maps=matches.SelectMany(m=>m.AOMapInfos).ToArray();var paths=maps.Select(m=>Norm(m.Path)).Distinct().ToArray();
   if(paths.Length!=1||maps.Any(m=>!m.IsDefault)){skipped.Add(new{model=model.Path,reason="Conditional or ambiguous AO selection requires a dedicated selection adapter"});continue;}
   string texture=paths[0];string prefix="game:/media/cars/"+src.Scene.MediaName.ToLowerInvariant()+"/";
   if(!texture.StartsWith(prefix,StringComparison.Ordinal)){skipped.Add(new{model=model.Path,reason="External/shared AO texture unavailable in source car archive",texture});continue;}
   string entry=Relative(texture);var found=z.Entries.Where(e=>Norm(e.FullName)==entry).ToArray();
   if(found.Length!=1){skipped.Add(new{model=model.Path,reason="Missing or ambiguous source AO texture",texture});continue;}
   string key=Convert.ToHexString(SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(texture))).ToLowerInvariant();string target="textures/forzaport_ao/"+key+".swatchbin";
   if(!jobs.ContainsKey(key)){
    string dds=Path.Combine(output,key+".dds");try{export(z,found[0].FullName,dds);}catch(NotSupportedException error){skipped.Add(new{model=model.Path,reason=error.Message,texture});continue;}jobs.Add(key,new{input=dds,target,source=texture});
   }
   string targetPath=@"game:\media\cars\"+dst.Scene.MediaName.ToLowerInvariant()+"\\"+target.Replace('/','\\');
   model.AOMapInfos.Clear();model.AOMapInfos.Add(new AOMapInfo{Version=1,Path=targetPath,PartType=(CCarParts)uint.MaxValue,PartId=-1,IsDefault=true});model.AOSwatchPath="";
   bound.Add(new{model=model.Path,texture=targetPath});
  }
  string result=Path.Combine(output,Path.GetFileName(sceneFile));using(var f=File.Create(result))dst.Save(f);
  var check=new CarbinFile();using(var f=File.OpenRead(result))check.Load(f);
  var expected=Models(dst).SelectMany(m=>m.AOMapInfos.Select(a=>m.Path+"|"+a.Path)).ToArray();if(!expected.SequenceEqual(Models(check).SelectMany(m=>m.AOMapInfos.Select(a=>m.Path+"|"+a.Path))))throw new InvalidDataException("AO bindings changed on serialization");
  File.WriteAllText(Path.Combine(output,"plan.json"),JsonSerializer.Serialize(new{scene=result,textures=jobs.Values,bindings=bound,unsupported=skipped},new JsonSerializerOptions{WriteIndented=true}));
 }
 public static void Test(){
  string root=Path.Combine(Path.GetTempPath(),"forzaport-ao-test-"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(root);
  try{
   CarRenderModel Model(string path,string ao)=>new CarRenderModel{Version=15,Path=path,BoneName="<root>",AOMapInfos=new(){new AOMapInfo{Version=1,Path=ao,PartType=(CCarParts)uint.MaxValue,PartId=-1,IsDefault=true}}};
   CarbinFile Scene(string media)=>new CarbinFile{Scene=new Scene{Version=5,Series=GameSeries.Horizon,MediaName=media,SkeletonPath=""}};
   var src=Scene("SOURCE");src.Scene.UpgradableParts.Add(new UpgradablePart{Version=2,Type=CCarParts.FrontBumper,Upgrades=new(){new Upgrade{Version=2,Id=12,CarBodyId=25,IsStock=true,ParentIsStock=true,Models=new(){Model("game:/media/cars/SOURCE/scene/front.modelbin","game:/media/cars/SOURCE/textures/front.swatchbin")}}}});
   string zip=Path.Combine(root,"source.zip");using(var z=ZipFile.Open(zip,ZipArchiveMode.Create)){using(var f=z.CreateEntry("SOURCE.carbin").Open())src.Save(f);using(var f=z.CreateEntry("textures/front.swatchbin").Open())f.WriteByte(0);}
   string own=Path.Combine(root,"own");Directory.CreateDirectory(own);var dst=Scene("TARGET");dst.Scene.UpgradableParts.Add(new UpgradablePart{Version=2,Type=CCarParts.FrontBumper,Upgrades=new(){new Upgrade{Version=2,Id=99,CarBodyId=88,IsStock=true,ParentIsStock=false,Models=new(){Model("game:/media/cars/TARGET/source_upgrades/scene/front.modelbin","")}}}});using(var f=File.Create(Path.Combine(own,"TARGET.carbin")))dst.Save(f);
   string output=Path.Combine(root,"out");StageCore(zip,own,output,(z,e,p)=>File.WriteAllText(p,"synthetic export"));var check=new CarbinFile();using(var f=File.OpenRead(Path.Combine(output,"TARGET.carbin")))check.Load(f);var u=check.Scene.UpgradableParts.Single().Upgrades.Single();if(u.Id!=99||u.CarBodyId!=88||u.ParentIsStock||!u.Models.Single().AOMapInfos.Single().Path.Contains("forzaport_ao"))throw new Exception("AO staging changed kit selection or lost binding");
   using var plan=JsonDocument.Parse(File.ReadAllText(Path.Combine(output,"plan.json")));if(plan.RootElement.GetProperty("textures").GetArrayLength()!=1||plan.RootElement.GetProperty("unsupported").GetArrayLength()!=0)throw new Exception("AO source model association failed");
   string unsupported=Path.Combine(root,"unsupported");StageCore(zip,own,unsupported,(z,e,p)=>throw new NotSupportedException("Fixture unsupported encoding"));using(var no=JsonDocument.Parse(File.ReadAllText(Path.Combine(unsupported,"plan.json")))){if(no.RootElement.GetProperty("textures").GetArrayLength()!=0||no.RootElement.GetProperty("unsupported").GetArrayLength()!=1)throw new Exception("Unsupported AO was silently bound");}
   bool corruptRefused=false;try{StageCore(zip,own,Path.Combine(root,"corrupt"),(z,e,p)=>throw new InvalidDataException("Fixture corrupt mip"));}catch(InvalidDataException){corruptRefused=true;}if(!corruptRefused)throw new Exception("Corrupt AO accepted as fallback");
   string rebase=Path.Combine(root,"map.json"),rebased=Path.Combine(root,"rebased.carbin");File.WriteAllText(rebase,"{\"donorMedia\":\"TARGET\",\"newMedia\":\"RECIPIENT\",\"carId\":123,\"partIds\":{\"List_UpgradeCarBodyFrontBumper\":{\"99\":199}},\"bodyOwners\":{\"88\":188}}");NativeSceneClone.Build(Path.Combine(output,"TARGET.carbin"),rebase,rebased);var recipient=new CarbinFile();using(var f=File.OpenRead(rebased))recipient.Load(f);if(!Models(recipient).Single().AOMapInfos.Single().Path.Contains("RECIPIENT",StringComparison.OrdinalIgnoreCase))throw new Exception("Recipient AO namespace not rebased");
  }finally{Directory.Delete(root,true);}
  Console.WriteLine("PASS: synthetic AO scene association, kit IDs/owners preserved, native serialization roundtrip; texture export separately tested");
 }
 static void Export(ZipArchive z,string entry,string output){
  var b=VisualRefinement.Entry(z,entry);var t=b.Blobs.OfType<TextureContentBlob>().Single();var h=t.Metadatas.OfType<TextureContentHeaderMetadata>().Single();h.ParseWithBlobVersion(t.VersionMajor,t.VersionMinor);var p=h.PCHeader??throw new InvalidDataException("PC AO texture required");
  if(p.Transcoding!=0||p.Slices.Count!=1)throw new NotSupportedException("AO adapter requires single-slice non-transcoded source data");int encoding=(int)p.Slices[0].Encoding;if(encoding!=9&&encoding!=3&&encoding!=19)throw new NotSupportedException("Unsupported AO encoding: "+p.Slices[0].Encoding);uint format=encoding==9?98u:encoding==3?80u:61u;
  var mips=p.Slices[0].Mips;if(mips.Count!=p.NumMips)throw new InvalidDataException("AO mip inventory differs");
  using var f=File.Create(output);using var w=new BinaryWriter(f);w.Write(0x20534444u);w.Write(124u);w.Write(0xA1007u);w.Write(p.Height);w.Write(p.Width);w.Write(encoding==19?p.Width:((p.Width+3)/4)*((p.Height+3)/4)*(encoding==9?16u:8u));w.Write(0u);w.Write((uint)p.NumMips);for(int i=0;i<11;i++)w.Write(0u);w.Write(32u);w.Write(4u);w.Write(0x30315844u);for(int i=0;i<5;i++)w.Write(0u);w.Write(p.NumMips>1?0x401008u:0x1000u);for(int i=0;i<4;i++)w.Write(0u);w.Write(format);w.Write(3u);w.Write(0u);w.Write(1u);w.Write(0u);
  for(int i=0;i<mips.Count;i++){int width=Math.Max(1,(int)p.Width>>i),height=Math.Max(1,(int)p.Height>>i);int size=encoding==19?checked(width*height):checked(((width+3)/4)*((height+3)/4)*(encoding==9?16:8));var mip=mips[i];if(mip.BlobSize<size||(ulong)mip.BlobOffset+(uint)size>(ulong)t.Data.Length)throw new InvalidDataException("AO mip bounds");w.Write(t.Data,(int)mip.BlobOffset,size);}
 }
}
