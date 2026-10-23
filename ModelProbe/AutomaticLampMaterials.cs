using System.IO.Compression;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;
public static class AutomaticLampMaterials {
 static string Shader(MaterialBlob m)=>m.Bundle?.Blobs.OfType<MaterialResourceBlob>().FirstOrDefault()?.Path.Replace('\\','/').ToLowerInvariant()??"";
 static IEnumerable<ShaderParameter> P(MaterialBlob m)=>m.Bundle?.Blobs.OfType<MaterialShaderParameterBlob>().SelectMany(p=>p.Parameters)??Enumerable.Empty<ShaderParameter>();
 public static int? Map(int state,string path)=>state switch{0=>0,17=>17,1 when path.Contains("taillight",StringComparison.OrdinalIgnoreCase)=>1,15=>37,71=>37,_=>null};
 public static void Test(){if(Map(15,"generic")!=37||Map(71,"generic")!=37||Map(0,"generic")!=0||Map(1,"taillight")!=1||Map(1,"headlight")!=null||Map(70,"taillight")!=null||Map(69,"headlight")!=null)throw new Exception("Lamp semantic boundary");SyntheticRoundtrip();Console.WriteLine("PASS: known lamp roles, masked-channel refusal, staged material/draw roundtrip and geometry preservation");}

 static void SyntheticRoundtrip(){
  string root=Path.Combine(Path.GetTempPath(),"fp-lamp-test-"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(root);
  try{
   Bundle Model(bool native){var b=new Bundle{VersionMajor=1};var m=new MaterialBlob{Tag=Bundle.TAG_BLOB_MaterialInstance,VersionMajor=1,Bundle=new Bundle{VersionMajor=1}};m.Metadatas.Add(new IdentifierMetadata{Tag=BundleMetadata.TAG_METADATA_Identifier,Id=0});m.Bundle.Blobs.Add(new MaterialResourceBlob{Tag=Bundle.TAG_BLOB_MaterialResource,VersionMajor=1,Path=native?"game:/materials/gls_lightbulb.materialbin":"game:/materials/lamp/emitter_ch1.materialbin"});var ps=new MaterialShaderParameterBlob{Tag=Bundle.TAG_BLOB_MaterialShaderParameter,VersionMajor=1};ps.Parameters.Add(new ShaderParameter{VersionMajor=1,NameHash=native?0x493073A0u:0x10B89985u,Type=ShaderParameterType.Int,Value=native?37:15});m.Bundle.Blobs.Add(ps);b.Blobs.Add(m);  var vb=new VertexBufferBlob{Tag=Bundle.TAG_BLOB_VertexBuffer,VersionMajor=1};vb.Metadatas.Add(new IdentifierMetadata{Tag=BundleMetadata.TAG_METADATA_Identifier,Id=0});var points=new[]{System.Numerics.Vector3.Zero,System.Numerics.Vector3.Zero+new System.Numerics.Vector3(.1f,0,0),System.Numerics.Vector3.Zero+new System.Numerics.Vector3(0,.1f,0)};vb.Header.SetRawData(points.SelectMany(v=>new[]{v.X,v.Y,v.Z}).SelectMany(BitConverter.GetBytes).ToArray(),3,12);b.Blobs.Add(vb);
  var ib=new IndexBufferBlob{Tag=Bundle.TAG_BLOB_IndexBuffer,VersionMajor=1};ib.Metadatas.Add(new IdentifierMetadata{Tag=BundleMetadata.TAG_METADATA_Identifier,Id=1});var indexBytes=new byte[]{0,0,0,0,1,0,0,0,2,0,0,0};ib.Header.SetRawData(indexBytes,3,4);b.Blobs.Add(ib);
  var layout=new VertexLayoutBlob{Tag=Bundle.TAG_BLOB_VertexLayout,VersionMajor=1};layout.Metadatas.Add(new IdentifierMetadata{Tag=BundleMetadata.TAG_METADATA_Identifier,Id=0});layout.SemanticNames.Add("POSITION");layout.Elements.Add(new ForzaTools.Bundles.Blobs.D3D12_INPUT_LAYOUT_DESC{SemanticNameIndex=0,InputSlot=0,Format=(ForzaTools.Shared.DXGI_FORMAT)6,AlignedByteOffset=0});b.Blobs.Add(layout);
  var mesh=new MeshBlob{Tag=Bundle.TAG_BLOB_Mesh,VersionMajor=1,VersionMinor=7,TexCoordTransforms=new System.Numerics.Vector4[5],MaterialId=0,RigidBoneIndex=0,IndexBufferIndex=1,IndexCount=3,VertexLayoutIndex=0,Is32BitIndices=true,IsNotShadow=true};mesh.VertexBuffers.Add(new MeshBlob.VertexBufferUsage{Index=0,InputSlot=0,Stride=12});b.Blobs.Add(mesh);
mesh.IsOpaque=!native;mesh.IsTransparent=native;return b;}
   string rel="scene/exterior/lamp.modelbin",sourceZip=Path.Combine(root,"source.zip"),nativeZip=Path.Combine(root,"native.zip"),own=Path.Combine(root,"own");
   foreach(var pair in new[]{(sourceZip,false),(nativeZip,true)}){using var z=ZipFile.Open(pair.Item1,ZipArchiveMode.Create);using var f=z.CreateEntry(rel).Open();using var memory=new MemoryStream();Model(pair.Item2).SerializeConverted(memory);f.Write(memory.ToArray());}
   var local=Path.Combine(own,"source_shell",rel);Directory.CreateDirectory(Path.GetDirectoryName(local));using(var f=File.Create(local))Model(false).SerializeConverted(f);
   string output=Path.Combine(root,"output");Stage(sourceZip,nativeZip,own,output);using var read=File.OpenRead(Path.Combine(output,"source_shell",rel));var check=VisualRefinement.Read(read);var material=check.Blobs.OfType<MaterialBlob>().Single();if(MaterialBindings.Id(material)!=0||!Shader(material).EndsWith("/gls_lightbulb.materialbin")||!check.Blobs.OfType<MeshBlob>().Single().IsTransparent)throw new Exception("Lamp material/draw staging failed");using var report=JsonDocument.Parse(File.ReadAllText(Path.Combine(output,"report.json")));if(report.RootElement.GetProperty("changed").GetArrayLength()!=1)throw new Exception("Lamp staging report incomplete");
  }finally{Directory.Delete(root,true);}
 }
 static string Geometry(Bundle b)=>NativeWindowRecovery.Geometry(b);
 public static void Stage(string sourceZip,string nativeZip,string own,string output){
  if(Directory.Exists(output))throw new IOException("Fresh lamp staging required");Directory.CreateDirectory(output);
  using var source=ZipFile.OpenRead(sourceZip);using var native=ZipFile.OpenRead(nativeZip);var templates=new Dictionary<int,(MaterialBlob material,MeshBlob draw)>();
  foreach(var e in native.Entries.Where(e=>e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase))){var b=VisualRefinement.Entry(native,e.FullName);foreach(var m in b.Blobs.OfType<MaterialBlob>().Where(m=>Shader(m).EndsWith("/gls_lightbulb.materialbin"))){var state=P(m).SingleOrDefault(p=>p.NameHash==0x493073A0)?.Value;var draw=b.Blobs.OfType<MeshBlob>().FirstOrDefault(d=>d.MaterialId==MaterialBindings.Id(m)&&d.IsNotShadow);if(state is int v&&draw!=null)templates.TryAdd(v,(m,draw));}}
  var changed=new List<object>();var unsupported=new List<object>();
  foreach(var e in source.Entries.Where(e=>e.FullName.EndsWith(".modelbin",StringComparison.OrdinalIgnoreCase))){string rel=NativeWindowRecovery.SafeRelative(e.FullName);var src=VisualRefinement.Entry(source,e.FullName);var emitters=src.Blobs.OfType<MaterialBlob>().Where(m=>Shader(m).Contains("/lamp/emitter")).ToArray();if(emitters.Length==0)continue;
   foreach(var prefix in new[]{"source_shell","source_upgrades"}){string file=Path.Combine(own,prefix,rel);if(!File.Exists(file))continue;Bundle b;using(var f=File.OpenRead(file))b=VisualRefinement.Read(f);var before=Geometry(b);int count=0;
    foreach(var sm in emitters){short id=MaterialBindings.Id(sm);var state=P(sm).SingleOrDefault(p=>p.NameHash==0x10B89985)?.Value;var mapped=state is int v?Map(v,rel):null;int at=b.Blobs.FindIndex(x=>x is MaterialBlob m&&MaterialBindings.Id(m)==id);
     if(at<0||!mapped.HasValue||!templates.TryGetValue(mapped.Value,out var template)){unsupported.Add(new{model=rel,material=id,sourceState=state,reason="Unknown/multifunction source role or selected donor template unavailable"});continue;}
     var replacement=MaterialBindings.CloneWithId(template.material,id);var name=((MaterialBlob)b.Blobs[at]).Metadatas.OfType<NameMetadata>().FirstOrDefault();var rn=replacement.Metadatas.OfType<NameMetadata>().FirstOrDefault();if(name!=null&&rn!=null)rn.Name=name.Name;
     b.Blobs[at]=replacement;foreach(var d in b.Blobs.OfType<MeshBlob>().Where(d=>d.MaterialId==id&&d.IsNotShadow)){d.IsOpaque=template.draw.IsOpaque;d.IsTransparent=template.draw.IsTransparent;d.IsDecal=template.draw.IsDecal;d.IsAlphaToCoverage=template.draw.IsAlphaToCoverage;d.BucketOrder=template.draw.BucketOrder;}count++;changed.Add(new{model=rel,prefix,material=id,sourceState=state,nativeState=mapped.Value});
    }
    if(count==0)continue;if(!before.SequenceEqual(Geometry(b)))throw new InvalidDataException("Lamp adaptation changed geometry");MaterialBindings.Validate(b);string dest=Path.Combine(output,prefix,rel);Directory.CreateDirectory(Path.GetDirectoryName(dest));using(var f=File.Create(dest))b.SerializeConverted(f);using(var f=File.OpenRead(dest)){var check=VisualRefinement.Read(f);MaterialBindings.Validate(check);if(!before.SequenceEqual(Geometry(check)))throw new InvalidDataException("Lamp geometry serialization differs");}
   }
  }
  File.WriteAllText(Path.Combine(output,"report.json"),JsonSerializer.Serialize(new{status="KNOWN_SOURCE_LAMP_ROLES_NATIVE_MATERIAL_APPROXIMATION_RUNTIME_UNPROVEN",changed,unsupported,limits="Selected donor bulb templates/textures/colours; source masked multifunction emitters and independent indicator masks not translated. Projector positions/rig remain native."},new JsonSerializerOptions{WriteIndented=true}));
 }
}
