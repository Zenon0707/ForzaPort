using System.Numerics;
using ForzaTools.Bundles.Blobs;

// Deliberate semantic pairs, not positional/size matching. Newer PBR finishes remain approximations.
public static class SurfaceSemantics {
 public static uint? NativeTexture(uint source)=>source switch{0x810E7224=>0x6DD98CD9,0xF9E8078D=>0x8C658791,0x698CA64F=>0x57D9D49E,0xA91F5977=>0x7E4A41E1,_=>null};
 public static int Tint(IEnumerable<ShaderParameter> source,IEnumerable<ShaderParameter> target){
  var rows=source.Where(p=>(p.NameHash==0x73A9E2DF||p.NameHash==0x53A946B6)&&p.Value is Vector4).ToArray();
  if(rows.Length==0)return 0;if(rows.Length!=1)throw new InvalidDataException("Ambiguous source finish tint");
  var c=(Vector4)rows[0].Value;
  if(!float.IsFinite(c.X)||!float.IsFinite(c.Y)||!float.IsFinite(c.Z)||c.X<0||c.Y<0||c.Z<0||c.X>1||c.Y>1||c.Z>1)throw new InvalidDataException("Unsupported source finish tint");
  var targets=target.Where(p=>(p.NameHash==0xF51639BE||p.NameHash==0xEF5CCE09||p.NameHash==0x76BEA808)&&p.Type==ShaderParameterType.Color&&p.Value is Vector4).ToArray();
  foreach(var p in targets){var old=(Vector4)p.Value;p.Value=new Vector4(c.X,c.Y,c.Z,old.W);}
  return targets.Length;
 }
 public static void Test(){
  var source=new[]{new ShaderParameter{NameHash=0x73A9E2DF,Type=ShaderParameterType.Color,Value=new Vector4(.2f,.3f,.4f,0)}};
  var target=new[]{new ShaderParameter{NameHash=0xEF5CCE09,Type=ShaderParameterType.Color,Value=Vector4.One},new ShaderParameter{NameHash=0x938926B0,Type=ShaderParameterType.Vector,Value=Vector4.One}};
  if(Tint(source,target)!=1||(Vector4)target[0].Value!=new Vector4(.2f,.3f,.4f,1)||(Vector4)target[1].Value!=Vector4.One)throw new Exception("Tint/alpha/reflection isolation");
  if(NativeTexture(0x698CA64F)!=0x57D9D49E||NativeTexture(123)!=null)throw new Exception("Texture semantic guard");
  source[0].Value=new Vector4(float.NaN,0,0,0);bool rejected=false;try{Tint(source,target);}catch(InvalidDataException){rejected=true;}if(!rejected)throw new Exception("Nonfinite finish accepted");
  Console.WriteLine("PASS: tint preserves opacity and reflection, known texture pairs only, nonfinite rejection");
 }
}
