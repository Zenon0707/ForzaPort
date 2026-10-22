"""Read-only receipt history: separate active car imports from undo journals."""
import json
from pathlib import Path
from datetime import datetime,timezone

def history(root):
    root=Path(root).resolve();registry=root/'_forzaport-incremental.json'
    imports=json.loads(registry.read_text()).get('imports',{}) if registry.is_file() else {}
    result=[]
    paths=list((root/'_forzaport-backups').glob('incremental-*/receipt.json'))
    def stamp(p):
        try:return int(p.parent.name.split('-',1)[1])
        except ValueError:return 0
    for number,p in enumerate(sorted(paths,key=stamp),1):
        try:r=json.loads(p.read_text())
        except (OSError,ValueError):continue
        fmt,status=r.get('format'),r.get('status');media=r.get('mediaName','');action=None
        expected=imports.get(r.get('sourceKey'),{})
        same_root=Path(r.get('root',str(root))).resolve()==root
        if fmt=='incremental-car-v1' and status=='INSTALLED_RUNTIME_UNPROVEN':
            active=same_root and expected.get('carId')==r.get('carId') and expected.get('mediaName')==media
            label='Installed - available to undo' if active else 'Inactive - registry does not match'
            if active:action='rollback'
        elif status=='INSTALLING' and same_root:label='Interrupted - recovery required';action='recover'
        elif fmt=='incremental-undo-v1':label='Undo completed - history only' if status=='UNDO_COMPLETE' else str(status)
        elif status=='ROLLED_BACK_INCREMENTALLY':label='Already removed - history only'
        else:label=str(status or 'Unknown')
        created=r.get('createdAtUTC')
        try:date=datetime.fromisoformat(created) if created else datetime.fromtimestamp(stamp(p)/1e9,timezone.utc)
        except (ValueError,OverflowError,OSError):date=datetime.fromtimestamp(p.stat().st_mtime,timezone.utc)
        result.append(dict(path=str(p),number=r.get('operationNumber',number),date=date.astimezone().strftime('%Y-%m-%d %H:%M:%S %z'),vehicle=r.get('displayName') or r.get('source',{}).get('mediaName') or media or 'Unknown vehicle',mediaName=media,carId=r.get('carId'),status=label,action=action,kind='Undo' if fmt=='incremental-undo-v1' else 'Import'))
    # Two journals claiming the same active registration are not guessed apart.
    from collections import Counter
    active_counts=Counter(x['mediaName'] for x in result if x['action']=='rollback')
    for row in result:
        if row['action']=='rollback' and active_counts[row['mediaName']]>1:
            row['action']=None;row['status']='Ambiguous active history - manual review required'
    return sorted(result,key=lambda x:x['number'],reverse=True)

def next_operation(root):
    rows=history(root)
    return max([r['number'] for r in rows]+[0])+1
