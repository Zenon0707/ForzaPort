"""Migrate source body owners and native-schema choices for a fresh conversion."""
import math,sqlite3
from collections import Counter
from registration_delta import qi,schema,counter,links,key

PARTS={'CarBody':'List_UpgradeCarBody','RearWing':'List_UpgradeRearWing',
       'FrontBumper':'List_UpgradeCarBodyFrontBumper','RearBumper':'List_UpgradeCarBodyRearBumper',
       'Hood':'List_UpgradeCarBodyHood','SideSkirts':'List_UpgradeCarBodySideSkirt',
       'ChassisStiffness':'List_UpgradeCarBodyChassisStiffness'}

def rebind(report,maps):
    """Rebase graph proof identities together with the serialized scene/database."""
    for binding in report.get('bindings',[]):
        table=PARTS.get(binding['type'])
        if table:
            binding['targetPart']=maps[table][str(binding['targetPart'])]
            if 'targetStockPart' in binding:binding['targetStockPart']=maps[table][str(binding['targetStockPart'])]
        if binding.get('carBodyId',-1)>0:binding['carBodyId']=maps['Data_CarBody'][str(binding['carBodyId'])]
    if report.get('bodyKitGraph'):
        report['bodyOwners']={src:maps['Data_CarBody'][str(dst)] for src,dst in report['bodyOwners'].items()}

def stage(s,t,sid,tid,inventory,graph,converted):
    """No caller commit: a failure rolls back this entire body migration."""
    s.row_factory=t.row_factory=sqlite3.Row
    before={name:counter(t,name) for name in schema(t)}
    templates={name:[dict(r) for r in t.execute('SELECT * FROM '+qi(name))] for name in schema(t)}
    additions=[];removed=[];fallbacks=[];maps={};cache={}
    def one(db,table,pk,value):
        rows=db.execute('SELECT * FROM '+qi(table)+' WHERE '+qi(pk)+'=?',(value,)).fetchall()
        if len(rows)!=1:raise ValueError('Body dependency missing/ambiguous: '+table+':'+str(value))
        return dict(rows[0])
    def fresh(table):
        pk=key(t,table);return t.execute('SELECT coalesce(max('+qi(pk)+'),0)+1 FROM '+qi(table)).fetchone()[0]
    def insert(table,row):
        if any(isinstance(v,float) and not math.isfinite(v) for v in row.values()):raise ValueError('Nonfinite body physics')
        t.execute('INSERT INTO '+qi(table)+'('+','.join(map(qi,row))+') VALUES('+','.join('?' for _ in row)+')',list(row.values()))
        additions.append(dict(table=table,row=row))
    def translated(table,src,template,overrides):
        row=template.copy();foreign=links(t,table);pk=key(t,table)
        for col in row:
            if col in src and col!=pk and col not in foreign and not col.lower().endswith('id'):
                row[col]=src[col]
        for col,(dep,dpk) in foreign.items():
            if col in overrides or col==pk or col not in src:continue
            value=src[col]
            if value in (None,0,-1):row[col]=value;continue
            if dep=='List_AeroPhysics':
                token=(dep,value)
                if token not in cache:
                    source=one(s,dep,dpk,value);native=one(t,dep,dpk,template[col])
                    translated_row=translated(dep,source,native,{dpk:fresh(dep)})
                    insert(dep,translated_row);cache[token]=translated_row[dpk]
                row[col]=cache[token]
            elif dep not in ('Data_Car','Data_CarBody'):
                # Unknown mechanics remain native rather than copying foreign IDs.
                fallbacks.append(dict(table=table,field=col,source=value,target=row[col]))
        for col in set(src)-set(row):fallbacks.append(dict(table=table,unrepresentedField=col))
        for col in row:
            if col in src and col not in overrides and col not in foreign and col!=pk and col.lower().endswith('id') and row[col]!=src[col]:
                fallbacks.append(dict(table=table,field=col,source=src[col],target=row[col],reason='Native identifier retained; no semantic adapter'))
        return row|overrides
    def delete(table,owner,value):
        rows=[dict(r) for r in t.execute('SELECT * FROM '+qi(table)+' WHERE '+qi(owner)+'=?',(value,))]
        removed.extend(dict(table=table,row=r) for r in rows)
        t.execute('DELETE FROM '+qi(table)+' WHERE '+qi(owner)+'=?',(value,))
        return rows
    unsupported=[p['type'] for p in inventory['parts'] if p['type'] not in PARTS]
    if unsupported:raise ValueError('Unsupported body-dependent graph categories: '+str(unsupported))
    stock=t.execute('SELECT * FROM List_UpgradeCarBody WHERE Ordinal=? AND IsStock=1',(tid,)).fetchall()
    if len(stock)!=1:raise ValueError('Unique target stock body required')
    target_stock=dict(stock[0]);body=target_stock['CarBodyID']
    if t.execute('SELECT count(distinct Ordinal) FROM List_UpgradeCarBody WHERE CarBodyID=?',(body,)).fetchone()[0]!=1:raise ValueError('Shared target body refused')
    source_roots=sorted([dict(r) for r in s.execute('SELECT * FROM List_UpgradeCarBody WHERE Ordinal=?',(sid,))],key=lambda r:(not r['IsStock'],r['Id']))
    source_by_id={r['Id']:r for r in source_roots}
    graph_root=next(p for p in inventory['parts'] if p['type']=='CarBody')
    if set(source_by_id)!={u['Id'] for u in graph_root['upgrades']}:raise ValueError('Source body DB/scene choices differ')
    owners={graph['stockBody']:body};bindings=[]
    t.execute('SAVEPOINT bodykit')
    try:
        native_body=one(t,'Data_CarBody','Id',body)
        for source_body in graph['bodyVariants']:
            if source_body==graph['stockBody']:continue
            value=fresh('Data_CarBody');owners[source_body]=value
            insert('Data_CarBody',translated('Data_CarBody',one(s,'Data_CarBody','Id',source_body),native_body,{'Id':value}))
        body_tables=[]
        for table in schema(t):
            columns={r[1].lower():r[1] for r in t.execute('PRAGMA table_info('+qi(table)+')')}
            if table.startswith('List_UpgradeCarBody') and 'carbodyid' in columns and table!='List_UpgradeCarBody':body_tables.append((table,columns['carbodyid']))
        delete('List_UpgradeCarBody','Ordinal',tid)
        maps['CarBody']={}
        for src in source_roots:
            new=target_stock['Id'] if src['IsStock'] else fresh('List_UpgradeCarBody')
            insert('List_UpgradeCarBody',translated('List_UpgradeCarBody',src,target_stock,{'Id':new,'Ordinal':tid,'CarBodyID':owners[src['CarBodyID']]}))
            maps['CarBody'][str(src['Id'])]=new
        for table,owner_col in [*body_tables,('List_UpgradeRearWing','Ordinal')]:
            prior=delete(table,owner_col,tid if owner_col=='Ordinal' else body)
            native_stock=[r for r in prior if r.get('IsStock')]
            if len(native_stock)!=1:raise ValueError('Native stock template missing/ambiguous: '+table)
            source_owners=[sid] if owner_col=='Ordinal' else graph['bodyVariants']
            type_name=next((k for k,v in PARTS.items() if v==table),None)
            if type_name:maps[type_name]={}
            for source_owner in source_owners:
                rows=[dict(r) for r in s.execute('SELECT * FROM '+qi(table)+' WHERE '+qi(owner_col)+'=?',(source_owner,))]
                if sum(bool(r['IsStock']) for r in rows)!=1:raise ValueError('Source body default missing/ambiguous: '+table)
                for src in rows:
                    # Preserve the target stock selection ID only for the stock body.
                    new=native_stock[0]['Id'] if src['IsStock'] and source_owner in (sid,graph['stockBody']) else fresh(table)
                    row=translated(table,src,native_stock[0],{'Id':new,owner_col:tid if owner_col=='Ordinal' else owners[source_owner]})
                    insert(table,row)
                    if type_name:maps[type_name][str(src['Id'])]=new
        for part in inventory['parts']:
            table=PARTS[part['type']]
            for upgrade in part['upgrades']:
                paths=list(dict.fromkeys([m['Path'] for m in upgrade['models']]+[m['Path'] for m in part['shared'] if upgrade['Id'] in m['UpgradeIds']]))
                if any(p.lower() not in converted for p in paths):raise ValueError('Body graph geometry lacks conversion proof')
                if str(upgrade['Id']) not in maps[part['type']]:raise ValueError('Unmapped conditional body selection')
                source_stock=bool(upgrade['IsStock'] and upgrade['ParentIsStock'])
                bindings.append(dict(type=part['type'],sourcePart=upgrade['Id'],targetPart=maps[part['type']][str(upgrade['Id'])],carBodyId=owners.get(upgrade['CarBodyId'],-1),isStock=bool(upgrade['IsStock']),parentIsStock=bool(upgrade['ParentIsStock']),sourceStock=source_stock,models=[dict(source=p,converted=converted[p.lower()]) for p in paths]))
        report=dict(status='BODY_GRAPH_STAGED_RUNTIME_UNPROVEN',bodyKitGraph=True,bodyOwners=owners,bindings=bindings,additions=additions,removed=removed,fallbacks=fallbacks,limits=['Common source body dimensions, body-scoped choices and aero fields; unsupported mechanics retain explicitly reported native defaults.','Conditional geometry is converted, not installed; body kit selection, wheel fit and physics require gameplay acceptance.'])
        audit(t,report,before)
        t.execute('RELEASE bodykit');return report
    except BaseException:
        t.execute('ROLLBACK TO bodykit');t.execute('RELEASE bodykit');raise

def audit(db,report,before=None):
    if before is not None:
        for table,original in before.items():
            expected=original.copy()
            for x in report['removed']:
                if x['table']==table:expected.subtract([tuple(x['row'].values())])
            for x in report['additions']:
                if x['table']==table:expected.update([tuple(x['row'].values())])
            if +expected!=counter(db,table):raise ValueError('Body migration changed unrelated rows: '+table)
    for item in report['bindings']:
        table=PARTS[item['type']]
        owner_col='Ordinal' if table in ('List_UpgradeCarBody','List_UpgradeRearWing') else 'CarBodyID'
        row=db.execute('SELECT IsStock,'+qi(owner_col)+' FROM '+qi(table)+' WHERE Id=?',(item['targetPart'],)).fetchall()
        if len(row)!=1 or bool(row[0][0])!=item['isStock']:raise ValueError('Body graph DB binding differs')
        if owner_col=='CarBodyID' and row[0][1]!=item['carBodyId']:raise ValueError('Body graph owner binding differs')
    roots=[x for x in report['bindings'] if x['type']=='CarBody']
    if not roots:raise ValueError('Body graph root proof absent')
    cid=db.execute('SELECT Ordinal FROM List_UpgradeCarBody WHERE Id=?',(roots[0]['targetPart'],)).fetchone()[0]
    bodies={r[0] for r in db.execute('SELECT CarBodyID FROM List_UpgradeCarBody WHERE Ordinal=?',(cid,))}
    if bodies!=set(report['bodyOwners'].values()):raise ValueError('Body owner coverage differs')
    for kind,table in PARTS.items():
        expected={x['targetPart'] for x in report['bindings'] if x['type']==kind}
        if not expected:continue
        col='Ordinal' if kind in ('CarBody','RearWing') else 'CarBodyID'
        owners=[cid] if col=='Ordinal' else list(bodies)
        actual={r[0] for owner in owners for r in db.execute('SELECT Id FROM '+qi(table)+' WHERE '+qi(col)+'=?',(owner,))}
        if actual!=expected:raise ValueError('Unproven donor body choice leaked: '+table)
