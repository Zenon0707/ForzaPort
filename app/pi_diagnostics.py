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

def translate(source,target,class_id,raw,cached_display=None):
    if not isinstance(raw,(int,float)) or not math.isfinite(raw):raise ValueError('Nonfinite source PI')
    matching=[r for r in source if r['id']==class_id]
    if len(matching)!=1:raise ValueError('Missing/ambiguous source class identity')
    sc=matching[0]
    lo=max([r['upper'] for r in source if r['upper']<sc['upper']] or [0])
    if not lo<=raw<=sc['upper']:raise ValueError('Source performance index outside declared class')
    # Numeric display ceilings differ between games. Prefer semantic badges;
    # numeric translation is an explicit fallback for source-only classes.
    def display_bands(rows):
        active=[r for r in rows if r['active']]
        values=[r.get('maxDisplay') for r in active]
        return active if all(isinstance(v,(int,float)) and math.isfinite(v) and v>0 for v in values) and all(a<b for a,b in zip(values,values[1:])) else None
    sb,tb=display_bands(source),display_bands(target)
    semantic=next((r for r in target if r['label']==sc['label'] and r['active']),None)
    if sc['active'] and semantic is not None:
        tc=semantic
        fraction=(raw-lo)/(sc['upper']-lo)
        target_lo=max([r['upper'] for r in target if r['active'] and r['upper']<tc['upper']] or [0])
        display_low=max([r['maxDisplay'] for r in tb if r['upper']<tc['upper']] or [0]) if tb else None
        display=display_low+fraction*(tc['maxDisplay']-display_low) if tb else None
        return dict(classId=tc['id'],classLabel=tc['label'],rawPI=target_lo+fraction*(tc['upper']-target_lo),catalogueDisplayPI=display,basis='SEMANTIC_CLASS_RELATIVE_RAW_POSITION',sourceCachedDisplayPI=cached_display,sourceClassLabel=sc['label'],policy='Preserve supported source class identity and relative raw band position; source numeric display ceilings differ from FH2. Catalogue approximation only; runtime physics PI is unmeasured.')
    if sb and tb:
        source_low=max([r['maxDisplay'] for r in sb if r['upper']<sc['upper']] or [0])
        display=source_low+(raw-lo)/(sc['upper']-lo)*(sc['maxDisplay']-source_low)
        valid_cache=isinstance(cached_display,(int,float)) and math.isfinite(cached_display) and source_low<=cached_display<=sc['maxDisplay']
        if valid_cache:display=cached_display
        tc=next((r for r in tb if display<=r['maxDisplay']),None)
        if not sc['active'] or tc is None:raise ValueError('Source PI has no active native display band')
        lower=[r for r in tb if r['upper']<tc['upper']]
        raw_low=max([r['upper'] for r in lower] or [0]);display_low=max([r['maxDisplay'] for r in lower] or [0])
        return dict(classId=tc['id'],classLabel=tc['label'],rawPI=raw_low+(display-display_low)/(tc['maxDisplay']-display_low)*(tc['upper']-raw_low),catalogueDisplayPI=display,basis='UNSUPPORTED_CLASS_DISPLAY_FALLBACK',sourceCachedDisplayPI=cached_display,sourceClassLabel=sc['label'],policy='Preserve source catalogue display PI across active native display bands; approximate native raw PI by band interpolation. Runtime physics PI is unmeasured.')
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
    try:proposed=translate(sc,tc,a['classId'],a['rawPI'],a['sourceCachedDisplayPI']);error=None
    except ValueError as exc:proposed=None;error=str(exc)
    return dict(source=a,installedCatalogue=b,translatedTarget=proposed,translationError=error,observations=observations or {},runtimeCalculatedRawPI=None,sourceClasses=sc,targetClasses=tc,limitations=['Observed display PI is not a measured runtime raw PI.','Garage and catalogue have separate cached fields; this report does not recompute physics or edit saves.','A semantic class mapping cannot guarantee the owned car remains in that class.'])

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--target',required=True);p.add_argument('--source-id',type=int,required=True);p.add_argument('--target-id',type=int,required=True);p.add_argument('--observations');p.add_argument('--output',required=True);a=p.parse_args()
    with sqlite3.connect(Path(a.source).resolve().as_uri()+'?mode=ro',uri=True) as s,sqlite3.connect(Path(a.target).resolve().as_uri()+'?mode=ro',uri=True) as t:
        report=diagnose(s,t,a.source_id,a.target_id,json.loads(Path(a.observations).read_text()) if a.observations else None)
    Path(a.output).write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
