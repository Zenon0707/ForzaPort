#!/usr/bin/env python3
"""Non-destructive FH2 vehicle database registration stager.

This is deliberately NOT a full FH6 -> FH2 converter or installer.
"""
import argparse
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys
import zipfile

DIRECT = {'Data_Car':'Id', 'Data_CarBody':'Id', 'CameraOverrides':'CarId',
          'CarExceptions':'CarID', 'Data_Car_Buckets':'CarId'}
DEPENDENT = {'Combo_Colors', 'CarPartPositions'}
FKEY = {'AntiSwayPhysicsID':'List_AntiSwayPhysics',
        'FrontSpringDamperPhysicsID':'List_SpringDamperPhysics',
        'RearSpringDamperPhysicsID':'List_SpringDamperPhysics'}

def qi(s): return '"'+s.replace('"','""')+'"'
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024), b''):h.update(block)
    return h.hexdigest()
def columns(conn, table): return [dict(x) for x in conn.execute(f'PRAGMA table_info({qi(table)})')]
def counts(conn, table): return Counter(tuple(x) for x in conn.execute(f'SELECT * FROM {qi(table)}'))
def parse():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--database',type=Path,required=True,help='FH2 SQLite database; strictly read-only input')
    p.add_argument('--donor-id',type=int,required=True)
    p.add_argument('--media-name',required=True,help='New standalone media identifier, e.g. ZZ_GRGT_26')
    p.add_argument('--output',type=Path,required=True,help='New staging directory')
    p.add_argument('--car-id',type=int,help='Override automatic allocation; must be unused')
    p.add_argument('--source-zip',type=Path,help='Optional FH6 asset archive to inventory, not install')
    p.add_argument('--donor-zip',type=Path,help='Optional FH2 asset archive to inventory, not install')
    p.add_argument('--price',type=int,default=1)
    return p.parse_args()
def inventory(path):
    with zipfile.ZipFile(path) as z:
        bad=z.testzip()
        if bad: raise ValueError(f'ZIP CRC invalid: {path} / {bad}')
        return {'path':str(path),'sha256':sha(path),'entries':len(z.infolist()),
                'carbin_files':[x for x in z.namelist() if x.lower().endswith('.carbin')],
                'modelbin_count':sum(x.lower().endswith('.modelbin') for x in z.namelist()),
                'swatchbin_count':sum(x.lower().endswith('.swatchbin') for x in z.namelist())}
def main():
    a=parse()
    db=a.database.resolve(strict=True)
    out=a.output.resolve()
    if out.exists():raise ValueError('Output directory already exists: use a NEW directory')
    if out==db.parent or db in out.parents:raise ValueError('Staging directory must not contain source database')
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{1,63}',a.media_name):raise ValueError('MediaName must be 2-64 ASCII alphanumeric/underscore characters, starting with a letter')
    if a.donor_id<1 or (a.car_id is not None and a.car_id<1):raise ValueError('IDs must be positive')
    with closing(sqlite3.connect(f'{db.as_uri()}?mode=ro',uri=True)) as src:
        src.row_factory=sqlite3.Row
        donor=src.execute('SELECT * FROM Data_Car WHERE Id=?',(a.donor_id,)).fetchone()
        if donor is None:raise ValueError(f'Donor car {a.donor_id} missing')
        new_id=a.car_id or src.execute('SELECT COALESCE(MAX(Id),0)+1 FROM Data_Car').fetchone()[0]
        if src.execute('SELECT 1 FROM Data_Car WHERE Id=? OR MediaName=?',(new_id,a.media_name)).fetchone():raise ValueError('New car ID or MediaName already exists')
        names={x['name'] for x in src.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
        selected={}
        for t in sorted(names):
            cs={c['name'].lower():c['name'] for c in columns(src,t)}
            ref=DIRECT.get(t)
            if not ref and (t.startswith('List_') or t in DEPENDENT):ref='Ordinal'
            if ref and ref.lower() in cs:
                ref=cs[ref.lower()]
                rows=[dict(x) for x in src.execute(f'SELECT * FROM {qi(t)} WHERE {qi(ref)}=?',(a.donor_id,))]
                if rows:selected[t]=(ref,rows)
        if 'Data_Car' not in selected:raise ValueError('Donor Data_Car could not be selected')
        before={t:counts(src,t) for t in names}
        fk_before=[tuple(x) for x in src.execute('PRAGMA foreign_key_check')]
        source_hash=sha(db)
        asset_info={}
        for kind,path in [('source',a.source_zip),('donor',a.donor_zip)]:
            if path:asset_info[kind]=inventory(path.resolve(strict=True))
        out.mkdir(parents=True)
        staged=out/'gamedbRC.staged.slt'
        with closing(sqlite3.connect(staged)) as dst:
            dst.row_factory=sqlite3.Row
            src.backup(dst)
            maps={}
            for t,(ref,rr) in selected.items():
                info=columns(dst,t)
                primary=[c['name'] for c in info if c['pk']]
                key=primary[0] if len(primary)==1 else ('ID' if t=='CarPartPositions' and any(x['name']=='ID' for x in info) else None)
                if len(primary)>1:raise ValueError(f'Composite key requires adapter: {t}')
                if key and key!=ref:
                    start=dst.execute(f'SELECT COALESCE(MAX({qi(key)}),0)+1 FROM {qi(t)}').fetchone()[0]
                    maps[t]={row[key]:start+i for i,row in enumerate(rr)}
            inserted=[]
            with dst:
                for t,(ref,rr) in selected.items():
                    info=columns(dst,t)
                    primary=[c['name'] for c in info if c['pk']]
                    key=primary[0] if len(primary)==1 else ('ID' if t=='CarPartPositions' and any(x['name']=='ID' for x in info) else None)
                    for original in rr:
                        row=original.copy();row[ref]=new_id
                        if t in maps:row[key]=maps[t][original[key]]
                        for f,target in FKEY.items():
                            if f in row and t!=target:row[f]=maps.get(target,{}).get(row[f],row[f])
                        if t=='Data_Car':
                            row.update(MediaName=a.media_name,BaseCost=a.price,ContentId=0,IsInstalled=1,IsDrivable=1,IsUnicorn=0)
                        keys=list(row)
                        dst.execute(f'INSERT INTO {qi(t)} ({",".join(qi(k) for k in keys)}) VALUES ({",".join("?" for k in keys)})',[row[k] for k in keys])
                    inserted.append({'table':t,'rows':len(rr),'reference_column':ref})
            for t in names:
                if before[t]-counts(dst,t):raise AssertionError('Original row removed or modified: '+t)
            if dst.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise AssertionError('Staged SQLite integrity check failed')
            if [tuple(x) for x in dst.execute('PRAGMA foreign_key_check')]!=fk_before:raise AssertionError('New FK violations')
            if dst.execute('SELECT COUNT(*) FROM Data_Car').fetchone()[0]!=src.execute('SELECT COUNT(*) FROM Data_Car').fetchone()[0]+1:raise AssertionError('Wrong car count')
            assert dst.execute('SELECT MediaName FROM Data_Car WHERE Id=?',(new_id,)).fetchone()[0]==a.media_name
        if sha(db)!=source_hash:raise AssertionError('Source DB modified concurrently')
        report={'status':'STAGED_DATABASE_ONLY_NOT_INSTALLABLE','created_utc':datetime.now(timezone.utc).isoformat(),
                'donor_id':a.donor_id,'donor_media':donor['MediaName'],'new_id':new_id,'media_name':a.media_name,
                'source_database_sha256':source_hash,'staged_database_sha256':sha(staged),
                'primary_key_maps':maps,'sqlite_integrity':'ok','existing_rows_unchanged':True,'tables_cloned':inserted,
                'input_assets':asset_info,'limitations':['No new FH2 carbin generated','No ZIP manifest installation','No model, scene, texture or upgrade conversion','Inherited donor ModelId, display/localization, physics and assets','Not runtime tested']}
        (out/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(json.dumps({'status':report['status'],'new_id':new_id,'tables':len(inserted),'output':str(out)},indent=2))
if __name__=='__main__':
    try:main()
    except Exception as e:print(f'ERROR: {e}',file=sys.stderr);sys.exit(1)
