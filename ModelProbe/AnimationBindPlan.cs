using System.Numerics;
using System.Text.Json;
using ForzaTechStudio.Services;
public static class AnimationBindPlan {
public static void Build(string granny,string sourceBones,string output){
 var parsed=new GrannyParserService().Parse(granny);if(!parsed.IsValid||parsed.Skeletons.Count!=1)throw new InvalidDataException("Expected one parsed skeleton");using var doc=JsonDocument.Parse(File.ReadAllText(sourceBones));var sources=new Dictionary<string,Matrix4x4>();foreach(var b in doc.RootElement.EnumerateArray()){var a=b.GetProperty("world").EnumerateArray().Select(v=>v.GetSingle()).ToArray();sources.Add(b.GetProperty("Name").GetString(),new Matrix4x4(a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8],a[9],a[10],a[11],a[12],a[13],a[14],a[15]));}
 var bones=parsed.Skeletons[0].Bones;var worlds=new Matrix4x4[bones.Count];var rows=new List<object>();
 for(int i=0;i<bones.Count;i++){var b=bones[i];if(b.ParentIndex>=i)throw new InvalidDataException("Parent ordering");var parent=b.ParentIndex<0?Matrix4x4.Identity:worlds[b.ParentIndex];string sourceName=b.Name switch{"boneTemp"=>"boneTempEngine","boneSteeringWheel"=>"boneSteeringWheelSpindle","boneWiperBladeL"=>"boneWiperL_blade","boneWiperBladeR"=>"boneWiperR_blade",_=>b.Name};bool mapped=sources.TryGetValue(sourceName,out var desired);var world=mapped?desired:b.LocalTransform.ToMatrix()*parent;worlds[i]=world;if(!Matrix4x4.Invert(parent,out var pi)||!Matrix4x4.Invert(world,out var wi))throw new InvalidDataException("Singular bind");var local=world*pi;if(!Matrix4x4.Decompose(local,out var scale,out var rot,out var pos))throw new InvalidDataException("Bind decompose");rot=Quaternion.Normalize(rot);using var ms=new MemoryStream();using(var w=new BinaryWriter(ms,System.Text.Encoding.UTF8,true)){w.Write(7u);foreach(var v in new[]{pos.X,pos.Y,pos.Z,rot.X,rot.Y,rot.Z,rot.W,scale.X,0,0,0,scale.Y,0,0,0,scale.Z})w.Write(v);}byte[] inv=new byte[64];float[] values={wi.M11,wi.M12,wi.M13,wi.M14,wi.M21,wi.M22,wi.M23,wi.M24,wi.M31,wi.M32,wi.M33,wi.M34,wi.M41,wi.M42,wi.M43,wi.M44};for(int k=0;k<16;k++)BitConverter.TryWriteBytes(inv.AsSpan(k*4,4),values[k]);if(b.LocalTransformOffset<=0||b.InverseWorldOffset<=0)throw new InvalidDataException("Typed offsets missing");rows.Add(new{name=b.Name,sourceName,mapped,section=b.SourceSection,localOffset=b.LocalTransformOffset,inverseOffset=b.InverseWorldOffset,localBytes=Convert.ToBase64String(ms.ToArray()),inverseBytes=Convert.ToBase64String(inv),world=new[]{world.M11,world.M12,world.M13,world.M14,world.M21,world.M22,world.M23,world.M24,world.M31,world.M32,world.M33,world.M34,world.M41,world.M42,world.M43,world.M44}});}
 File.WriteAllText(output,JsonSerializer.Serialize(new{scope="Typed native skeleton bind transforms/inverse binds; original names, hierarchy, animation clips and fixups preserved",bones=rows},new JsonSerializerOptions{WriteIndented=true}));
}}


// Driver root translation is applied to typed animation controls, not camera locators.
public static class DriverAlignmentPass {
 static System.Numerics.Matrix4x4 World(ForzaTools.Bundles.Blobs.SkeletonBlob s,int i){var m=Matrix4x4.Identity;var seen=new HashSet<int>();while(i>=0){if(i>=s.Bones.Count||!seen.Add(i))throw new InvalidDataException("Driver anchor hierarchy");m*=s.Bones[i].Matrix;i=s.Bones[i].ParentId;}return m;}
 static Vector3 Point(float[] v)=>new(v[0],v[1],v[2]);
 static float[] V(Vector3 p)=>new[]{p.X,p.Y,p.Z};
 public static Vector3 Translation(Vector3 anchor,Vector3 reference){
  if(!float.IsFinite(anchor.X+anchor.Y+anchor.Z+reference.X+reference.Y+reference.Z)||anchor.Length()>5||reference.Length()>5)throw new InvalidDataException("Driver coordinates nonfinite/unbounded");
  var delta=anchor-reference;if(delta.Length()>2)throw new InvalidDataException("Driver root correction exceeds compatibility bounds");return delta;
 }
 static GrannyTrackGroup Group(GrannyFileData data){
  if(!data.IsValid||data.TrackGroups.Count!=1||data.Animations.Count!=1)throw new InvalidDataException("Driver requires one native animation/track group");
  var g=data.TrackGroups[0];if(g.InitialPlacement.ToMatrix()!=Matrix4x4.Identity||g.LoopTranslation!=Vector3.Zero)throw new InvalidDataException("Nonidentity driver track placement");
  var root=g.TransformTracks.Where(t=>t.Name=="GrannyRootBone").ToArray();
  if(root.Length!=1||root[0].HasAnimationData)throw new InvalidDataException("Animated/unknown driver parent frame");return g;
 }
 static GrannyTransformTrack Hips(GrannyFileData data){var tracks=Group(data).TransformTracks.Where(t=>t.Name=="Hips").ToArray();if(tracks.Length!=1)throw new InvalidDataException("Missing/ambiguous Hips track");return tracks[0];}
 static void Curve(GrannyCurveInfo c){
  if(c==null||c.Dimension!=3||c.SourceControlsSection<0||c.SourceControlsOffset<0||c.Controls.Length==0||c.Controls.Length%3!=0||!new[]{"D3Constant32f","DaConstant32f","DaK32fC32f","DaKeyframes32f"}.Contains(c.FormatName)||c.Controls.Any(v=>!float.IsFinite(v)))throw new InvalidDataException("Unsupported typed Hips position curve: "+(c==null?"null":JsonSerializer.Serialize(new{c.FormatName,c.Dimension,c.SourceControlsSection,c.SourceControlsOffset,count=c.Controls.Length,c.ControlScales,c.ControlOffsets,c.SourceFields},new JsonSerializerOptions{NumberHandling=System.Text.Json.Serialization.JsonNumberHandling.AllowNamedFloatingPointLiterals})));
 }
 static (int section,int offset,float[] values,string strategy) Patch(GrannyFileData data,GrannyCurveInfo c){
  if(new[]{"D3I1K8uC8u","D3K8uC8u","D3K16uC16u","D3I1K16uC16u"}.Contains(c.FormatName)){
   // Packed position = scale * encoded control + vector offset. Translating
   // the explicit float3 offset preserves quantized controls, knots and degree.
   var fields=c.SourceFields.Select(f=>JsonSerializer.SerializeToElement(f)).Where(f=>f.GetProperty("name").GetString()=="ControlOffsets"&&f.GetProperty("type").GetString()=="Real32"&&f.GetProperty("width").GetInt32()==3&&f.GetProperty("size").GetInt32()==12).ToArray();
   if(fields.Length!=1||data.Container==null)throw new InvalidDataException("Packed Hips lacks typed float3 offsets");
   int sec=fields[0].GetProperty("section").GetInt32(),at=fields[0].GetProperty("offset").GetInt32();
   if(sec<0||sec>=data.Container.SectionData.Count||at<0||at>data.Container.SectionData[sec].Length-12)throw new InvalidDataException("Packed Hips offset bounds");
   var values=Enumerable.Range(0,3).Select(i=>BitConverter.ToSingle(data.Container.SectionData[sec],at+4*i)).ToArray();
   if(values.Any(v=>!float.IsFinite(v)))throw new InvalidDataException("Packed Hips offsets nonfinite");
   return(sec,at,values,"PACKED_VECTOR_OFFSET_TRANSLATION");
  }
  Curve(c);return(c.SourceControlsSection,c.SourceControlsOffset,c.Controls.ToArray(),"FLOAT_POSITION_CONTROL_TRANSLATION");
 }
 static object Semantic(GrannyFileData d){
  return new{animations=d.Animations.Select(a=>new{a.Name,a.Duration,a.TimeStep,a.Oversampling,a.DefaultLoopCount,a.Flags}),groups=d.TrackGroups.Select(g=>new{g.Name,g.Flags,g.InitialPlacement,g.LoopTranslation,tracks=g.TransformTracks.Select(t=>new{t.Name,t.Flags,position=t.Name=="Hips"?null:t.PositionCurve,orientation=t.OrientationCurve,scale=t.ScaleShearCurve})})};
 }
 static string Fingerprint(GrannyFileData data)=>JsonSerializer.Serialize(Semantic(data),new JsonSerializerOptions{IncludeFields=true,NumberHandling=System.Text.Json.Serialization.JsonNumberHandling.AllowNamedFloatingPointLiterals});
 public static void Plan(string sourceZip,string referenceClip,string clip,string output){
  using var z=System.IO.Compression.ZipFile.OpenRead(sourceZip);var entries=z.Entries.Where(e=>e.FullName.EndsWith("_skeleton.modelbin",StringComparison.OrdinalIgnoreCase)).ToArray();if(entries.Length!=1)throw new InvalidDataException("Unique source vehicle skeleton required");
  var sk=VisualRefinement.Entry(z,entries[0].FullName).Blobs.OfType<ForzaTools.Bundles.Blobs.SkeletonBlob>().Single();
  int Find(string name){var found=sk.Bones.Select((b,i)=>(b,i)).Where(v=>v.b.Name==name).ToArray();if(found.Length!=1)throw new InvalidDataException("Missing/ambiguous source driver anchor: "+name);return found[0].i;}
  var seat=World(sk,Find("anchor_butt"));var axes=seat;axes.Translation=Vector3.Zero;
  if(axes!=Matrix4x4.Identity)throw new InvalidDataException("Rotated/scaled source seat needs orientation retargeting");
  var wheel=World(sk,Find("boneSteeringWheelSpindle")).Translation;
  if(Math.Abs(wheel.X-seat.Translation.X)>.35f||Vector3.Distance(wheel,seat.Translation)<.1f||Vector3.Distance(wheel,seat.Translation)>1.5f)throw new InvalidDataException("Incompatible source seat/steering relationship");
  var parser=new GrannyParserService();var reference=parser.Parse(referenceClip);var rc=Hips(reference).PositionCurve;Curve(rc);if(!rc.IsConstant||rc.Controls.Length!=3)throw new InvalidDataException("Native idle Hips reference must be constant");
  var parsed=parser.Parse(clip);var hc=Hips(parsed).PositionCurve;var patch=Patch(parsed,hc);var delta=Translation(seat.Translation,Point(rc.Controls));var controls=patch.values.ToArray();for(int i=0;i<controls.Length;i+=3){var v=Point(controls.Skip(i).Take(3).ToArray())+delta;controls[i]=v.X;controls[i+1]=v.Y;controls[i+2]=v.Z;}
  var referencePoint=Point(rc.Controls);var neutral=referencePoint+delta;if(Vector3.Distance(neutral,seat.Translation)>1e-6f)throw new InvalidDataException("Driver anchor mapping differs");
  var bytes=controls.SelectMany(BitConverter.GetBytes).ToArray();var original=patch.values.SelectMany(BitConverter.GetBytes).ToArray();
  File.WriteAllText(output,JsonSerializer.Serialize(new{status="SOURCE_HIPS_TRANSLATION_PLAN_RUNTIME_UNPROVEN",sourceAnchor="anchor_butt",sourcePosition=V(seat.Translation),sourceSteering=V(wheel),nativeReference=V(referencePoint),translation=V(delta),sourceHandAnchors=sk.Bones.Select((b,i)=>(b,i)).Where(v=>v.b.Name=="anchor_lefthand"||v.b.Name=="anchor_righthand").Select(v=>new{name=v.b.Name,position=V(World(sk,v.i).Translation)}),inputSHA256=Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(File.ReadAllBytes(clip))).ToLowerInvariant(),strategy=patch.strategy,section=patch.section,offset=patch.offset,originalBytes=Convert.ToBase64String(original),replacementBytes=Convert.ToBase64String(bytes),controls,unmodifiedSemantics=Fingerprint(parsed),limits="Unit-scale translation only. Native pelvis orientation/limb/steering clips retained. Source hand IK and gameplay fit unverified."},new JsonSerializerOptions{WriteIndented=true}));
 }
 public static void Validate(string input,string output,string plan){
  using var doc=JsonDocument.Parse(File.ReadAllText(plan));var p=doc.RootElement;var parser=new GrannyParserService();var a=parser.Parse(input);var b=parser.Parse(output);
  if(!b.IsValid||Fingerprint(a)!=p.GetProperty("unmodifiedSemantics").GetString()||Fingerprint(a)!=Fingerprint(b))throw new InvalidDataException("Unrelated driver animation semantics changed");
  var actual=Hips(b).PositionCurve;var before=Hips(a).PositionCurve;var expected=p.GetProperty("controls").EnumerateArray().Select(v=>v.GetSingle()).ToArray();var patch=Patch(b,actual);
  if(actual.FormatName!=before.FormatName||!actual.Knots.SequenceEqual(before.Knots)||!patch.values.SequenceEqual(expected))throw new InvalidDataException("Driver Hips curve readback differs");
  int section=p.GetProperty("section").GetInt32(),offset=p.GetProperty("offset").GetInt32();var raw=Convert.FromBase64String(p.GetProperty("replacementBytes").GetString());
  if(a.Container.SectionData.Count!=b.Container.SectionData.Count)throw new InvalidDataException("Driver sections changed");
  for(int i=0;i<a.Container.SectionData.Count;i++){var wanted=a.Container.SectionData[i].ToArray();if(i==section)raw.CopyTo(wanted,offset);if(!wanted.SequenceEqual(b.Container.SectionData[i]))throw new InvalidDataException("Unrelated driver section bytes changed");}
  Console.WriteLine("PASS: Hips position controls retargeted; timing, root, rotation, scale and non-Hips tracks preserved");
 }
 public static void Test(){
  var delta=Translation(new(1,.2f,-.3f),new(-.5f,.4f,.1f));if(Vector3.Distance(new Vector3(-.5f,.4f,.1f)+delta,new(1,.2f,-.3f))>1e-6f)throw new Exception("Root translation mapping");
  bool bad=false;try{Translation(new(float.NaN,0,0),Vector3.Zero);}catch(InvalidDataException){bad=true;}if(!bad)throw new Exception("Nonfinite driver accepted");
  bad=false;try{Curve(new GrannyCurveInfo{Dimension=3,FormatName="D3K16uC16u",Controls=new[]{1f,2f,3f},SourceControlsSection=0,SourceControlsOffset=1});}catch(InvalidDataException){bad=true;}if(!bad)throw new Exception("Packed curve accepted");
  Console.WriteLine("PASS: driver root-space translation and unsupported-curve guards");
 }
}
