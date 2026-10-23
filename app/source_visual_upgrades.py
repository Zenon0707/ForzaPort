"""Stage complete source visual selections with validated geometry, including empty choices."""
import sqlite3,math
from collections import Counter
TABLES={'RearWing':('List_UpgradeRearWing','Ordinal'),'FrontBumper':('List_UpgradeCarBodyFrontBumper','CarBodyID')}

def stage(source,target,sid,tid,inventory,converted):
    source.row_factory=target.row_factory=sqlite3.Row
    owner=lambda db,cid:db.execute('SELECT CarBodyID FROM List_UpgradeCarBody WHERE Ordinal=? AND IsStock=1',(cid,)).fetchall()
    so,to=owner(source,sid),owner(target,tid)
    if len(so)!=1 or len(to)!=1:raise ValueError('Ambiguous body owner')
    if target.execute('SELECT count(distinct Ordinal) FROM List_UpgradeCarBody WHERE CarBodyID=?',(to[0][0],)).fetchone()[0]!=1:raise ValueError('Shared target body owner')
    additions=[];bindings=[];menu_fallbacks=[]
    def insert(table,row):
        if any(isinstance(v,float) and not math.isfinite(v) for v in row.values()):raise ValueError('Nonfinite visual physics')
        target.execute('INSERT INTO "'+table+'"('+','.join('"'+k+'"'for k in row)+') VALUES('+','.join('?'for k in row)+')',list(row.values()));additions.append(dict(table=table,row=row))
    for part in inventory['parts']:
        if part['type'] not in TABLES:continue
        table,key=TABLES[part['type']];source_owner=sid if key=='Ordinal' else so[0][0];target_owner=tid if key=='Ordinal' else to[0][0]
        stocks=[u['Id'] for u in part['upgrades'] if u['IsStock']]
        if len(stocks)!=1:raise ValueError('Ambiguous source stock branch')
        for upgrade in part['upgrades']:
            if upgrade['IsStock']:continue
            paths=[m['Path']for m in upgrade['models']]+[m['Path']for m in part['shared'] if upgrade['Id'] in m['UpgradeIds']]
            if any(p.lower() not in converted for p in paths):raise ValueError('Selected visual models missing validated conversion')
            rows=source.execute('SELECT * FROM "'+table+'" WHERE Id=? AND "'+key+'"=? AND IsStock=0',(upgrade['Id'],source_owner)).fetchall()
            if len(rows)!=1:raise ValueError('Source visual ownership mismatch')
            src=dict(rows[0]);templates=target.execute('SELECT * FROM "'+table+'" WHERE Level=? AND ManufacturerId=? AND IsStock=0 ORDER BY Id',(src['Level'],src['ManufacturerId'])).fetchall()
            if not templates:
                # Menu presentation is native; geometry and aero remain source-owned.
                templates=target.execute('SELECT * FROM "'+table+'" WHERE IsStock=0 ORDER BY CASE WHEN Level=? THEN 0 ELSE 1 END,abs(Level-?),Id',(src['Level'],src['Level'])).fetchall()
                if not templates:raise ValueError('Native menu template absent')
                menu_fallbacks.append(dict(category=part['type'],sourcePart=src['Id'],sourceLevel=src['Level'],sourceManufacturer=src['ManufacturerId'],nativeTemplate=templates[0]['Id'],nativeLevel=templates[0]['Level'],nativeManufacturer=templates[0]['ManufacturerId'],policy='Native menu presentation fallback only; source geometry and common aero values retained'))
            row=dict(templates[0]);new=target.execute('SELECT max(Id)+1 FROM "'+table+'"').fetchone()[0]
            for field in row:
                if field in src and field not in ('Id',key,'PartsStringId','AeroPhysicsID','ManufacturerId','Level'):row[field]=src[field]
            row.update(Id=new,**{key:target_owner})
            aero=dict(target.execute('SELECT * FROM List_AeroPhysics WHERE AeroPhysicsID=?',(row['AeroPhysicsID'],)).fetchone());sa=dict(source.execute('SELECT * FROM List_AeroPhysics WHERE AeroPhysicsID=?',(src['AeroPhysicsID'],)).fetchone())
            aero['AeroPhysicsID']=target.execute('SELECT max(AeroPhysicsID)+1 FROM List_AeroPhysics').fetchone()[0]
            for field in aero:
                if field!='AeroPhysicsID' and field in sa:aero[field]=sa[field]
            insert('List_AeroPhysics',aero);row['AeroPhysicsID']=aero['AeroPhysicsID'];insert(table,row)
            native_stock=target.execute('SELECT Id,Level FROM "'+table+'" WHERE "'+key+'"=? AND IsStock=1',(target_owner,)).fetchall()
            if len(native_stock)!=1:raise ValueError('Unique native stock visual default required')
            bindings.append(dict(type=part['type'],sourcePart=src['Id'],targetPart=new,targetLevel=row['Level'],targetStockPart=native_stock[0][0],targetStockLevel=native_stock[0][1],carBodyId=to[0][0] if key!='Ordinal' else -1,models=[dict(source=p,converted=converted[p.lower()])for p in paths],unrepresentedAeroFields=sorted(set(sa)-set(aero))))
    return dict(status='STAGED_SOURCE_VISUAL_CHOICES_RUNTIME_UNPROVEN',selectionGeometryVersion=2,menuFallbacks=menu_fallbacks,bindings=bindings,additions=additions,limits=['Compatible native menus and source common aero fields; additional source aero behavior is not emulated.','Each choice selects its complete source geometry, including removal-only choices; stock geometry must remain unchanged.'])

def audit(before,after,report,tid):
    allowed={'List_AeroPhysics','List_UpgradeRearWing','List_UpgradeCarBodyFrontBumper'}
    additions={}
    body=before.execute('SELECT CarBodyID FROM List_UpgradeCarBody WHERE Ordinal=? AND IsStock=1',(tid,)).fetchall()
    if len(body)!=1:raise ValueError('Missing stock body')
    for item in report['additions']:
        table,row=item['table'],item['row']
        if table not in allowed:raise ValueError('Unrelated addition table')
        if table!='List_AeroPhysics' and (row['IsStock'] or row['Ordinal' if table=='List_UpgradeRearWing' else 'CarBodyID']!=(tid if table=='List_UpgradeRearWing' else body[0][0])):raise ValueError('Unrelated visual owner')
        additions.setdefault(table,[]).append(row)
    tables=[r[0]for r in before.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
    if set(tables)!={r[0]for r in after.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}:raise ValueError('Table set changed')
    for table in tables:
        if before.execute('PRAGMA table_info("'+table+'")').fetchall()!=after.execute('PRAGMA table_info("'+table+'")').fetchall():raise ValueError('Schema changed')
        c=before.execute('SELECT * FROM "'+table+'"');cols=[x[0]for x in c.description];expected=Counter(tuple(r)for r in c)
        for row in additions.get(table,[]):expected[tuple(row[k]for k in cols)]+=1
        if expected!=Counter(tuple(r)for r in after.execute('SELECT * FROM "'+table+'"')):raise ValueError('Unrelated row changed: '+table)
    return dict(status='EXACT_SOURCE_VISUAL_ADDITIONS_ONLY',addedRows=sum(map(len,additions.values())))
