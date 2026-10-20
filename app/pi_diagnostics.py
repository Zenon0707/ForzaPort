"""Read-only PI provenance. Catalogue translation is not a physics calculation."""
import argparse,json,math,sqlite3
from pathlib import Path

def classes(db):
    rows=[dict(zip([c[0] for c in cursor.description],r)) for cursor in [db.execute('SELECT * FROM CarClasses')] for r in cursor]
    result=[]
    for row in rows:
        label=row.get('BadgeTexturePathPrefix',row.get('Label',row.get('DisplayName')))
        boundary=row.get('MaxPerformanceIndex',row.get('Boundary'))
        if not isinstance(label,str) or not label.startswith('CLASS_'):raise ValueError('Unrecognized class label')
        if not isinstance(boundary,(float,int)) or not math.isfinite(boundary) or boundary<=0:raise ValueError('Invalid class boundary')
        result.append(dict(id=row['Id'],label=label,upper=boundary,maxDisplay=row.get('MaxDisplayPerformanceIndex')))
    result.sort(key=lambda r:r['upper'])
    if len({r['label'] for r in result})!=len(result) or len({r['upper'] for r in result})!=len(result):raise ValueError('Ambiguous class bands')
    x=next((r['upper'] for r in result if r['label']=='CLASS_X'),None)
    for r in result:r['active']=x is None or r['upper']<=x
    return result

def translate(source,target,class_id,raw):
    if not isinstance(raw,(int,float)) or not math.isfinite(raw):raise ValueError('Nonfinite source PI')
    sc=next(r for r in source if r['id']==class_id)
    lo=max([r['upper'] for r in source if r['upper']<sc['upper']] or [0])
    if not lo<=raw<=sc['upper']:raise ValueError('Source performance index outside declared class')
    tc=next((r for r in target if r['label']==sc['label'] and r['active']),None)
    if not sc['active'] or tc is None:raise ValueError('Source class has no active semantic target band; review required')
    target_lo=max([r['upper'] for r in target if r['active'] and r['upper']<tc['upper']] or [0])
    return dict(classId=tc['id'],classLabel=tc['label'],rawPI=target_lo+(raw-lo)/(sc['upper']-lo)*(tc['upper']-target_lo),policy='Relative position within active semantic class; cached approximation, not simulated PI')

def car(db,identity):
    cursor=db.execute('SELECT * FROM Data_Car WHERE Id=?',(identity,));row=cursor.fetchone()
    if row is None:raise ValueError('Car identity absent')
    row=dict(zip([c[0] for c in cursor.description],row))
    return dict(id=identity,mediaName=row.get('MediaName'),classId=row.get('ClassID'),rawPI=row.get('PerformanceIndex'),sourceCachedDisplayPI=row.get('PI'))

def diagnose(source,target,sid,tid,observations=None):
    a,b=car(source,sid),car(target,tid);sc,tc=classes(source),classes(target)
    try:proposed=translate(sc,tc,a['classId'],a['rawPI']);error=None
    except ValueError as exc:proposed=None;error=str(exc)
    return dict(source=a,installedCatalogue=b,translatedTarget=proposed,translationError=error,observations=observations or {},runtimeCalculatedRawPI=None,sourceClasses=sc,targetClasses=tc,limitations=['Observed display PI is not a measured runtime raw PI.','Garage and catalogue have separate cached fields; this report does not recompute physics or edit saves.','A semantic class mapping cannot guarantee the owned car remains in that class.'])

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--target',required=True);p.add_argument('--source-id',type=int,required=True);p.add_argument('--target-id',type=int,required=True);p.add_argument('--observations');p.add_argument('--output',required=True);a=p.parse_args()
    with sqlite3.connect(Path(a.source).resolve().as_uri()+'?mode=ro',uri=True) as s,sqlite3.connect(Path(a.target).resolve().as_uri()+'?mode=ro',uri=True) as t:
        report=diagnose(s,t,a.source_id,a.target_id,json.loads(Path(a.observations).read_text()) if a.observations else None)
    Path(a.output).write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
