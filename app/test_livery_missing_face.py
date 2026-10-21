import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile
from livery_adapter import FACES, normalize_xml, stage
from test_integration import dds


class MissingMaskTests(unittest.TestCase):
    def test_disabled_projector_needs_no_coordinates(self):
        xml=('<Masks>'+''.join('<'+f+' valid="false"/>' for f in FACES)+'</Masks>').encode()
        self.assertIn(b'valid="false"', normalize_xml(xml,512))

    def test_missing_disabled_mask_is_neutral_and_copied_only_after_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); source=root/'source.zip';native=root/'native.zip';own=root/'own';own.mkdir()
            xml=('<Masks>'+''.join('<'+f+' valid="false"/>' if f=='wing' else
                  '<'+f+' valid="true" xorigin="0" left="0" right="1"/>' for f in FACES)+'</Masks>').encode()
            with zipfile.ZipFile(source,'w') as z:
                z.writestr('LiveryMasks/Masks.xml',xml)
                for face in FACES[:-1]:z.writestr('LiveryMasks/'+face+'.swatchbin',b'fixture')
            with zipfile.ZipFile(native,'w') as z:z.writestr('LiveryMasks/front.swatchbin',b'fixture')
            def execute(args, **kwargs):
                if args[2]=='--pc-texture-dds':Path(args[5]).write_bytes(dds())
                elif args[2]=='--pc-texture-from-dds':
                    if Path(args[5]).stem=='wing':self.assertEqual(set(Path(args[5]).read_bytes()[148:]),{0})
                elif args[2]=='--texture-resize':
                    folder=Path(args[5]);folder.mkdir()
                    (folder/'converted.swatchbin').write_bytes(b'converted')
                    (folder/'validation.json').write_text(json.dumps(dict(width=1024,height=1024,rows=[dict(roundtripExact=True)])))
            with patch('livery_adapter.run_process',side_effect=execute):
                report=stage(source,native,own,root/'out',root/'tool',root/'runtime')
            self.assertTrue(report['masks'][-1]['disabled'])
            self.assertTrue(report['masks'][-1]['sourceMaskMissing'])
            self.assertTrue((own/'LiveryMasks/wing.swatchbin').is_file())
