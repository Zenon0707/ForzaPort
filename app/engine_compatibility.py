"""Bounded native piston-count approximation; never cross rotor/layout topology."""
def cylinder_approximation(source,target,engine,native):
    if any(engine[k]!=native[k] for k in ('ConfigID','AspirationID_Stock','VariableTimingID')):
        raise ValueError('Incompatible engine topology for cylinder approximation')
    def cylinder(db,ident):
        rows=db.execute('SELECT Number,Rotors FROM List_Cylinders WHERE CylinderID=?',(ident,)).fetchall()
        if len(rows)!=1:raise ValueError('Unique cylinder metadata required')
        return rows[0]
    a,b=cylinder(source,engine['CylinderID']),cylinder(target,native['CylinderID'])
    if a[1]!=b[1] or a[1] or min(a[0],b[0])<1:
        raise ValueError('Cylinder approximation supports positive piston counts only')
    return dict(status='NATIVE_CYLINDER_APPROXIMATION',sourceCylinders=a[0],nativeCylinders=b[0],sourceAccurate=False,
                limits='Native cylinder identity and upgrade tiers retained; source stock scalars/torque curves adapted separately; gameplay unverified')
