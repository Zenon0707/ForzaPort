"""Copy supported root-attached source cockpit locators into a native template.

Preserves native GUIDs, upgrade metadata and every unrelated locator. This moves
cameras and interaction anchors only; driver clips and display bindings are separate.
"""
import json,math,re,zipfile
from pathlib import Path

NAMES={"carLocator_dashboard","carLocator_seatCamLF","carLocator_seatCamRF","carLocator_steeringWheel"}
BLOCK=re.compile(r"<Locator\b[^>]*>.*?</Locator>",re.S)
TRANSFORM=re.compile(r"<SceneTransform\b[^>]*?/>")

def inventory(text):
 result={}
 for match in BLOCK.finditer(text):
  block=match.group();name=re.findall(r'<Name value="([^"]+)"',block)
  if len(name)!=1 or name[0] not in NAMES:continue
  if name[0] in result:raise ValueError("Ambiguous cabin locator")
  transforms=list(TRANSFORM.finditer(block))
  if len(transforms)!=1 or len(re.findall(r'<AttachToBone BoneName="<root>" Snap="0"\s*/>',block))!=1:
   raise ValueError("Cabin locator requires one root transform")
  transform=transforms[0].group();attributes=re.findall(r'value\._([1-4][1-4])="([^"]+)"',transform)
  if len(attributes)!=16 or len(dict(attributes))!=16:raise ValueError("Invalid locator matrix")
  values={k:float(v) for k,v in attributes}
  if not all(math.isfinite(v) for v in values.values()):raise ValueError("Nonfinite locator matrix")
  if any(abs(values[k])>1e-5 for k in ("14","24","34")) or abs(values["44"]-1)>1e-5:
   raise ValueError("Nonaffine locator matrix")
  if any(abs(values[k])>5 for k in ("41","42","43")):raise ValueError("Unbounded cabin position")
  # Source and target locators must retain rigid, orthonormal axes.
  axes=[[values[str(i)+str(j)] for j in range(1,4)] for i in range(1,4)]
  if any(abs(sum(a*b for a,b in zip(axes[i],axes[j]))-int(i==j))>1e-3 for i in range(3) for j in range(3)):
   raise ValueError("Nonrigid cabin axes")
  result[name[0]]=(match,transforms[0],values)
 return result

def translate(native,source):
 target=inventory(native);origin=inventory(source);rows=[]
 def replace(match):
  block=match.group();names=re.findall(r'<Name value="([^"]+)"',block)
  if not names or names[0] not in target or names[0] not in origin:return block
  name=names[0];_,old,before=target[name];source_match,new,after=origin[name]
  if before==after:return block
  delta=[after[k]-before[k] for k in ("41","42","43")]
  if math.sqrt(sum(v*v for v in delta))>2:raise ValueError("Cabin locator displacement too large")
  rows.append(dict(name=name,before=[before[k] for k in ("41","42","43")],after=[after[k] for k in ("41","42","43")]))
  return block[:old.start()]+new.group()+block[old.end():]
 result=BLOCK.sub(replace,native);validate_revision(native,result)
 return result,rows

def validate_revision(before,after):
 # Strip only supported transforms; anything else changing is refused.
 def strip(text):
  found=inventory(text)
  for match,transform,_ in sorted(found.values(),key=lambda row:row[0].start(),reverse=True):
   start=match.start()+transform.start();end=match.start()+transform.end()
   text=text[:start]+"<SceneTransform/>"+text[end:]
  return text
 if strip(before)!=strip(after):raise ValueError("Unrelated locator content changed")

def stage(source,own,output):
 source,own,output=map(Path,(source,own,output));path=own/"Locators.xml"
 if not path.is_file():return dict(status="UNIMPLEMENTED",reason="Native locator template absent")
 with zipfile.ZipFile(source) as archive:
  matches=[n for n in archive.namelist() if n.lower()=="locators.xml"]
  if not matches:return dict(status="UNIMPLEMENTED",reason="Source locators absent")
  if len(matches)!=1:raise ValueError("Ambiguous source locator file")
  raw=archive.read(matches[0]).decode("utf-8-sig")
 original=path.read_bytes();bom=original.startswith(b"\xef\xbb\xbf");native=original.decode("utf-8-sig")
 converted,rows=translate(native,raw)
 if not rows:return dict(status="UNCHANGED",locators=[])
 if output.exists():raise FileExistsError(output)
 output.mkdir(parents=True);data=(b"\xef\xbb\xbf" if bom else b"")+converted.encode("utf-8")
 (output/"Locators.xml").write_bytes(data)
 report=dict(status="STAGED_SOURCE_CABIN_LOCATORS_RUNTIME_UNPROVEN",locators=rows,
             limitations=["Driver Hips/hand animations remain donor-derived", "Camera offsets in the database and display controllers are not changed"])
 (output/"report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
 return report
