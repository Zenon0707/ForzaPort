import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest
import zipfile
from locale_layout import recorded_source,mirror_changes,PREFIX
from string_table_codec import hash16,add,read
from incremental_install import remove_strings


def table():
    key=hash16('BASE');pool='Native\0\0'.encode('utf-16le')
    chunks=[struct.pack('<IIHIHI',8+12+len(pool),1,key,0,65535,7)+pool,
            struct.pack('<IIHHI',21,1,key,0,0)+b'BASE\0',struct.pack('<II',8,0),struct.pack('<IIH',10,1,key)]
    header=bytearray(36);header[:4]=b'LSB2';struct.pack_into('<II',header,12,36,4);pos=36
    for i,chunk in enumerate(chunks):struct.pack_into('<I',header,20+4*i,pos);pos+=len(chunk)
    return bytes(header)+b''.join(chunks)


class LocaleLayoutTests(unittest.TestCase):
    def fixture(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);mount=Path(tmp.name)
        logical='mediapc/stripped/stringtables/EN.zip';physical=logical.replace('mediapc/','media/')
        overlay=mount/logical;native=mount/physical
        for p in (overlay,native):p.parent.mkdir(parents=True)
        with zipfile.ZipFile(overlay,'w') as z:z.writestr('Data_Car.str',table())
        before=hashlib.sha256(overlay.read_bytes()).hexdigest()
        inserted,_=add(table(),{'IMPORTED':'Source vehicle'})
        with zipfile.ZipFile(native,'w') as z:z.writestr('Data_Car.str',inserted)
        operation=dict(manifest=dict(entries=[dict(logical=logical,physical=physical)]),
                       files=[dict(path=PREFIX+physical,before=before)],strings={logical:{'Data_Car.str':{'IMPORTED':'Source vehicle'}}})
        return mount,logical,operation,overlay,native

    def test_receipt_physical_path_corrects_stale_overlay_lookup(self):
        mount,logical,operation,overlay,native=self.fixture()
        self.assertEqual(recorded_source(operation,mount,logical),native)
        with zipfile.ZipFile(native) as z:
            cleaned=remove_strings(z.read('Data_Car.str'),{'IMPORTED':'Source vehicle'})
        self.assertNotIn(hash16('IMPORTED'),read(cleaned)['values'])
        self.assertEqual(read(cleaned)['values'][hash16('BASE')],'Native')
        self.assertEqual(len(mirror_changes(mount,logical,mount/'staged')),2)

    def test_modified_overlay_refused_instead_of_overwritten(self):
        mount,logical,operation,overlay,native=self.fixture();overlay.write_bytes(b'independent changes')
        with self.assertRaises((ValueError,zipfile.BadZipFile)):recorded_source(operation,mount,logical)

    def test_recompressed_stale_mirror_needs_full_semantic_equality(self):
        mount,logical,operation,overlay,native=self.fixture()
        operation['files'][0]['before']='older historical byte hash'
        self.assertEqual(recorded_source(operation,mount,logical),native)
        altered,_=add(table(),{'OTHER_MOD':'Keep this'})
        with zipfile.ZipFile(overlay,'w') as z:z.writestr('Data_Car.str',altered)
        with self.assertRaisesRegex(ValueError,'changed independently'):recorded_source(operation,mount,logical)

    def test_guard_still_checks_owned_value_in_correct_archive(self):
        mount,logical,operation,overlay,native=self.fixture()
        with zipfile.ZipFile(recorded_source(operation,mount,logical)) as z:
            with self.assertRaisesRegex(ValueError,'localization was changed'):
                remove_strings(z.read('Data_Car.str'),{'IMPORTED':'Wrong expected value'})

    def test_tampered_physical_path_and_missing_journal_refused(self):
        mount,logical,operation,overlay,native=self.fixture()
        operation['manifest']['entries'][0]['physical']='media/another.zip'
        with self.assertRaisesRegex(ValueError,'routing'):recorded_source(operation,mount,logical)
        operation['manifest']['entries'][0]['physical']=logical.replace('mediapc/','media/')
        operation['files']=[]
        with self.assertRaisesRegex(ValueError,'journal'):recorded_source(operation,mount,logical)
