"""Source engine labels and deterministic native sound approximation are separate identities."""
import re

def family(media):
 # Strip release year and special-edition postfixes, retaining the engine/car family.
 value=re.sub(r'_\d\d$','',media).lower()
 return re.sub(r'[^a-z0-9]','',value).replace('gtrvspecii','gtr').replace('rzhe','rz')

def choose_sound(engine,native):
 rows=[dict(r) for r in native.execute('select * from Data_Engine where ConfigID=? and CylinderID=?',(engine['ConfigID'],engine['CylinderID']))]
 if not rows:raise NotImplementedError('No native engine with compatible layout/cylinder metadata')
 def score(r):
  a,b=engine['MediaName'].lower(),r['MediaName'].lower();f,g=family(a),family(b)
  exact=int(a==b);samefamily=int(f==g);asp=int(engine['AspirationID_Stock']==r['AspirationID_Stock']);make=int(a.split('_')[0]==b.split('_')[0])
  # Requested broad V6 approximation: Nissan rather than first VW entry.
  preferred=int(engine['ConfigID']==1 and engine['CylinderID']==3 and b.startswith('nis_'))
  return (exact,samefamily,preferred,asp,make,-r['EngineID'])
 selected=max(rows,key=score)
 return dict(sourceEngine=engine['EngineID'],label=engine['EngineName'] or engine['MediaName'],sourceMedia=engine['MediaName'],nativeMedia=selected['MediaName'],nativeEngine=selected['EngineID'],status='NATIVE_APPROXIMATION',policy='exact media, normalized family, V6 Nissan preference, aspiration, manufacturer; deterministic tie-break',limits='Audio bank selection only; no source sample or upgrade-channel port')

def apply_identity(source,native,target,mapping):
 report=[]
 for sid,tid in mapping.items():
  engine=dict(source.execute('select * from Data_Engine where EngineID=?',(int(sid),)).fetchone());sound=choose_sound(engine,native)
  target.execute('update Data_Engine set EngineName=?,MediaName=? where EngineID=?',(sound['label'],sound['nativeMedia'],int(tid)));report.append(sound|dict(targetEngine=int(tid)))
 return report
