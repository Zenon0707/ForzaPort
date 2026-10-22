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
