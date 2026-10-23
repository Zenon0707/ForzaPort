using System.IO.Compression;
using System.Text.Json;
using System.Xml.Linq;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;
using ForzaTools.CarScene;
public static class DigitalGaugePass {
 static string Norm(string p)=>p.Replace('\\','/').ToLowerInvariant();
 static string Shader(MaterialBlob m)=>m.Bundle?.Blobs.OfType<MaterialResourceBlob>().SingleOrDefault()?.Path??"";
 static IEnumerable<CarRenderModel> Models(CarbinFile c)=>c.Scene.NonUpgradableParts.SelectMany(p=>p.Part.Models).Concat(c.Scene.UpgradableParts.SelectMany(p=>p.Upgrades.SelectMany(u=>u.Models).Concat(p.SharedModels.Select(s=>s.Model))));
 public static bool SourceScreen(string shader)=>Norm(shader).EndsWith("/specialcase/digitalscreen.materialbin");
 public static bool Layout(string xml){var d=XDocument.Parse(xml);return d.Descendants().Count(e=>e.Name.LocalName=="DigitalGaugeConfig")==1;}
 public static void Stage(string sourceZip,string nativeZip,string own,string output){
  if(Directory.Exists(output))throw new IOException("Fresh digital gauge stage required");Directory.CreateDirectory(output);using var source=ZipFile.OpenRead(sourceZip);using var native=ZipFile.OpenRead(nativeZip);
  var rows=new List<object>();var unsupported=new List<object>();var files=new List<string>();
  var layouts=native.Entries.Where(e=>Norm(e.FullName).StartsWith("ui/")&&Norm(e.FullName).EndsWith(".xaml")).ToArray();string sceneFile=Directory.GetFiles(own,"*.carbin").Single();var scene=new CarbinFile();using(var f=File.OpenRead(sceneFile))scene.Load(f);
  string layout=Path.Combine(own,"UI",scene.Scene.MediaName+".xaml");bool valid=layouts.Length==1&&File.Exists(layout)&&Layout(File.ReadAllText(layout));
  MaterialBlob template=null;MeshBlob policy=null;
  if(valid)foreach(var e in native.Entries.Where(e=>Norm(e.FullName).Contains("/interior/")&&Norm(e.FullName).EndsWith(".modelbin")).OrderBy(e=>e.FullName,StringComparer.Ordinal)){
   var b=VisualRefinement.Entry(native,e.FullName);foreach(var m in b.Blobs.OfType<MaterialBlob>().Where(m=>Norm(Shader(m)).EndsWith("/digitalgauge.materialbin"))){
    var draw=b.Blobs.OfType<MeshBlob>().FirstOrDefault(d=>d.MaterialId==MaterialBindings.Id(m)&&d.IsNotShadow);if(draw!=null){template=m;policy=draw;break;}
   }if(template!=null)break;
  }
  foreach(var group in Models(scene).Where(m=>Norm(m.Path).Contains("/source_shell/")&&Norm(m.Path).Contains("/interior/")).GroupBy(m=>Norm(m.Path))){
   string marker="/source_shell/";string relative=group.Key[(group.Key.IndexOf(marker,StringComparison.Ordinal)+marker.Length)..];if(relative.Split('/').Any(p=>p==".."||p.Contains(':')))throw new InvalidDataException("Unsafe digital model");
   var entry=source.Entries.SingleOrDefault(e=>Norm(e.FullName)==relative);if(entry==null)continue;var original=VisualRefinement.Entry(source,entry.FullName);var ids=original.Blobs.OfType<MaterialBlob>().Where(m=>SourceScreen(Shader(m))).Select(MaterialBindings.Id).ToArray();if(ids.Length==0)continue;
   if(template==null){unsupported.Add(new{model=relative,reason="Donor lacks a complete native digital material/layout; source screen retained as explicit approximation"});continue;}
   string rel="source_shell/"+relative;string current=Path.Combine(own,rel.Replace('/',Path.DirectorySeparatorChar));Bundle b;using(var f=File.OpenRead(current))b=VisualRefinement.Read(f);var changed=new List<short>();var before=Geometry(b);
   foreach(short id in ids){if(!b.Blobs.OfType<MeshBlob>().Any(d=>d.MaterialId==id))continue;int at=b.Blobs.FindIndex(v=>v is MaterialBlob m&&MaterialBindings.Id(m)==id);if(at<0)throw new InvalidDataException("Source digital material identity missing");b.Blobs[at]=MaterialBindings.CloneWithId(template,id);changed.Add(id);
    foreach(var mesh in b.Blobs.OfType<MeshBlob>().Where(d=>d.MaterialId==id&&d.IsNotShadow)){mesh.IsOpaque=policy.IsOpaque;mesh.IsTransparent=policy.IsTransparent;mesh.IsDecal=policy.IsDecal;mesh.IsAlphaToCoverage=policy.IsAlphaToCoverage;mesh.BucketOrder=policy.BucketOrder;}
   }
   if(changed.Count==0)continue;MaterialBindings.Validate(b);string dest=Path.Combine(output,"files",rel.Replace('/',Path.DirectorySeparatorChar));Directory.CreateDirectory(Path.GetDirectoryName(dest)!);using(var f=File.Create(dest))b.SerializeConverted(f);Bundle saved;using(var f=File.OpenRead(dest))saved=VisualRefinement.Read(f);MaterialBindings.Validate(saved);if(Geometry(saved)!=before)throw new InvalidDataException("Digital binding changed geometry or UV buffers");
   files.Add(rel);rows.Add(new{model=relative,materials=changed,nativeShader=Shader(template),nativeLayout="UI/"+scene.Scene.MediaName+".xaml",geometryAndUvsPreserved=true});
  }
  File.WriteAllText(Path.Combine(output,"report.json"),JsonSerializer.Serialize(new{status=rows.Count>0?"NATIVE_DIGITAL_LAYOUT_BOUND_RUNTIME_UNPROVEN":"NO_COMPATIBLE_NATIVE_DIGITAL_LAYOUT",bindings=rows,unsupported,files,limits=new[]{"Native donor XAML, telemetry bindings, artwork and units retained; source layout/design not translated","Source display geometry and UVs retained; aspect ratio, clipping and rendered telemetry need gameplay testing","No donor layout/material means explicit unsupported result; no generated static screen called telemetry"}},new JsonSerializerOptions{WriteIndented=true}));
 }
 static string Geometry(Bundle b)=>JsonSerializer.Serialize(b.Blobs.Where(v=>v is VertexBufferBlob||v is IndexBufferBlob).Select(v=>Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(v is VertexBufferBlob vb?vb.Header.GetRawData():((IndexBufferBlob)v).Header.GetRawData()))));
 public static void Test(){if(!SourceScreen(@"game:\media\cars\_library\materials\_fmnext\specialcase\digitalscreen.materialbin")||SourceScreen(@"game:\materials\glass.materialbin"))throw new Exception("Digital role detection");if(!Layout("<Page><DigitalGaugeConfig/></Page>")||Layout("<Page/>"))throw new Exception("Digital layout contract");Console.WriteLine("PASS: exact digital role and native XAML contract, no car identity rules");}
}
