using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
public static class ManufacturerPalettePass {
 static Bundle Read(string archive,string entry){using var z=System.IO.Compression.ZipFile.OpenRead(archive);return VisualRefinement.Entry(z,z.Entries.Single(e=>e.FullName.Equals(entry,StringComparison.OrdinalIgnoreCase)).FullName);}
 public static void Build(string planPath){
  var j=JsonDocument.Parse(File.ReadAllText(planPath)).RootElement;string output=j.GetProperty("output").GetString()!,media=j.GetProperty("media").GetString()!;
  if(Directory.Exists(output))throw new IOException("Fresh palette output required");if(!System.Text.RegularExpressions.Regex.IsMatch(media,"^[A-Za-z][A-Za-z0-9_]{1,63}$"))throw new InvalidDataException("Unsafe media");
  var source=SourcePaletteCodec.Read(j.GetProperty("sourceCar").GetString()!);var target=Read(j.GetProperty("nativeCar").GetString()!,"ManufacturerColors.bin");var colors=target.Blobs.OfType<ManufacturerColorsBlob>().Single();
  if(colors.VersionMajor!=1||colors.VersionMinor!=0)throw new InvalidDataException("Verified native v1.0 palette required");var masks=colors.Groups.SelectMany(g=>g.Entries).Select(e=>e.MaterialIndexMask).Distinct().ToArray();if(j.TryGetProperty("primaryMaterialMask",out var explicitMask)){var chosen=explicitMask.GetUInt32();if(chosen!=1||!masks.Any(m=>(m&chosen)==chosen))throw new InvalidDataException("Only verified source-shell primary group 1 is supported");masks=new[]{chosen};}if(masks.Length!=1||masks[0]==0)throw new InvalidDataException("Native palette mask requires explicit mapping");colors.Groups.Clear();var rows=new List<object>();
  Directory.CreateDirectory(output);int index=0;
  foreach(var group in source.Groups){
   var primaries=group.Entries.Where(e=>e.MaterialNames.Contains("Body")).ToArray();if(primaries.Length!=1)throw new InvalidDataException("Exactly one named primary Body entry required");var primary=primaries[0];var key=primary.Path.Replace('\\','/').Split('/').Last();var mapping=j.GetProperty("recipes").GetProperty(key);string sourceEntry=primary.Path.Replace('\\','/').Split("/materials/",StringSplitOptions.None)[1];
   var recipe=Read(j.GetProperty("nativeMaterials").GetString()!,mapping.GetString()!);var localPrefix="game:/media/cars/"+Path.GetFileNameWithoutExtension(j.GetProperty("sourceCar").GetString()!)+"/materials/";bool local=primary.Path.Replace('\\','/').StartsWith(localPrefix,StringComparison.OrdinalIgnoreCase);var paint=Read(j.GetProperty(local?"sourceCar":"sourceMaterials").GetString()!,local?"materials/"+sourceEntry:sourceEntry);var src=paint.Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters).ToDictionary(p=>p.NameHash);var dst=recipe.Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters).ToArray();var baseColor=src[0xC0CB2820];if(baseColor.Value is not System.Numerics.Vector4 color)throw new InvalidDataException("Source primary paint color unavailable");var dest=dst.Single(p=>p.NameHash==0xC0CB2820);if(dest.Value is not System.Numerics.Vector4)throw new InvalidDataException("Native primary color type differs");dest.Value=color;
   string rel=$"manufacturer_colors/palette_{index}.materialbin";string file=Path.Combine(output,rel);Directory.CreateDirectory(Path.GetDirectoryName(file)!);using(var f=File.Create(file))recipe.SerializeConverted(f);
   using(var f=File.OpenRead(file)){var reopened=VisualRefinement.Read(f).Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters).Single(p=>p.NameHash==0xC0CB2820);if(!Equals(reopened.Value,color))throw new InvalidDataException("Paint color roundtrip");}
   colors.Groups.Add(new ManufacturerColorGroup{Entries=new(){new ManufacturerColorEntry{MaterialIndexMask=masks[0],PreviewColor=primary.PreviewColor,Path=@"game:\media\cars\"+media.ToLowerInvariant()+"\\"+rel.Replace('/','\\')}}});
   rows.Add(new{index,source=primary.Path,nativeRecipe=mapping.GetString(),color=new[]{color.X,color.Y,color.Z,color.W},sourceSecondary=group.Entries.Where(e=>e!=primary).Select(e=>new{e.MaterialNames,e.Path}),primaryMaterialMask=masks[0],limitation="Source base color preserved; native finish recipe approximation; existing secondary mesh materials unchanged"});index++;
  }
  using(var f=File.Create(Path.Combine(output,"ManufacturerColors.bin")))target.SerializeConverted(f);
  using(var f=File.OpenRead(Path.Combine(output,"ManufacturerColors.bin"))){var check=VisualRefinement.Read(f).Blobs.OfType<ManufacturerColorsBlob>().Single();if(check.Groups.Count!=source.Groups.Count||check.VersionMajor!=1||check.VersionMinor!=0)throw new InvalidDataException("Palette count/version changed");for(int i=0;i<check.Groups.Count;i++)if(check.Groups[i].Entries.Single().PreviewColor!=colors.Groups[i].Entries.Single().PreviewColor)throw new InvalidDataException("Preview/order changed");}
  File.WriteAllText(Path.Combine(output,"palette-report.json"),JsonSerializer.Serialize(new{status="NATIVE_PALETTE_STAGED_RUNTIME_UNPROVEN",palettes=rows,sourcePaletteCount=source.Groups.Count,nativeVersion="1.0",limits=new[]{"No car geometry, scene bindings, database or secondary material changes","Source named groups reduced to verified existing native primary palette mask; source-specific alternate paintable groups need a dedicated adapter"}},new JsonSerializerOptions{WriteIndented=true}));
 }
}

// FH6 group preview payloads are conditional: a missing secondary preview does
// not carry twelve colour bytes. Do not key this distinction by vehicle identity.
public static class SourcePaletteCodec {
 public static ManufacturerColorsBlob ParsePayload(byte[] bytes){
  using var stream=new MemoryStream(bytes);using var r=new BinaryReader(stream);
  string Text(){int n=r.Read7BitEncodedInt();if(n<0||n>4096||n>stream.Length-stream.Position)throw new InvalidDataException("Palette string bounds");return new System.Text.UTF8Encoding(false,true).GetString(r.ReadBytes(n));}
  System.Numerics.Vector3 Color(){var v=new System.Numerics.Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());if(!float.IsFinite(v.X+v.Y+v.Z)||v.X<0||v.Y<0||v.Z<0||v.X>1||v.Y>1||v.Z>1)throw new InvalidDataException("Palette colour bounds");return v;}
  byte Flag(){byte v=r.ReadByte();if(v>1)throw new InvalidDataException("Palette preview flag");return v;}
  var result=new ManufacturerColorsBlob{VersionMajor=2,VersionMinor=0};int count=r.ReadByte();
  for(int i=0;i<count;i++){
   var group=new ManufacturerColorGroup();int entries=r.ReadByte();if(entries<1||entries>32)throw new InvalidDataException("Palette entry count");
   for(int e=0;e<entries;e++){
    uint n=r.ReadUInt32();if(n<1||n>256)throw new InvalidDataException("Palette material-name count");var entry=new ManufacturerColorEntry();
    for(int j=0;j<n;j++)entry.MaterialNames.Add(Text());entry.PreviewColor=Color();entry.Path=Text();
    if(!entry.Path.EndsWith(".materialbin",StringComparison.OrdinalIgnoreCase))throw new InvalidDataException("Palette material path");group.Entries.Add(entry);
   }
   group.PrimaryGroupPreviewPresent=Flag();if(group.PrimaryGroupPreviewPresent==1)group.PrimaryGroupPreviewColor=Color();
   group.GroupPreviewZero=r.ReadByte();if(group.GroupPreviewZero!=0)throw new InvalidDataException("Unknown palette preview layout");
   group.SecondaryGroupPreviewPresent=Flag();if(group.SecondaryGroupPreviewPresent==1)group.SecondaryGroupPreviewColor=Color();
   result.Groups.Add(group);
  }
  if(stream.Position!=stream.Length)throw new InvalidDataException("Unparsed palette payload");return result;
 }
 public static ManufacturerColorsBlob Read(string archive){
  using var z=System.IO.Compression.ZipFile.OpenRead(archive);var entry=z.Entries.Single(e=>e.FullName.Equals("ManufacturerColors.bin",StringComparison.OrdinalIgnoreCase));using var ms=new MemoryStream();using(var f=entry.Open())f.CopyTo(ms);var bytes=ms.ToArray();
  if(bytes.Length<44||BitConverter.ToUInt32(bytes,0)!=Bundle.BundleTag)throw new InvalidDataException("Palette bundle header");
  bool wide=bytes[4]>1||(bytes[4]==1&&bytes[5]>=1);int header=wide?20:16;uint count=wide?BitConverter.ToUInt32(bytes,16):BitConverter.ToUInt16(bytes,6);
  if(count>1024||header+(long)count*24>bytes.Length)throw new InvalidDataException("Palette blob table bounds");
  var records=Enumerable.Range(0,(int)count).Select(i=>header+i*24).Where(at=>BitConverter.ToUInt32(bytes,at)==Bundle.TAG_BLOB_ManufacturerColors).ToArray();if(records.Length!=1)throw new InvalidDataException("Unique palette blob required");int record=records[0];
  if(bytes[record+4]<2){ms.Position=0;return VisualRefinement.Read(ms).Blobs.OfType<ManufacturerColorsBlob>().Single();}
  uint offset=BitConverter.ToUInt32(bytes,record+12),compressed=BitConverter.ToUInt32(bytes,record+16),size=BitConverter.ToUInt32(bytes,record+20);
  if(bytes[record+4]!=2||bytes[record+5]!=0||compressed!=size||size>4*1024*1024||offset+(long)size>bytes.Length)throw new InvalidDataException("Unsupported palette encoding/bounds");
  return ParsePayload(bytes.AsSpan((int)offset,(int)size).ToArray());
 }
 public static void Test(){
  byte[] Payload(bool secondary){using var ms=new MemoryStream();using var w=new BinaryWriter(ms);w.Write((byte)1);w.Write((byte)1);w.Write((uint)1);w.Write("Body");foreach(float v in new[]{.2f,.3f,.4f})w.Write(v);w.Write("game:/materials/paint.materialbin");w.Write((byte)1);foreach(float v in new[]{.2f,.3f,.4f})w.Write(v);w.Write((byte)0);w.Write((byte)(secondary?1:0));if(secondary)foreach(float v in new[]{.5f,.6f,.7f})w.Write(v);return ms.ToArray();}
  foreach(bool secondary in new[]{false,true}){var bytes=Payload(secondary);var parsed=ParsePayload(bytes);if(parsed.Groups.Count!=1||parsed.Groups[0].SecondaryGroupPreviewPresent!=(secondary?1:0)||parsed.Groups[0].Entries[0].MaterialNames.Single()!="Body")throw new Exception("Conditional preview layout");bool refused=false;try{ParsePayload(bytes[..^1]);}catch(IOException){refused=true;}if(!refused)throw new Exception("Truncated preview accepted");}
  Console.WriteLine("PASS: one/two-preview palettes preserve primary colours and names; truncation rejected");
 }
}
