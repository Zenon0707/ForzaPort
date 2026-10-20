"""Narrow audit for withholding explicitly enumerated non-stock visual choices."""
from collections import Counter
from visual_upgrade_plan import TABLES

def audit(before,after,choices,target_id):
    owners=before.execute("SELECT CarBodyID FROM List_UpgradeCarBody WHERE Ordinal=? AND IsStock=1",(target_id,)).fetchall()
    if len(owners)!=1:raise ValueError("Ambiguous target body owner")
    body=owners[0][0]
    if before.execute("SELECT count(distinct Ordinal) FROM List_UpgradeCarBody WHERE CarBodyID=?",(body,)).fetchone()[0]!=1:raise ValueError("Shared visual owner")
    removed={}
    for row in choices:
        if row['action']!='withhold-unconverted-donor-choice':continue
        if row['table'] not in TABLES or row['stock']:raise ValueError('Unsafe visual choice removal')
        token=(row['table'],row['targetPart'])
        if token in removed:raise ValueError('Duplicate removal')
        removed[token]=False
    tables=[r[0] for r in before.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
    if set(tables)!={r[0] for r in after.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}:raise ValueError('Database table set changed')
    for table in tables:
        if before.execute('PRAGMA table_info("'+table+'")').fetchall()!=after.execute('PRAGMA table_info("'+table+'")').fetchall():raise ValueError('Database schema changed: '+table)
        query='SELECT * FROM "'+table+'"';cursor=before.execute(query);cols=[c[0]for c in cursor.description];expected=[]
        for row in cursor:
            token=(table,row[cols.index('Id')]) if 'Id' in cols else None
            if token in removed:
                if row[cols.index('IsStock')]:raise ValueError('Stock selection removed')
                key=TABLES[table]
                if row[cols.index(key)]!=(target_id if key=='Ordinal' else body):raise ValueError('Unrelated visual selection removed')
                removed[token]=True
            else:expected.append(tuple(row))
        if Counter(expected)!=Counter(tuple(r)for r in after.execute(query)):raise ValueError('Unexpected database change: '+table)
    if not all(removed.values()):raise ValueError('Removal identity absent')
    return dict(status='EXACT_VISUAL_REMOVALS_ONLY',removedRows=len(removed))
