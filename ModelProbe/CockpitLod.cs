using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.CarScene;

// Cabin-only high-detail variants: original exterior/AI geometry and LODs remain intact.
public static class CockpitLod {
 public static int DetailBit(IEnumerable<ushort> masks){var all=masks.Aggregate(0,(a,b)=>a|b);return (all&1)!=0?1:(all&2)!=0?2:0;}
 public static void Test(){if(DetailBit(new ushort[]{2,4,8})!=2||DetailBit(new ushort[]{1,2,4})!=1||DetailBit(new ushort[]{4,8})!=0)throw new Exception("Cockpit detail selection");Console.WriteLine("PASS: highest supported cabin detail and unsupported rejection");}
 public static void Stage(string own,string output){
  if(Directory.Exists(output))throw new IOException("Fresh cockpit output required");
  var scenePath=Directory.GetFiles(own,"*.carbin").Single();var scene=new CarbinFile();using(var f=File.OpenRead(scenePath))scene.Load(f);
  var lists=scene.Scene.NonUpgradableParts.Select(p=>p.Part.Models).Concat(scene.Scene.UpgradableParts.SelectMany(p=>p.Upgrades.Select(u=>u.Models))).ToArray();
  var cache=new HashSet<string>(StringComparer.OrdinalIgnoreCase);var rows=new List<object>();var skipped=new List<object>();var options=new JsonSerializerOptions{IncludeFields=true};int instances=0;
  string marker="/cars/"+scene.Scene.MediaName.ToLowerInvariant()+"/";
  foreach(var list in lists)foreach(var m in list.ToArray()){
   string path=m.Path.Replace('\\','/').ToLowerInvariant();if(!path.Contains("/interior/")||path.Contains("/cockpit_detail/"))continue;
   int cockpit=m.DrawGroups.Value&34;if(cockpit==0||path.Contains("/interiorlod/")||path.Contains("windows")||path.Contains("/gauges/"))continue;
   int at=path.IndexOf(marker);if(at<0)throw new InvalidDataException("External cabin reference");string rel=path[(at+marker.Length)..];if(rel.Split('/').Contains("..")||Path.IsPathRooted(rel))throw new InvalidDataException("Unsafe cabin path");
   string targetRel="cockpit_detail/"+rel;string dest=Path.Combine(output,targetRel);int bit=0;
   if(cache.Add(rel)){
    Bundle b;using(var f=File.OpenRead(Path.Combine(own,rel)))b=VisualRefinement.Read(f);
    var draws=b.Blobs.OfType<MeshBlob>().ToArray();if(draws.Any(d=>d.SkinningElementsCount!=0)){cache.Remove(rel);skipped.Add(new{model=rel,reason="skinned cabin requires explicit remapping"});continue;}
    bit=DetailBit(draws.Where(d=>d.IsNotShadow).Select(d=>d.LODFlags));if(bit==0){cache.Remove(rel);skipped.Add(new{model=rel,reason="no high-detail colour draw"});continue;}
    byte[] Buffers(Bundle model){var w=new Bundle{VersionMajor=1};w.Blobs.AddRange(model.Blobs.Where(v=>v is VertexBufferBlob||v is IndexBufferBlob||v is SkeletonBlob||v is MaterialBlob||v is MorphBufferBlob));using var stream=new MemoryStream();w.SerializeConverted(stream);return stream.ToArray();}
    var before=Buffers(b);b.Blobs.RemoveAll(v=>v is MeshBlob d&&(d.LODFlags&bit)==0);foreach(var d in b.Blobs.OfType<MeshBlob>())d.LODFlags=127;
    foreach(var h in b.Blobs.OfType<ModelBlob>())h.MeshCount=checked((ushort)b.Blobs.OfType<MeshBlob>().Count());MaterialBindings.Validate(b);Directory.CreateDirectory(Path.GetDirectoryName(dest)!);using(var f=File.Create(dest))b.SerializeConverted(f);
    Bundle check;using(var f=File.OpenRead(dest))check=VisualRefinement.Read(f);MaterialBindings.Validate(check);if(!before.SequenceEqual(Buffers(check)))throw new InvalidDataException("Cockpit buffer, rig or material changed");
    rows.Add(new{model=rel,variant=targetRel,detailBit=bit,beforeDraws=draws.Length,afterDraws=check.Blobs.OfType<MeshBlob>().Count(),buffersRigAndMaterialsExact=true});
   }
   var copy=JsonSerializer.Deserialize<CarRenderModel>(JsonSerializer.Serialize(m,options),options)!;copy.Path=@"game:\media\cars\"+scene.Scene.MediaName.ToLowerInvariant()+"\\"+targetRel.Replace('/','\\');copy.LODDetails=new LODFlags(127);copy.DrawGroups=new DrawGroups(cockpit);m.DrawGroups=new DrawGroups(m.DrawGroups.Value&~34);list.Add(copy);instances++;
  }
  if(instances==0)throw new InvalidDataException("No supported cockpit detail variants");
  int aggregateCleared=0;foreach(var list in lists)foreach(var m in list){string path=m.Path.Replace('\\','/').ToLowerInvariant();if(path.Contains("/interior/interiorlod/")&&(m.DrawGroups.Value&34)!=0){m.DrawGroups=new DrawGroups(m.DrawGroups.Value&~34);aggregateCleared++;}}
  using(var f=File.Create(Path.Combine(output,Path.GetFileName(scenePath))))scene.Save(f);
  File.WriteAllText(Path.Combine(output,"cockpit-report.json"),JsonSerializer.Serialize(new{instances,aggregateCleared,models=rows,skipped,status="COCKPIT_DETAIL_RUNTIME_UNVERIFIED",limitations="No source topology/texture/rig/clip edits; only high-detail mesh selection and cockpit scene references. Gauges and glass unchanged; controller fidelity is separate."},new JsonSerializerOptions{WriteIndented=true}));
 }
}
