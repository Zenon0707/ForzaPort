using System.IO.Compression;
using System.Numerics;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;
public static class FinishTintPass {
 public static MaterialBlob Colored(MaterialBlob template,ZipArchive library,Vector4 tint,short id){
  var result=MaterialBindings.CloneWithId(template,id);string entry="interiorengine/plastic_smooth_colored.materialbin";result.Bundle!.Blobs.OfType<MaterialResourceBlob>().Single().Path=@"game:\media\cars\_library\materials\"+entry.Replace('/','\\');
  var defaults=VisualRefinement.Entry(library,entry).Blobs.OfType<MaterialShaderParameterBlob>().Single();var wrapper=new Bundle{VersionMajor=1};wrapper.Blobs.Add(defaults);using var ms=new MemoryStream();wrapper.SerializeConverted(ms);ms.Position=0;
  result.Bundle.Blobs.RemoveAll(b=>b is MaterialShaderParameterBlob);var parameters=VisualRefinement.Read(ms).Blobs.OfType<MaterialShaderParameterBlob>().Single();result.Bundle.Blobs.Add(parameters);
  SurfaceSemantics.Tint(new[]{new ShaderParameter{NameHash=0x53A946B6,Type=ShaderParameterType.Color,Value=tint}},parameters.Parameters);return result;
 }
 public static void Stage(string sourceZip,string nativeZip,string own,string output){
  if(Directory.Exists(output))throw new IOException("Fresh finish output required");
  using var source=ZipFile.OpenRead(sourceZip);using var library=ZipFile.OpenRead(Path.Combine(Path.GetDirectoryName(nativeZip)!,"_library/Materials.zip"));var rows=new List<object>();
  foreach(var file in Directory.GetFiles(own,"*.modelbin",SearchOption.AllDirectories)){
   string rel=Path.GetRelativePath(own,file).Replace('\\','/');if(!rel.Contains("/interior/",StringComparison.OrdinalIgnoreCase)||rel.StartsWith("cockpit_detail/",StringComparison.OrdinalIgnoreCase)||!(rel.StartsWith("source_shell/",StringComparison.OrdinalIgnoreCase)||rel.StartsWith("prototype_",StringComparison.OrdinalIgnoreCase)))continue;
   var matches=source.Entries.Where(e=>rel.EndsWith(e.FullName.Replace('\\','/'),StringComparison.OrdinalIgnoreCase)&&e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase)).ToArray();if(matches.Length!=1)continue;
   var original=VisualRefinement.Entry(source,matches[0].FullName);Bundle b;using(var f=File.OpenRead(file))b=VisualRefinement.Read(f);
   byte[] Other(Bundle value){var w=new Bundle{VersionMajor=1};w.Blobs.AddRange(value.Blobs.Where(v=>v is not MaterialBlob));using var ms=new MemoryStream();w.SerializeConverted(ms);return ms.ToArray();}
   var before=Other(b);var edits=new List<object>();
   foreach(var sm in original.Blobs.OfType<MaterialBlob>()){
    var shader=sm.Bundle!.Blobs.OfType<MaterialResourceBlob>().Single().Path.ToLowerInvariant();if(!shader.Contains("\\plastic\\"))continue;
    var color=sm.Bundle.Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters).SingleOrDefault(p=>p.NameHash==0x53A946B6&&p.Value is Vector4);if(color==null)continue;
    short id=MaterialBindings.Id(sm);int at=b.Blobs.FindIndex(v=>v is MaterialBlob m&&MaterialBindings.Id(m)==id);if(at<0)throw new InvalidDataException("Finish material absent");var old=(MaterialBlob)b.Blobs[at];string oldShader=old.Bundle!.Blobs.OfType<MaterialResourceBlob>().Single().Path.ToLowerInvariant();if(!oldShader.Contains("plastic"))continue;
    var replacement=Colored(old,library,(Vector4)color.Value,id);b.Blobs[at]=replacement;edits.Add(new{id,tint=color.Value,approximation="native smooth coloured plastic; source roughness/detail not translated"});
   }
   if(edits.Count==0)continue;MaterialBindings.Validate(b);var dest=Path.Combine(output,rel);Directory.CreateDirectory(Path.GetDirectoryName(dest)!);using(var f=File.Create(dest))b.SerializeConverted(f);
   Bundle check;using(var f=File.OpenRead(dest))check=VisualRefinement.Read(f);if(!before.SequenceEqual(Other(check)))throw new InvalidDataException("Finish changed geometry/rig");
   rows.Add(new{model=rel,inputSHA256=Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(File.ReadAllBytes(file))).ToLowerInvariant(),edits,nonmaterialBlobsExact=true});
  }
  Directory.CreateDirectory(output);File.WriteAllText(Path.Combine(output,"finish-report.json"),JsonSerializer.Serialize(rows,new JsonSerializerOptions{WriteIndented=true,IncludeFields=true}));
 }
}
