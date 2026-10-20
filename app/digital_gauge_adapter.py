"""Translate a source cockpit XAML against an observed native FH2 UI contract; no installation."""
import re,xml.etree.ElementTree as ET
from pathlib import PurePosixPath
P="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
X="http://schemas.microsoft.com/winfx/2006/xaml"
LOCAL="clr-namespace:ForzaUI"

def adapt_xml(data,source_media,target_media,contract):
 if not all(re.fullmatch(r"[A-Za-z0-9_]+",v) for v in [source_media,target_media]):raise ValueError("Unsafe media identity")
 root=ET.fromstring(data);changed=0;dependencies={};names=set();targets=[]
 for prefix,uri in [("",P),("x",X),("local",LOCAL),("d","http://schemas.microsoft.com/expression/blend/2008"),("mc","http://schemas.openxmlformats.org/markup-compatibility/2006")]:ET.register_namespace(prefix,uri)
 for element in root.iter():
  for key in list(element.attrib):
   if key.startswith('{http://schemas.microsoft.com/expression/blend/2008}') or key=='{http://schemas.openxmlformats.org/markup-compatibility/2006}Ignorable':del element.attrib[key]
  tag=element.tag.rsplit("}",1)[-1]
  if tag.startswith("FastTextBlock"):
   tag=tag.replace("FastTextBlock","TextBlock",1);element.tag="{"+P+"}"+tag;changed+=1
  if tag not in contract["tags"]:raise ValueError("Unsupported native UI element: "+tag)
  name=element.get("{"+X+"}Name")
  if name:
   if name in names:raise ValueError("Duplicate gauge target name")
   names.add(name)
  if "Storyboard.TargetName" in element.attrib:targets.append(element.attrib["Storyboard.TargetName"])
  for key,value in list(element.attrib.items()):
   if "FastTextBlock" in value:element.set(key,value.replace("local:FastTextBlock","TextBlock"))
   if value.startswith("{Binding") and value not in contract["bindings"]:raise ValueError("Unsupported native gauge binding: "+value)
  if tag=="DigitalGaugeConfig":
   extra={k for k in element.attrib if not k.startswith("{")}-set(contract["configAttributes"])
   if extra:raise ValueError("Unsupported native gauge configuration: "+str(sorted(extra)))
  if "Source" in element.attrib:
   value=element.attrib["Source"].replace("\\","/")
   prefix="game:/media/cars/"+source_media+"/"
   if not value.lower().startswith(prefix.lower()):raise ValueError("Nonlocal or unresolved gauge image")
   relative=value[len(prefix):];path=PurePosixPath(relative)
   if path.is_absolute() or ".." in path.parts or ":" in relative:raise ValueError("Unsafe gauge image path")
   swatch=str(path.with_suffix(".swatchbin"));dependencies[swatch.lower()]=swatch
   element.set("Source","game:/media/cars/"+target_media+"/"+relative)
 missing=set(targets)-names
 if missing:raise ValueError("Missing storyboard target: "+str(sorted(missing)))
 root.set("{"+X+"}Class","ForzaUI."+target_media)
 return ET.tostring(root,encoding="utf-8",xml_declaration=True),dict(status="STAGED_NATIVE_GAUGE_LAYOUT_RUNTIME_UNPROVEN",translatedFastTextElements=changed,imageDependencies=list(dependencies.values()),storyboardTargets=len(targets),bindings=sorted({value for element in root.iter() for value in element.attrib.values() if value.startswith("{Binding")}),limitations="Native-compatible source layout; rendered fit, fonts and runtime updates require gameplay testing")
