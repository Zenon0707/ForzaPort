import base64
import copy
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
from driver_alignment import patch_controls,audit,STATUS,stage
from conversion_pipeline import coverage

class DriverTests(unittest.TestCase):
    def plan(self):
        before=struct.pack('<3f',.1,.2,.3);after=struct.pack('<3f',-.2,.4,.6)
        return dict(section=1,offset=8,originalBytes=base64.b64encode(before).decode(),replacementBytes=base64.b64encode(after).decode())

    def test_only_typed_driver_position_bytes_change(self):
        p=self.plan();source=[b'untouched',b'prefix__'+base64.b64decode(p['originalBytes'])+b'suffix']
        out=patch_controls(source,p)
        self.assertEqual(out[0],source[0]);self.assertEqual(out[1][:8],source[1][:8]);self.assertEqual(out[1][20:],source[1][20:]);self.assertEqual(source[1][8:20],base64.b64decode(p['originalBytes']))

    def test_stale_offsets_and_wrong_shape_refused(self):
        p=self.plan()
        with self.assertRaisesRegex(ValueError,'original bytes'):patch_controls([b'',bytes(40)],p)
        for field,value in [('section',-1),('offset',-1),('replacementBytes',base64.b64encode(bytes(4)).decode())]:
            q=p|{field:value}
            with self.assertRaises(ValueError):patch_controls([bytes(40),bytes(40)],q)

    def test_nonfinite_position_rejected(self):
        p=self.plan();p['replacementBytes']=base64.b64encode(struct.pack('<3f',float('nan'),0,0)).decode()
        with self.assertRaisesRegex(ValueError,'Nonfinite'):patch_controls([b'',bytes(8)+base64.b64decode(p['originalBytes'])],p)

    def test_missing_reference_leaves_car_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);own=root/'car';own.mkdir();marker=own/'Locators.xml';marker.write_text('camera is not a seat')
            result=stage(root/'source.zip',root/'native.zip',own,root/'result',root/'tool')
            self.assertEqual(result['status'],'UNSUPPORTED_DRIVER_LAYOUT');self.assertEqual(marker.read_text(),'camera is not a seat');self.assertFalse(result['rootRetargeted'])

    def test_optional_unsupported_pose_prevents_partial_driver_publication(self):
        import zipfile
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);own=root/'car';drivers=own/'scene/Drivers/default';drivers.mkdir(parents=True)
            names=['idle.gr2','leftRightTurn.gr2','shift.gr2']
            for name in names:(drivers/name).write_bytes(name.encode())
            native=root/'native.zip'
            with zipfile.ZipFile(native,'w') as z:
                for name in names:z.writestr('scene/Drivers/default/'+name,name.encode())
            tool=root/'ModelProbe.dll';tool.with_name('granny2_x64.dll').write_bytes(b'fixture')
            def run(args,**kwargs):
                if Path(args[-2]).name=='shift.gr2':return SimpleNamespace(returncode=1,stderr='Unsupported gesture curve',stdout='')
                Path(args[-1]).write_text(json.dumps(dict(sourceAnchor='anchor_butt',sourcePosition=[0,0,0],sourceSteering=[0,1,0],nativeReference=[0,0,0],translation=[0,0,0],sourceHandAnchors=[])))
                return SimpleNamespace(returncode=0,stderr='',stdout='')
            def patcher(source,plan,dll,destination,helper):
                destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(b'retargeted')
                return dict(unrelatedTracksPreserved=True)
            with patch('driver_alignment.run_process',side_effect=run),patch('driver_alignment.patch_clip',side_effect=patcher):
                result=stage(root/'source.zip',native,own,root/'result',tool)
            self.assertFalse(result['rootRetargeted']);self.assertEqual(result['clips'],[])
            self.assertEqual(len(result['unsupported']),1)
            for name in names:self.assertEqual((drivers/name).read_bytes(),name.encode())

    def test_complete_inventory_is_required_by_audit(self):
        import hashlib
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);paths=[]
            for name in ('idle.gr2','leftRightTurn.gr2','shift.gr2'):
                p=root/'scene/Drivers/default'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(name.encode());paths.append(p)
            report=dict(status=STATUS,rootRetargeted=True,aligned=False,sourceAccurate=False,runtimeVerified=False,sourceAnchor='anchor_butt',nativeReference=[0,0,0],sourcePosition=[1,0,0],translation=[1,0,0],completeNativeClipSetRetargeted=True,unsupported=[],clipInventory=[p.relative_to(root).as_posix() for p in paths],clips=[dict(path=p.relative_to(root).as_posix(),outputSHA256=hashlib.sha256(p.read_bytes()).hexdigest(),unrelatedTracksPreserved=True) for p in paths])
            audit(report,root)
            report['clips'].pop()
            with self.assertRaisesRegex(ValueError,'Incomplete driver'):audit(report,root)

    def test_root_conversion_is_partial_not_full_driver_or_hand_success(self):
        report=dict(status=STATUS,limitations=['native limb pose retained'])
        r=coverage(dict(driverAlignment=report),dict(newCarId=2,newMedia='OWN'))
        self.assertEqual(r['features']['driver']['status'],'PARTIAL');self.assertFalse(r['complete'])
        self.assertEqual(r['features']['animations']['status'],'UNIMPLEMENTED')

    def test_cameras_cannot_supply_driver_root_evidence(self):
        with self.assertRaisesRegex(ValueError,'claim'):audit(dict(status='CAMERA_MOVED',aligned=True),Path('.'))

    def test_tampered_translation_and_output_are_rejected(self):
        import hashlib
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);clip=root/'scene/Drivers/default/idle.gr2';clip.parent.mkdir(parents=True);clip.write_bytes(b'typed native animation')
            turn=clip.with_name('leftRightTurn.gr2');turn.write_bytes(b'preserved native steering motion')
            report=dict(status=STATUS,rootRetargeted=True,aligned=False,sourceAccurate=False,runtimeVerified=False,sourceAnchor='anchor_butt',nativeReference=[0,0,0],sourcePosition=[1,0,0],translation=[1,0,0],clips=[dict(path=p.relative_to(root).as_posix(),outputSHA256=hashlib.sha256(p.read_bytes()).hexdigest(),unrelatedTracksPreserved=True) for p in (clip,turn)])
            audit(report,root)
            bad=copy.deepcopy(report);bad['translation'][0]=2
            with self.assertRaisesRegex(ValueError,'translation'):audit(bad,root)
            bad=copy.deepcopy(report);bad['translation'][0]=float('nan')
            with self.assertRaisesRegex(ValueError,'translation'):audit(bad,root)
            bad=copy.deepcopy(report);bad['clips'].pop()
            with self.assertRaisesRegex(ValueError,'Required driver'):audit(bad,root)
            clip.write_bytes(b'donor replaced output')
            with self.assertRaisesRegex(ValueError,'output'):audit(report,root)
