"""Read-only roster planning. No automatic whole-roster conversion or installation."""
from pathlib import Path
import hashlib,sqlite3,json
from contextlib import closing
MOUNT='Anthem_1.0.0.64_x64__8wekyb3d8bbwe/Mount'
MODES={'add':'Add alongside FH2','merge':'Merge matching cars','replace':'Replace visible roster'}

def locate(path):
 p=Path(path).resolve()
 candidates=[p,p/'azimuth-windows']
 matches=[r for r in candidates if (r/'azimuth.exe').is_file() and (r/MOUNT/'media/stripped/gamedbRC.slt').is_file()]
 if len(matches)!=1:raise ValueError('Choose a single extracted FH2 installation containing azimuth.exe')
 return matches[0]

def cars(path):
 with closing(sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)) as c:
  rows=c.execute('SELECT Id,MediaName,Year FROM Data_Car ORDER BY MediaName').fetchall()
 return [dict(id=r[0],media=r[1],year=r[2]) for r in rows]

def plan(game,source_db,selected,mode):
 if mode not in MODES:raise ValueError('Unknown roster mode')
 root=locate(game);mount=root/MOUNT;overlay=mount/'mediapc/stripped/gamedbRC.slt';db=overlay if overlay.is_file() else mount/'media/stripped/gamedbRC.slt'
 source=cars(source_db);native=cars(db);index={}
 for row in native:index.setdefault(row['media'].casefold(),[]).append(row)
 wanted=set(selected);available={r['media'] for r in source}
 if not wanted:raise ValueError('Select at least one source car')
 if wanted-available:raise ValueError('Selected source identity missing')
 operations=[]
 for row in source:
  if row['media'] not in wanted:continue
  matches=index.get(row['media'].casefold(),[])
  action='ADD_SEPARATE_IDENTITY' if mode=='add' or not matches else 'REPLACE_MATCHED_IDENTITY'
  operations.append(dict(source=row,matches=matches,action=action,status='REQUIRES_VERIFIED_CONVERSION' if len(matches)<=1 else 'BLOCKED_AMBIGUOUS_MATCH'))
 return dict(schemaVersion=1,status='PREVIEW_ONLY',mode=mode,gameRoot=str(root),baselineDatabase=str(db),baselineSHA256=hashlib.sha256(db.read_bytes()).hexdigest(),sourceDatabase=str(Path(source_db).resolve()),sourceSHA256=hashlib.sha256(Path(source_db).read_bytes()).hexdigest(),nativeCars=len(native),selectedCars=len(operations),operations=operations,hideNativeRoster=mode=='replace',installationReady=False,blockers=['Whole-roster conversion and merge/replace installation are not implemented.','Each selected car needs a validated conversion package.']+([] if overlay.is_file() else ['Stock installation needs a reversible mod-overlay bootstrap.']),limits=['Replace means hiding native roster choices, not deleting required native assets.','Matching uses exact MediaName ignoring case; model/year changes need explicit review.','No game files or saves are changed by preview/export.'])
