"""Read-only native audio matching. Does not decrypt, upload or install sound banks."""
import argparse,json,sqlite3
from pathlib import Path
from contextlib import closing
from audio_adapter import choose_sound

def report(source,native,car):
 source.row_factory=native.row_factory=sqlite3.Row
 if source.execute('select 1 from Data_Car where Id=?',(car,)).fetchone() is None:raise ValueError('Source car does not exist')
 engines=source.execute('select e.* from Data_Engine e join List_UpgradeEngine u on u.EngineID=e.EngineID where u.Ordinal=?',(car,)).fetchall();rows=[]
 for engine in engines:
  try:rows.append(choose_sound(dict(engine),native))
  except NotImplementedError as e:rows.append(dict(sourceEngine=engine['EngineID'],status='UNSUPPORTED',reason=str(e)))
 if not engines:rows.append(dict(status='UNSUPPORTED',reason='No combustion engine owners; inspect motor topology separately before selecting native motor audio.'))
 return dict(sourceCar=car,choices=rows,limits=['Recommendations only; no bank conversion or audible validation.','Selected database rows do not prove that a bank is available in an installation.'])
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['source','native','output']:p.add_argument('--'+key,required=True)
 p.add_argument('--car',type=int,required=True);a=p.parse_args()
 out=Path(a.output)
 if out.resolve() in [Path(a.source).resolve(),Path(a.native).resolve()]:raise ValueError('Output cannot overwrite input')
 with closing(sqlite3.connect(Path(a.source).resolve().as_uri()+'?mode=ro',uri=True)) as s,closing(sqlite3.connect(Path(a.native).resolve().as_uri()+'?mode=ro',uri=True)) as n:r=report(s,n,a.car)
 out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(r,indent=2));print('Audio recommendations saved; no banks changed')
