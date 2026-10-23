"""Resolve source body-dependent selections before allocating or mutating target IDs."""

def reconcile_shared(inventory,source,sid,body_owners):
    """Drop only selectors proven absent from their own database category/owners.

    Numeric IDs are reused across categories. Presence in another category is
    deliberately irrelevant. Unknown zero/negative selector semantics still fail.
    """
    import copy
    from bodykit_adapter import PARTS
    result=copy.deepcopy(inventory);removed=[]
    for part in result['parts']:
        live={u['Id'] for u in part['upgrades']};kept=[]
        unknown={i for m in part['shared'] for i in m['UpgradeIds']} - live
        database_ids=set()
        if unknown:
            table=PARTS.get(part['type'])
            if not table or any(not isinstance(i,int) or i<=0 for i in unknown):raise ValueError('Unknown shared selector semantics/category')
            owner='Ordinal' if part['type'] in ('CarBody','RearWing') else 'CarBodyID'
            owners=[sid] if owner=='Ordinal' else sorted(set(body_owners.values()))
            for value in owners:database_ids.update(r[0] for r in source.execute('SELECT Id FROM "'+table+'" WHERE "'+owner+'"=?',(value,)))
            if not live<=database_ids:raise ValueError('Source scene/database choice ownership differs: '+part['type'])
            if unknown&database_ids:raise ValueError('Shared selector has a database choice but no scene branch: '+part['type'])
        for model in part['shared']:
            if not model['UpgradeIds']:raise ValueError('Dangling shared model selection')
            missing=[i for i in model['UpgradeIds'] if i not in live]
            if missing:
                removed.append(dict(category=part['type'],path=model['Path'],removedSelectors=missing,
                                    reason='Absent from category-owned source database choices',table=PARTS[part['type']]))
                model['UpgradeIds']=[i for i in model['UpgradeIds'] if i in live]
            if model['UpgradeIds']:kept.append(model)
        part['shared']=kept
    # Every reachable source selection must retain precisely its geometry list.
    for before,after in zip(inventory['parts'],result['parts']):
        for upgrade in before['upgrades']:
            selected=lambda p:[m['Path'] for m in p['shared'] if upgrade['Id'] in m['UpgradeIds']]
            if selected(before)!=selected(after):raise ValueError('Shared reconciliation changed reachable source geometry')
    return result,dict(status='CATEGORY_SCOPED_INACTIVE_SELECTORS_RECONCILED',removed=removed,reachableSelectionsUnchanged=True)

def analyse(inventory,stock_body,body_owners=None):
    bodies=next((p for p in inventory['parts']if p['type']=='CarBody'),None)
    if bodies and (body_owners is None or any(u['Id'] not in body_owners for u in bodies['upgrades'])):raise ValueError('Explicit database body owner mapping required')
    variants=[body_owners[u['Id']]for u in bodies['upgrades']] if bodies else [stock_body]
    if len(set(variants))!=len(variants) or stock_body not in variants:raise ValueError('Ambiguous body variant identities')
    if bodies and [body_owners[u['Id']]for u in bodies['upgrades']if u['IsStock']]!=[stock_body]:raise ValueError('Source stock body differs from graph')
    resolved=[]
    for part in inventory['parts']:
        ids=[u['Id']for u in part['upgrades']]
        if len(ids)!=len(set(ids)):raise ValueError('Duplicate part identity within category')
        for shared in part['shared']:
            if not shared['UpgradeIds'] or not set(shared['UpgradeIds'])<=set(ids):raise ValueError('Dangling shared model selection')
        if part['type']=='CarBody':continue
        for u in part['upgrades']:
            owner=u['CarBodyId']
            if owner>=0 and owner not in variants:raise ValueError('Visual part references unknown body owner')
            if owner>=0 and bool(u['ParentIsStock'])!=(owner==stock_body):raise ValueError('Body-parent stock flag differs')
        for body in variants:
            eligible=[u for u in part['upgrades']if u['CarBodyId']<0 or u['CarBodyId']==body]
            defaults=[u for u in eligible if u['IsStock']]
            if len(defaults)!=1:raise ValueError('Missing/ambiguous stock part for body/category')
            resolved.append(dict(body=body,category=part['type'],defaultPart=defaults[0]['Id'],choices=[u['Id']for u in eligible],sharedModels=[m['Path']for m in part['shared']if defaults[0]['Id'] in m['UpgradeIds']]))
    return dict(status='SOURCE_BODY_GRAPH_VALIDATED_NOT_TARGET_CONVERTED',stockBody=stock_body,bodyVariants=variants,selections=resolved,requiresBodyOwnerMigration=len(variants)>1,limits=['Source selection validation only; target body/physics allocation and full graph assembly still required.'])
