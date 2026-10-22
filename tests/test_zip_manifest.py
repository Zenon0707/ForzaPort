"""Manifest offsets and merge/undo tests; no game files are touched."""
import os
import tempfile
import unittest
from pathlib import Path
import zipfile

import zip_manifest as manifests

def make_zip(path, names):
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for name in names:
            z.writestr(name, (name + '\n').encode() * 20)
    return path


class ZipManifestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.native = make_zip(self.base / 'native.zip', ['native.bin'])
        self.car = make_zip(self.base / 'car.zip', ['car.bin', 'scene.bin'])
        self.locale = make_zip(self.base / 'en.zip', ['Data_Car.str'])
        self.manifest = self.base / 'media/zipmanifest.xml'
        self.manifest.parent.mkdir(parents=True)
        self.native_entry = manifests.entry_for(self.native, 'game:\\media\\cars\\native.zip')
        self.native_bytes = manifests.render('3', [self.native_entry])
        self.manifest.write_bytes(self.native_bytes)

    def test_offsets_match_zipfile_and_bad_archives_are_rejected(self):
        info = manifests.central_directory(self.car)
        with zipfile.ZipFile(self.car) as z:
            self.assertEqual(int(info['direntries']), len(z.infolist()))
            self.assertEqual(int(info['dirstart']), z.start_dir)
        self.assertEqual(int(info['dirstart']) + int(info['dirsize']), self.car.stat().st_size)
        broken = self.base / 'broken.zip'
        broken.write_bytes(self.car.read_bytes()[:-12])
        with self.assertRaisesRegex(manifests.ManifestError, 'end-of-central-directory'):
            manifests.central_directory(broken)
        duplicate = self.base / 'duplicate.zip'
        with zipfile.ZipFile(duplicate, 'w') as z:
            z.writestr('A.bin', b'a')
            z.writestr('a.bin', b'b')
        with self.assertRaisesRegex(manifests.ManifestError, 'Duplicate'):
            manifests.central_directory(duplicate)

    def test_dirsize_covers_the_complete_archive_tail_and_comment(self):
        archive = self.base / 'commented.zip'
        comment = b'forzaport archive comment'
        with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('car.bin', b'car\n' * 2000)
            z.comment = comment
        info = manifests.central_directory(archive)
        data = archive.read_bytes()
        start = int(info['dirstart'])
        self.assertEqual(start + int(info['dirsize']), len(data))
        self.assertEqual(data[start:start + 4], b'PK\x01\x02')
        self.assertEqual(data[-(22 + len(comment)):-len(comment)][:4], b'PK\x05\x06')
        self.assertEqual(data[-len(comment):], comment)

    def test_merge_preserves_base_is_idempotent_and_omits_cleanly(self):
        overlay = self.base / 'mediapc/zipmanifest.xml'
        overlay.parent.mkdir(parents=True)
        car_path = 'game:\\media\\cars\\car.zip'
        locale_path = 'game:\\media\\stripped\\stringtables\\en.zip'
        replacements = [(self.car, car_path, True, 'mediapc/cars/car.zip'),
                        (self.locale, locale_path, False, 'mediapc/stripped/stringtables/EN.zip')]
        data, details = manifests.merge(self.manifest, overlay, replacements)
        self.assertEqual(self.manifest.read_bytes(), self.native_bytes)
        self.assertTrue(data.startswith(b'\xef\xbb\xbf'))
        overlay.write_bytes(data)
        version, entries = manifests.load(overlay)
        self.assertEqual(version, '3')
        keys = {e['path'].casefold() for e in entries}
        self.assertIn(car_path.casefold(), keys)
        self.assertIn(locale_path.casefold(), keys)
        self.assertEqual(int(next(e for e in entries if e['path'].casefold() == car_path.casefold())['dirstart']),
                         int(manifests.central_directory(self.car)['dirstart']))
        for detail in details:
            archive = self.car if detail['path'].casefold() == car_path.casefold() else self.locale
            self.assertEqual(int(detail['entry']['dirstart']) + int(detail['entry']['dirsize']),
                             archive.stat().st_size)
        again, _ = manifests.merge(self.manifest, overlay, replacements)
        self.assertEqual(again, data)
        clean = self.base / 'mediapc/clean.xml'
        clean.write_bytes(manifests.merge(self.manifest, self.base / 'mediapc/missing.xml',
                                          [replacements[0]])[0])
        self.assertIsNone(manifests.omit(self.manifest, clean,
                                         [dict(path=car_path, entry=details[0]['entry'])], []))
        changed = manifests.omit(self.manifest, overlay,
                                 [dict(path=car_path, entry=details[0]['entry'])],
                                 [dict(path=locale_path, entry=details[1]['entry'])])
        self.assertIsNotNone(changed)
        self.assertEqual(self.manifest.read_bytes(), self.native_bytes)

    def test_preflight_blocks_stale_or_incomplete_overlays(self):
        manifests.preflight(self.base, 'CAR_A')
        overlay = self.base / 'mediapc/zipmanifest.xml'
        stale = manifests.render('3', [self.native_entry,
                                      manifests.entry_for(self.car, 'game:\\media\\cars\\car_a.zip')])
        overlay.parent.mkdir(parents=True)
        overlay.write_bytes(stale)
        with self.assertRaisesRegex(manifests.ManifestError, 'already registered'):
            manifests.preflight(self.base, 'CAR_A')
        overlay.write_bytes(manifests.render('3', []))
        with self.assertRaisesRegex(manifests.ManifestError, 'incomplete'):
            manifests.preflight(self.base, 'CAR_A')

    def test_install_paths_are_exact_and_case_folded(self):
        self.assertEqual(manifests.install_path('mediapc/cars/CAR_A.zip', 'CAR_A'), 'mediapc/cars/car_a.zip')
        self.assertEqual(manifests.install_path('mediapc/cars/_library/scene/wheels/CAR_A.zip', 'CAR_A'),
                         'mediapc/cars/_library/scene/wheels/car_a.zip')
        self.assertEqual(manifests.install_path('mediapc/stripped/stringtables/GB.zip', 'CAR_A'),
                         'media/stripped/stringtables/GB.zip')
        self.assertEqual(manifests.install_path('mediapc/cars/car_a/model', 'CAR_A'),
                         'mediapc/cars/car_a/model')

    def test_new_archives_use_loose_mount_with_native_virtual_identity(self):
        # Model the official runtime's mediapc -> game:\media mount. A new
        # archive is absent from the native hash-filtered volume's allowlist.
        for logical in ('mediapc/cars/CAR_A.zip',
                        'mediapc/cars/_library/scene/wheels/CAR_A.zip'):
            physical = manifests.install_path(logical, 'CAR_A')
            virtual = manifests.virtual_path(physical)
            self.assertTrue(physical.startswith('mediapc/'))
            self.assertTrue(virtual.startswith('game:\\media\\cars\\'))
            mounted_path = 'mediapc/' + virtual[len('game:\\media\\'):].replace('\\', '/')
            self.assertEqual(mounted_path, physical)

    def test_setup_detects_stale_mirrors_and_stale_manifest_spans(self):
        entries=[]
        for language in ('en','gb'):
            target=self.base/'media/stripped/stringtables'/(language+'.zip');target.parent.mkdir(parents=True,exist_ok=True)
            make_zip(target,['Data_Car.str']);entries.append(manifests.entry_for(target,'game:\\media\\stripped\\stringtables\\'+language+'.zip'))
        self.manifest.write_bytes(manifests.render('3',entries))
        self.assertEqual(len(manifests.check_shared_routes(self.base)['checked']),2)
        shadow=self.base/'mediapc/stripped/stringtables/en.zip';shadow.parent.mkdir(parents=True)
        make_zip(shadow,['different.str'])
        with self.assertRaisesRegex(manifests.ManifestError,'Different locale ZIPs'):manifests.check_shared_routes(self.base)
        shadow.unlink();make_zip(self.base/'media/stripped/stringtables/en.zip',['different.str','extra.str'])
        with self.assertRaisesRegex(manifests.ManifestError,'matching manifest'):manifests.check_shared_routes(self.base)


if __name__ == '__main__':
    unittest.main()
