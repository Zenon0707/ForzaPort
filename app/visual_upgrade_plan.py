"""Read-only plan: catalogue similarity never proves converted visual-part support."""
from upgrade_adapter import owners
import sqlite3

TABLES={'List_UpgradeCarBodyFrontBumper':'CarBodyID','List_UpgradeCarBodyRearBumper':'CarBodyID','List_UpgradeCarBodySideSkirt':'CarBodyID','List_UpgradeCarBodyHood':'CarBodyID','List_UpgradeRearWing':'Ordinal'}

def plan(source,target,source_id,target_id,validated_parts=()):
    source.row_factory=target.row_factory=sqlite3.Row
    source_owner=owners(source,source_id)['CarBody'];target_owner=owners(target,target_id)['CarBody']
    verified=set(validated_parts);rows=[]
    for table,key in TABLES.items():
        def read(db,owner):
            cursor=db.execute('SELECT * FROM "'+table+'" WHERE "'+key+'"=?',(owner,))
            return [dict(zip([c[0] for c in cursor.description],r)) for r in cursor]
        src=read(source,source_id if key=='Ordinal' else source_owner)
        dst=read(target,target_id if key=='Ordinal' else target_owner)
        if sum(bool(r['IsStock']) for r in src)!=1 or sum(bool(r['IsStock']) for r in dst)!=1:raise ValueError('Ambiguous stock visual choice: '+table)
        for row in dst:
            candidates=[r for r in src if not r['IsStock'] and r['Level']==row['Level'] and r['ManufacturerId']==row['ManufacturerId']]
            stock=bool(row['IsStock']);supported=(table,row['Id']) in verified
            rows.append(dict(table=table,targetPart=row['Id'],level=row['Level'],stock=stock,sourceCandidates=[r['Id'] for r in candidates],action='preserve-stock' if stock else 'keep-validated-conversion' if supported else 'withhold-unconverted-donor-choice',reason='Source stock shell is already installed' if stock else 'Explicit converted scene/geometry proof supplied' if supported else 'Matching level/manufacturer alone does not establish compatible geometry or aero physics'))
    return dict(sourceCar=source_id,targetCar=target_id,status='PLAN_ONLY_NO_DATABASE_WRITES',choices=rows,limits=['Withholding requires a separate audited database/conditional-scene migration.','Do not delete saved selections or edit saves as part of this plan.','Source-only options need geometry, conditional bindings and physics conversion before exposure.'])
