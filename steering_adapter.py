"""Generate complete per-suspension steering mappings; no game writes or guessed IDs."""
import math

def suspension_steering_plan(source, target, source_car, target_car, part_ids):
    """Connections use sqlite3.Row; part_ids maps every allocated target part ID to an explicit source part ID."""
    rows=[dict(r) for r in source.execute('SELECT * FROM List_UpgradeSpringDamper WHERE Ordinal=?',(source_car,))]
    if not rows or not part_ids or not set(part_ids.values()) <= {r['Id'] for r in rows}:
        raise ValueError('Every mapping must resolve to a source suspension')
    result=[]
    by_id={r['Id']:r for r in rows}
    for target_id,source_id in sorted(part_ids.items()):
        row=by_id[source_id]
        selected=target.execute('SELECT Ordinal FROM List_UpgradeSpringDamper WHERE Id=?',(target_id,)).fetchone()
        if selected is None or selected[0]!=target_car:
            raise ValueError('Allocated suspension does not belong to target car')
        maximum=float(row['SteerMaxAngle']);filtered=float(row['SteerMaxAngleFiltered'])
        if filtered<=0:filtered=maximum
        if not all(math.isfinite(x) and 0<x<=90 for x in (maximum,filtered)):
            raise ValueError('Invalid source steering limit')
        result.append(dict(carId=target_car,partId=target_id,maximumDegrees=maximum,filteredDegrees=filtered,sourcePartId=row['Id'],isStock=bool(row['IsStock']),sourceProfile=row['SteeringSettingsProfileID']))
    target_ids={r[0] for r in target.execute('SELECT Id FROM List_UpgradeSpringDamper WHERE Ordinal=?',(target_car,))}
    if set(part_ids)!=target_ids:
        raise ValueError('Every target suspension needs an explicit steering mapping')
    return dict(status='mapping_only_runtime_integration_required',writeOnEverySelection=True,entries=result,profileRatesImplemented=False)
