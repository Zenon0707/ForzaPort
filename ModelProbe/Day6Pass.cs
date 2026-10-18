using System.IO.Compression;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;
using ForzaTools.CarScene;
public static class Day6Pass {
static string Shader(MaterialBlob m)=>m.Bundle!.Blobs.OfType<MaterialResourceBlob>().Single().Path.Replace('/','\\').ToLowerInvariant();
static string Base(string p)=>p.Replace('\\','/').Split('/').Last().ToLowerInvariant();
static Bundle Read(string p){using var f=File.OpenRead(p);return VisualRefinement.Read(f);}
static void Save(Bundle b,string p){MaterialBindings.Validate(b);Directory.CreateDirectory(Path.GetDirectoryName(p)!);using(var f=File.Create(p))b.SerializeConverted(f);MaterialBindings.Validate(Read(p));}
public static void Build(string nativeZip,string drlZip,string carRoot,string output){
if(Directory.Exists(output))throw new IOException("Output already exists");Directory.CreateDirectory(output);
using var z=ZipFile.OpenRead(nativeZip);using var dz=ZipFile.OpenRead(drlZip);
var car=new CarbinFile();using(var f=File.OpenRead(Path.Combine(carRoot,"ZZ_RegistrationProbe_95.carbin")))car.Load(f);
var native=new CarbinFile();var ce=z.Entries.Single(e=>e.FullName.EndsWith(".carbin",StringComparison.OrdinalIgnoreCase));using(var ms=new MemoryStream()){using(var f=ce.Open())f.CopyTo(ms);ms.Position=0;native.Load(ms);}
var black=VisualRefinement.Entry(z,z.Entries.Single(e=>Base(e.FullName)=="glassf_a.modelbin").FullName).Blobs.OfType<MaterialBlob>().Single(m=>Shader(m).Contains("blackglass"));
var nativeModels=native.Scene.NonUpgradableParts.SelectMany(p=>p.Part.Models).ToArray();var rows=new List<object>();int panes=0;
foreach(var model in car.Scene.NonUpgradableParts.SelectMany(p=>p.Part.Models).Where(m=>m.Path.Contains("windows",StringComparison.OrdinalIgnoreCase))){
var basename=Base(model.Path);var nm=nativeModels.Single(m=>Base(m.Path)==basename);var ne=z.Entries.Single(e=>Base(e.FullName)==basename);var nb=VisualRefinement.Entry(z,ne.FullName);
string rel=model.Path.Replace('\\','/').Split("/prototype_yaris/",StringSplitOptions.None)[1];string src=Path.Combine(carRoot,"prototype_yaris",rel);var b=Read(src);
var templates=nb.Blobs.OfType<MaterialBlob>().GroupBy(m=>Base(Shader(m))).ToDictionary(g=>g.Key,g=>g.First());
var changed=new List<object>();for(int i=0;i<b.Blobs.Count;i++)if(b.Blobs[i] is MaterialBlob mat){string old=Shader(mat);string target=old;
if(basename.Contains("int_")){target=target.Replace("gls_window.materialbin","gls_window_interior.materialbin").Replace("gls_windsheild.materialbin","gls_windsheild_interior.materialbin");}
if(!templates.TryGetValue(Base(target),out var template)){if(old.Contains("blackglass")||old.Contains("blkplastic_rough"))template=black;else if(old.Contains("gls_edge")||old.Contains("gls_clear"))template=mat;else throw new InvalidDataException("No matching native glass recipe: "+basename+" "+old+" -> "+target);}
b.Blobs[i]=MaterialBindings.CloneWithId(template,MaterialBindings.Id(mat));changed.Add(new{material=MaterialBindings.Id(mat),before=old,after=Shader(template)});}
model.MaterialIndexes.Clear();foreach(var mi in nm.MaterialIndexes)model.MaterialIndexes.Add(new MaterialIndexEntry{Key=mi.Key,Value=mi.Value});if(!model.MaterialIndexes.Any(v=>v.Key=="blackglass")&&changed.Any())model.MaterialIndexes.Add(new MaterialIndexEntry{Key="blackglass",Value=0});model.DrawGroups=nm.DrawGroups;
Save(b,Path.Combine(output,"prototype_yaris",rel));rows.Add(new{model=model.Path,materials=changed,paint=model.MaterialIndexes.Select(v=>new{v.Key,v.Value}),drawGroups=model.DrawGroups.Value});panes++;
}
if(panes!=12)throw new InvalidDataException("Expected12 panes");using(var f=File.Create(Path.Combine(output,"ZZ_RegistrationProbe_95.carbin")))car.Save(f);
// Native render target is 1280x720. Sample its left420px portrait rectangle.
string gauge="prototype_yaris/scene/Interior/Gauges/gaugeCluster_a.modelbin";var gb=Read(Path.Combine(carRoot,gauge));var vbs=gb.Blobs.OfType<VertexBufferBlob>().ToDictionary(v=>(int)v.Metadatas.OfType<IdentifierMetadata>().Single().Id);var ibs=gb.Blobs.OfType<IndexBufferBlob>().ToDictionary(v=>(int)v.Metadatas.OfType<IdentifierMetadata>().Single().Id);var layouts=gb.Blobs.OfType<VertexLayoutBlob>().ToDictionary(v=>(int)v.Metadatas.OfType<IdentifierMetadata>().Single().Id);var data=vbs.ToDictionary(k=>k.Key,k=>k.Value.Header.GetRawData());var touched=new HashSet<(int,int)>();int draws=0;
foreach(var m in gb.Blobs.OfType<MeshBlob>().Where(m=>m.MaterialId==3&&m.IsNotShadow)){draws++;var l=layouts[m.VertexLayoutIndex];var cursor=new Dictionary<short,int>();var attrs=new List<(short slot,int at)>();foreach(var e in l.Elements){int size=(int)e.Format switch{6=>12,10=>8,35=>4,_=>throw new InvalidDataException("Unexpected gauge format")};int at=e.AlignedByteOffset<0?cursor.GetValueOrDefault(e.InputSlot):e.AlignedByteOffset;cursor[e.InputSlot]=at+size;if(l.SemanticNames[e.SemanticNameIndex]=="TEXCOORD"){if((int)e.Format!=35)throw new InvalidDataException("Gauge UV must be UNORM16");attrs.Add((e.InputSlot,at));}}
var inds=ibs[m.IndexBufferIndex].Header.GetRawData();for(int j=0;j<m.IndexCount;j++){int size=m.Is32BitIndices?4:2;int at=m.IndexBufferOffset+(m.IndexBufferDrawOffset+j)*size;int ix=(size==4?(int)BitConverter.ToUInt32(inds,at):BitConverter.ToUInt16(inds,at))+m.IndexedVertexOffset;foreach(var a in attrs){var use=m.VertexBuffers.Single(v=>v.InputSlot==a.slot);int off=checked((int)use.Offset+ix*(int)use.Stride+a.at);if(touched.Add((use.Index,off))){var raw=data[use.Index];ushort u=BitConverter.ToUInt16(raw,off);BitConverter.TryWriteBytes(raw.AsSpan(off,2),(ushort)Math.Round(u*(420.0/1280)));}}}}
if(draws!=2)throw new InvalidDataException("Expected two TFT draws");foreach(var pair in data){var h=vbs[pair.Key].Header;h.SetRawData(pair.Value,h.Length,h.Stride);}Save(gb,Path.Combine(output,gauge));
string ui="UI/ZZ_RegistrationProbe_95.xaml";string x=File.ReadAllText(Path.Combine(carRoot,ui)).Replace("<Page Width=\"420\"","<Page Width=\"1280\"").Replace("x:Name=\"LayoutRoot\" Width=\"420\"","x:Name=\"LayoutRoot\" Width=\"1280\"");Directory.CreateDirectory(Path.Combine(output,"UI"));File.WriteAllText(Path.Combine(output,ui),x);
var drl=VisualRefinement.Entry(dz,dz.Entries.Single(e=>e.FullName.EndsWith("headlightLBulbs_a.modelbin",StringComparison.OrdinalIgnoreCase)).FullName).Blobs.OfType<MaterialBlob>().Single(m=>m.Bundle!.Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters).Any(p=>p.NameHash==0x493073A0&&p.Value is int v&&v==15));
foreach(string side in new[]{"L","R"}){string rel=$"prototype_yaris/scene/Exterior/PrimaryLights/headlight{side}_a.modelbin";var b=Read(Path.Combine(carRoot,rel));int at=b.Blobs.FindIndex(v=>v is MaterialBlob m&&MaterialBindings.Id(m)==9);if(at<0)throw new InvalidDataException("DRL9 missing");b.Blobs[at]=MaterialBindings.CloneWithId(drl,9);Save(b,Path.Combine(output,rel));}
File.WriteAllText(Path.Combine(output,"report.json"),JsonSerializer.Serialize(new{status="staged_runtime_unproven",windows=rows,tft=new{draws,uvWrites=touched.Count,atlasWidth=1280,portraitWidth=420},drl="GT86 native DRL function15; indicator overlay unchanged; switchback suppression requires runtime validation"},new JsonSerializerOptions{WriteIndented=true}));
}
}



