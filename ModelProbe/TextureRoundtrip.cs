using System.IO.Compression;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text.Json;
using ForzaTools.Bundles;
using ForzaTools.Bundles.Blobs;
using ForzaTools.Bundles.Metadata;
using DurangoTypes;
public static class TextureRoundtrip {
public static unsafe void Run(string nativeZip,string donorZip,string output,string runtime,string nativeEntry="Textures/AO/hood_a_AO.swatchbin",string donorEntry="Textures/AO/hood_a_AO.swatchbin",bool resizeTemplate=false){
 if(Directory.Exists(output))throw new IOException("Output exists");Directory.CreateDirectory(output);
 Bundle Read(string zip,string entry){using var z=ZipFile.OpenRead(zip);var e=z.Entries.Single(e=>e.FullName.Equals(entry,StringComparison.OrdinalIgnoreCase));using var ms=new MemoryStream();using(var f=e.Open())f.CopyTo(ms);ms.Position=0;var b=new Bundle();b.Load(ms);return b;}
 var native=Read(nativeZip,nativeEntry);var donor=Read(donorZip,donorEntry);var nb=native.Blobs.OfType<TextureContentBlob>().Single();var db=donor.Blobs.OfType<TextureContentBlob>().Single();
 var nh=nb.Metadatas.OfType<TextureContentHeaderMetadata>().Single();nh.ParseWithBlobVersion(nb.VersionMajor,nb.VersionMinor);var dh=db.Metadatas.OfType<TextureContentHeaderMetadata>().Single();dh.ParseWithBlobVersion(db.VersionMajor,db.VersionMinor);
 var n=nh.DurangoHeader??throw new InvalidDataException("Native header missing");var d=dh.PCHeader??throw new InvalidDataException("PC header missing");
 if(d.Slices.Count!=1||dh.PCHeader.Transcoding!=0)throw new InvalidDataException("Single non-transcoded PC slice required");bool sameDimensions=n.Width==d.Width&&n.Height==d.Height&&n.NumMips==d.NumMips;if(!sameDimensions&&!resizeTemplate)throw new InvalidDataException("Dimensions/mips must match target template");if(resizeTemplate){n.Width=checked((ushort)d.Width);n.Height=checked((ushort)d.Height);n.NumMips=d.NumMips;n.TileRelativeWidth=checked((ushort)d.Width);n.TileRelativeHeight=checked((ushort)d.Height);n.TileRelativeDepth=1;n.TileRelativeMipLevels=d.NumMips;n.TileRelativeMipOffset=0;}
 int encoding=(int)d.Slices[0].Encoding;int format=encoding switch{19=>61,3=>80,5=>83,9=>98,_=>throw new InvalidDataException("Unsupported source encoding")};bool compareNative=sameDimensions&&n.Encoding==encoding;n.Encoding=(byte)encoding;
 n.Transcoding=0;n.EncodedColorProfile=(byte)d.EncodedColorProfile;n.TargetColorProfile=(byte)d.TargetColorProfile;n.Domain=(byte)d.Domain;n.IsPremultipliedAlpha=d.IsPremultipliedAlpha;
 NativeLibrary.Load(Path.GetFullPath(Path.Combine(runtime,"kernelx.dll")));var lib=NativeLibrary.Load(Path.GetFullPath(Path.Combine(runtime,"xg_x.dll")));
 var create=(delegate* unmanaged<XG_TEXTURE2D_DESC*,XGTextureAddressComputer**,int>)NativeLibrary.GetExport(lib,"XGCreateTexture2DComputer");
 XG_TEXTURE2D_DESC desc=default;desc.Width=n.Width;desc.Height=n.Height;desc.MipLevels=n.NumMips;desc.ArraySize=1;desc.Format=(XG_FORMAT)format;desc.SampleDesc.Count=1;desc.BindFlags=8;desc.TileMode=n.TileMode;
 XGTextureAddressComputer* computer=null;int hr=create(&desc,&computer);if(hr!=0||computer==null)throw new InvalidDataException($"XG create failed {hr:X8}");
 var methods=(void**)computer->vt;var layout=Marshal.AllocHGlobal(128*1024);new Span<byte>((void*)layout,128*1024).Clear();
 hr=((delegate* unmanaged<XGTextureAddressComputer*,void*,int>)methods[2])(computer,(void*)layout);if(hr!=0)throw new InvalidDataException("Layout query failed");var size=*(ulong*)layout;Marshal.FreeHGlobal(layout);
 var tile=(delegate* unmanaged<XGTextureAddressComputer*,byte*,uint,uint,byte*,uint,uint,int>)methods[5];
 var detile=(delegate* unmanaged<XGTextureAddressComputer*,byte*,uint,uint,byte*,uint,uint,int>)methods[6];if(compareNative&&size!=(ulong)nb.Data.Length)throw new InvalidDataException($"XG layout {size} differs from native payload {nb.Data.Length}");
 byte[] tiled=new byte[(int)size];var rows=new List<object>();int differences=0;uint w=d.Width,h=d.Height;
 fixed(byte* target=tiled)fixed(byte* reference=nb.Data){
 for(uint mip=0;mip<d.NumMips;mip++){
 uint pitch=encoding==19?w:Math.Max(1,(w+3)/4)*(encoding==3?8u:16u);uint rowCount=encoding==19?h:Math.Max(1,(h+3)/4);int length=checked((int)(pitch*rowCount));var info=d.Slices[0].Mips[(int)mip];if(info.BlobSize<length||info.BlobOffset+length>db.Data.Length)throw new InvalidDataException("Source mip bounds invalid");var linear=db.Data.AsSpan((int)info.BlobOffset,length).ToArray();var back=new byte[length];var baseline=new byte[length];
 fixed(byte* source=linear)fixed(byte* check=back)fixed(byte* old=baseline){
 hr=tile(computer,target,0,mip,source,pitch,0);if(hr!=0)throw new InvalidDataException($"Tile failed {hr:X8}");
 hr=detile(computer,check,0,mip,target,pitch,0);if(hr!=0||!back.SequenceEqual(linear))throw new InvalidDataException("Tile/detile did not preserve pixels");
 hr=compareNative?detile(computer,old,0,mip,reference,pitch,0):0;if(hr!=0)throw new InvalidDataException("Reference detile failed");
 }
 int diff=compareNative?linear.Zip(baseline).Count(p=>p.First!=p.Second):0;differences+=diff;rows.Add(new{mip,width=w,height=h,bytes=length,roundtripExact=true,differentPixelsFromNative=diff,sha256=Convert.ToHexString(SHA256.HashData(linear))});w=Math.Max(1,w/2);h=Math.Max(1,h/2);
 }}
 n.Id=new Guid(SHA256.HashData(tiled).AsSpan(0,16));nb.Data=tiled;
 var path=Path.Combine(output,"converted.swatchbin");using(var f=File.Create(path))native.SerializeConverted(f);
 var reopened=new Bundle();using(var f=File.OpenRead(path))reopened.Load(f);if(!reopened.Blobs.OfType<TextureContentBlob>().Single().Data.SequenceEqual(tiled))throw new InvalidDataException("Saved texture payload changed");
 ((delegate* unmanaged<XGTextureAddressComputer*,uint>)((void**)computer->vt)[1])(computer);
 File.WriteAllText(Path.Combine(output,"validation.json"),JsonSerializer.Serialize(new{status="offline_roundtrip_verified_not_deployed",encoding,dxgiFormat=format,nativeEncodingMatches=compareNative,width=d.Width,height=d.Height,mips=d.NumMips,tiledBytes=size,differentPixelsFromNative=differences,rows,scope="single converted texture; native shader retained; no shader port"},new JsonSerializerOptions{WriteIndented=true}));
}
}

