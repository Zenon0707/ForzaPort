"""Resolve source body-dependent selections before allocating or mutating target IDs."""

def analyse(inventory,stock_body,body_owners=None):
    bodies=next((p for p in inventory['parts']if p['type']=='CarBody'),None)
    if bodies and (body_owners is None or any(u['Id'] not in body_owners for u in bodies['upgrades'])):raise ValueError('Explicit database body owner mapping required')
    variants=[body_owners[u['Id']]for u in bodies['upgrades']] if bodies else [stock_body]
    if len(set(variants))!=len(variants) or stock_body not in variants:raise ValueError('Ambiguous body variant identities')
    if bodies and [body_owners[u['Id']]for u in bodies['upgrades']if u['IsStock']]!=[stock_body]:raise ValueError('Source stock body differs from graph')
    resolved=[]
    for part in inventory['parts']:
        if part['type']=='CarBody':continue
        ids=[u['Id']for u in part['upgrades']]
        if len(ids)!=len(set(ids)):raise ValueError('Duplicate part identity within category')
        for shared in part['shared']:
            if not shared['UpgradeIds'] or not set(shared['UpgradeIds'])<=set(ids):raise ValueError('Dangling shared model selection')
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
