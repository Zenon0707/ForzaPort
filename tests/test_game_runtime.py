"""Dependency installation tests on disposable files, never the real game."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import game_runtime as runtime


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name);self.root=self.base/'game';self.root.mkdir()
        (self.root/'azimuth.exe').write_bytes(b'known host')
        tls=self.root/'data/bin/azimuth-tls.dll';tls.parent.mkdir(parents=True);tls.write_bytes(b'known tls')
        self.payload=self.base/'Runtime';self.payload.mkdir();(self.payload/'winmm.dll').write_bytes(b'known proxy')
        for name,value in [('HOST_SHA256',b'known host'),('TLS_SHA256',b'known tls'),('PROXY_SHA256',b'known proxy')]:
            p=patch.object(runtime,name,hashlib.sha256(value).hexdigest());p.start();self.addCleanup(p.stop)
        p=patch('install_package.closed');self.closed=p.start();self.addCleanup(p.stop)

    def test_missing_hook_is_not_a_ready_install(self):
        with self.assertRaisesRegex(ValueError,'media-override'):runtime.check(self.root)

    def test_experiment_requires_explicit_opt_in_and_restores_standard_proxy(self):
        experimental=b'experimental steering';sha=hashlib.sha256(experimental).hexdigest()
        folder=self.base/'ExperimentalRuntime';folder.mkdir();(folder/'winmm.dll').write_bytes(experimental)
        runtime.install(self.root,self.payload)
        with patch.object(runtime,'experimental_hash',return_value=sha):
            with self.assertRaisesRegex(ValueError,'payload hash'):runtime.install(self.root,folder)
            receipt=runtime.install(self.root,folder,experimental=True)['receipt']
            self.assertEqual(runtime.require_experimental(self.root)['proxySHA256'],sha)
            runtime.undo(self.root,receipt)
            self.assertEqual((self.root/'winmm.dll').read_bytes(),b'known proxy')
            with self.assertRaisesRegex(ValueError,'experimental suspension'):runtime.require_experimental(self.root)

    def test_standard_runtime_cannot_silently_disable_active_experimental_import(self):
        experimental=b'experimental steering';sha=hashlib.sha256(experimental).hexdigest()
        (self.root/'winmm.dll').write_bytes(experimental)
        (self.root/'_forzaport-incremental.json').write_text(json.dumps({'imports':{'source':{'mediaName':'OWN_CAR'}}}))
        from roster_plan import MOUNT
        profile=self.root/MOUNT/'mediapc/cars/own_car.fpsteering';profile.parent.mkdir(parents=True);profile.write_bytes(b'fixture')
        with patch.object(runtime,'experimental_hash',return_value=sha):
            with self.assertRaisesRegex(ValueError,'Undo experimental'):runtime.install(self.root,self.payload)
        self.assertEqual((self.root/'winmm.dll').read_bytes(),experimental)

    def test_root_executable_finds_runtime_under_dependencies(self):
        folder=self.base/'portable/Dependencies/Runtime';folder.mkdir(parents=True)
        (folder/'winmm.dll').write_bytes(b'known proxy')
        with patch.object(runtime.sys,'frozen',True,create=True),patch.object(runtime.sys,'executable',str(self.base/'portable/ForzaPort.exe')):
            self.assertEqual(runtime.bundled_folder(),folder)

    def test_unknown_host_and_tls_refused_before_writes(self):
        (self.root/'azimuth.exe').write_bytes(b'0.9.9')
        with self.assertRaisesRegex(ValueError,'0.9.9'):runtime.install(self.root,self.payload)
        self.assertFalse((self.root/'winmm.dll').exists())
        (self.root/'azimuth.exe').write_bytes(b'known host')
        (self.root/'data/bin/azimuth-tls.dll').write_bytes(b'unknown tls')
        with self.assertRaisesRegex(ValueError,'vendor DLL'):runtime.install(self.root,self.payload)

    def test_setup_is_idempotent_and_undo_preserves_vendor_files(self):
        result=runtime.install(self.root,self.payload)
        self.assertTrue(result['changed']);self.assertFalse(runtime.install(self.root,self.payload)['changed'])
        self.assertIn('GAMEPLAY_UNPROVEN',runtime.check(self.root)['status'])
        runtime.undo(self.root,result['receipt'])
        self.assertFalse((self.root/'winmm.dll').exists())
        self.assertEqual((self.root/'azimuth.exe').read_bytes(),b'known host')
        self.assertEqual((self.root/'data/bin/azimuth-tls.dll').read_bytes(),b'known tls')

    def test_other_mod_and_tampered_payload_refused(self):
        (self.payload/'winmm.dll').write_bytes(b'tampered')
        with self.assertRaisesRegex(ValueError,'payload hash'):runtime.install(self.root,self.payload)
        (self.payload/'winmm.dll').write_bytes(b'known proxy');(self.root/'winmm.dll').write_bytes(b'other mod')
        with self.assertRaisesRegex(ValueError,'Another winmm'):runtime.install(self.root,self.payload)
        self.assertEqual((self.root/'winmm.dll').read_bytes(),b'other mod')

    def test_known_legacy_upgrade_has_verified_backup_and_undo(self):
        legacy=b'known legacy';hashvalue=hashlib.sha256(legacy).hexdigest()
        (self.root/'winmm.dll').write_bytes(legacy)
        (self.root/'FH2_ExtraOptions.ini').write_text('[Global]\nEnabled=1\n[Files]\nEnableMediaOverrides=1\n')
        with patch.object(runtime,'LEGACY_PROXY_SHA256',hashvalue):
            result=runtime.install(self.root,self.payload)
            self.assertEqual((self.root/'winmm.dll').read_bytes(),b'known proxy')
            runtime.undo(self.root,result['receipt'])
            self.assertEqual((self.root/'winmm.dll').read_bytes(),legacy)

    def test_required_ini_options_are_automatic_and_unrelated_settings_preserved(self):
        ini=self.root/'FH2_ExtraOptions.ini';original='; owner comment\n[Global]\nEnabled=0\n[PhotoMode]\nFreeCamera=0\n'
        ini.write_text(original);result=runtime.install(self.root,self.payload)
        self.assertIn('; owner comment',ini.read_text());self.assertIn('FreeCamera=0',ini.read_text())
        self.assertIn('EnableMediaOverrides=1',ini.read_text());runtime.undo(self.root,result['receipt'])
        self.assertEqual(ini.read_text(),original)

    def test_undo_blocks_installed_cars_and_changed_settings(self):
        result=runtime.install(self.root,self.payload)
        registry=self.root/'_forzaport-incremental.json';registry.write_text(json.dumps(dict(imports={'car':{}})))
        with self.assertRaisesRegex(ValueError,'Undo imported cars'):runtime.undo(self.root,result['receipt'])
        registry.unlink();(self.root/'FH2_ExtraOptions.ini').write_text('changed')
        with self.assertRaisesRegex(ValueError,'changed since'):runtime.undo(self.root,result['receipt'])

    def test_failure_rolls_back_new_files(self):
        with patch.object(runtime,'check',side_effect=ValueError('simulated failure')):
            with self.assertRaisesRegex(ValueError,'simulated'):runtime.install(self.root,self.payload)
        self.assertFalse((self.root/'winmm.dll').exists());self.assertFalse((self.root/'FH2_ExtraOptions.ini').exists())

    def test_add_car_checks_runtime_before_recipient_mutation(self):
        import incremental_install
        with patch('game_runtime.check',side_effect=ValueError('runtime missing')),patch('incremental_install.prepare') as prepare:
            with self.assertRaisesRegex(ValueError,'runtime missing'):
                incremental_install.run(self.base/'package',self.root,self.root/'Mount','install',None)
            prepare.assert_not_called()


if __name__=='__main__':unittest.main()
