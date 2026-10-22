"""Apply a bank-backed native sound approximation to an isolated stock engine/motor."""
from pathlib import Path
import sqlite3,hashlib
from audio_adapter import choose_sound
from stock_adapter import one

def adapt(source,native,target,sid,tid,mount):
 source.row_factory=native.row_factory=target.row_factory=sqlite3.Row
 banks={p.stem[3:].lower():p for p in (Path(mount)/'media/audio/fmodanthem/durango').glob('PG_*.bank')}
 engines=source.execute('select e.* from Data_Engine e join List_UpgradeEngine u on u.EngineID=e.EngineID where u.Ordinal=? and u.IsStock=1',(sid,)).fetchall()
 motors=source.execute('select * from List_UpgradeMotor where Ordinal=? and IsStock=1',(sid,)).fetchall()
 if engines and motors:raise NotImplementedError('Hybrid sound requires a dedicated policy')
 if len(engines)==1:
  choice=one(target,'select EngineID from List_UpgradeEngine where Ordinal=? and IsStock=1',(tid,))
  if target.execute('select count(distinct Ordinal) from List_UpgradeEngine where EngineID=?',(choice['EngineID'],)).fetchone()[0]!=1:raise ValueError('Shared stock engine audio owner')
  try:report=choose_sound(dict(engines[0]),native,set(banks))
  except NotImplementedError:
   foundation=one(target,'select * from Data_Engine where EngineID=?',(choice['EngineID'],))
   from engine_compatibility import cylinder_approximation
   proof=cylinder_approximation(source,target,dict(engines[0]),foundation)
   report=choose_sound(foundation,native,set(banks));report.update(status='NATIVE_CYLINDER_AUDIO_APPROXIMATION',sourceEngine=engines[0]['EngineID'],sourceMedia=engines[0]['MediaName'],approximation=proof)
  media=report['nativeMedia']
  target.execute('update Data_Engine set MediaName=?,EngineName=? where EngineID=?',(media,report['label'],choice['EngineID']))
 elif not engines and len(motors)==1:
  row=one(target,'select m.* from Data_Motor m join List_UpgradeMotor u on u.MotorID=m.MotorID where u.Ordinal=? and u.IsStock=1',(tid,))
  media=row['MediaName'];report=dict(status='NATIVE_MOTOR_AUDIO_RETAINED',nativeMedia=media,limits='No source EV sample conversion; native motor bank retained.')
 else:raise NotImplementedError('Ambiguous or missing stock audio topology')
 if media.lower() not in banks:raise ValueError('Selected native audio bank unavailable: '+media)
 bank=banks[media.lower()];report.update(sourceCar=sid,targetCar=tid,bank=bank.relative_to(mount).as_posix(),bankSHA256=hashlib.sha256(bank.read_bytes()).hexdigest(),runtime='Audible quality and routing require gameplay validation')
 return report
