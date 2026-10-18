using System.IO.Compression;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
public static class InteriorGlassFix {
static Bundle Read(Stream f){var b=new Bundle();b.Load(f);return b;}
public static void Run(string nativeZip,string currentRoot,string output){
 if(Directory.Exists(output))throw new IOException("Output exists");Directory.CreateDirectory(output);MaterialBlob plastic=null;
 using(var z=ZipFile.OpenRead(nativeZip))foreach(var e in z.Entries.Where(e=>e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase))){using var ms=new MemoryStream();using(var f=e.Open())f.CopyTo(ms);ms.Position=0;foreach(var mat in Read(ms).Blobs.OfType<MaterialBlob>())if(mat.Bundle?.Blobs.OfType<MaterialResourceBlob>().FirstOrDefault()?.Path.EndsWith("blkplastic_rough.materialbin",StringComparison.OrdinalIgnoreCase)==true){plastic=mat;break;}if(plastic!=null)break;}
 if(plastic==null)throw new InvalidDataException("Opaque template missing");var rows=new List<object>();
 foreach(var name in new[]{"dashPad_a.modelbin","dashStructure_a.modelbin"}){var files=Directory.GetFiles(currentRoot,name,SearchOption.AllDirectories);if(files.Length!=1)throw new InvalidDataException("Dashboard model ambiguous");var path=files[0];Bundle b;using(var f=File.OpenRead(path))b=Read(f);var ids=new List<short>();
 for(int i=0;i<b.Blobs.Count;i++)if(b.Blobs[i] is MaterialBlob mat&&mat.Bundle?.Blobs.OfType<MaterialResourceBlob>().FirstOrDefault()?.Path.EndsWith("gls_window.materialbin",StringComparison.OrdinalIgnoreCase)==true){short id=MaterialBindings.Id(mat);ids.Add(id);b.Blobs[i]=MaterialBindings.CloneWithId(plastic,id);foreach(var mesh in b.Blobs.OfType<MeshBlob>().Where(m=>m.MaterialId==id)){mesh.IsOpaque=true;mesh.IsTransparent=false;mesh.IsDecal=false;mesh.IsAlphaToCoverage=false;}}
 if(ids.Count!=1)throw new InvalidDataException("Expected one preview-window dashboard surface");MaterialBindings.Validate(b);var rel=Path.GetRelativePath(currentRoot,path);var dest=Path.Combine(output,rel);Directory.CreateDirectory(Path.GetDirectoryName(dest));using(var f=File.Create(dest))b.SerializeConverted(f);using(var f=File.OpenRead(dest))MaterialBindings.Validate(Read(f));rows.Add(new{model=rel,materials=ids});}
 File.WriteAllText(Path.Combine(output,"report.json"),JsonSerializer.Serialize(new{scope="Dashboard preview glass made opaque using existing source surface; geometry unchanged; glass display covers/detail remain approximate",models=rows},new JsonSerializerOptions{WriteIndented=true}));
}}
