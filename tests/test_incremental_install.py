"""Multi-car isolated fixtures; no live game, executable or saves are accessed."""
import contextlib
import json
from pathlib import Path
import shutil
import sqlite3
import struct
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import incremental_install as installer
import registration_delta as delta
from package_validation import validate
from asset_package import finalize

class IncrementalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.base=Path(self.tmp.name)
        self.root=self.base/'recipient';self.root.mkdir();(self.root/'azimuth.exe').write_bytes(b'not an executable')
        self.mount=self.root/'Anthem_1.0.0.64_x64__8wekyb3d8bbwe/Mount'
        self.native=self.mount/'media/stripped/gamedbRC.slt';self.native.parent.mkdir(parents=True)
        import zip_manifest
        (self.mount/'media/zipmanifest.xml').write_bytes(zip_manifest.render('3',[]))
        with contextlib.closing(sqlite3.connect(self.native)) as c,c:
            c.executescript('CREATE TABLE Data_Car(Id INTEGER PRIMARY KEY, MediaName TEXT, MakeID INT, ModelId INT, StockWheelID INT, BaseCost INT, Thumbnail TEXT);'
                'CREATE TABLE List_CarMake(ID INTEGER PRIMARY KEY, ManufacturerCode TEXT, DisplayName TEXT);'
                'CREATE TABLE List_Wheels(ID INTEGER PRIMARY KEY,MediaName TEXT,IconPath TEXT);'
                'CREATE TABLE List_UpgradeRearWing(Id INTEGER PRIMARY KEY, Ordinal INT, Price INT);'
                'CREATE TABLE Data_Engine(EngineID INTEGER PRIMARY KEY, MediaName TEXT);'
                'CREATE TABLE List_UpgradeEngine(Id INTEGER PRIMARY KEY,Ordinal INT,EngineID INT);'
                'CREATE TABLE List_TorqueCurve(TorqueCurveID INTEGER PRIMARY KEY,TorqueScale REAL);'
                'CREATE TABLE List_UpgradeEngineCamshaft(Id INTEGER PRIMARY KEY,EngineID INT,TorqueCurveFullThrottleID INT);'
                'INSERT INTO List_CarMake VALUES(7,"native","native name");'
                'INSERT INTO List_Wheels VALUES(20,"native","native");'
                'INSERT INTO Data_Car VALUES(11,"native",7,11,20,123,"native image");')
        self.native_bytes=self.native.read_bytes()
        self.closed=patch('install_package.closed');self.closed.start();self.addCleanup(self.closed.stop)
        self.runtime=patch('game_runtime.check');self.runtime.start();self.addCleanup(self.runtime.stop)
        self.scene=patch('incremental_install.rebind_scene');self.scene.start();self.addCleanup(self.scene.stop)

    def package(self,name,make='native'):
        package=self.base/name;files=package/'files';db=files/delta.DB;db.parent.mkdir(parents=True);db.write_bytes(self.native_bytes)
        with contextlib.closing(sqlite3.connect(db)) as c,c:
            makeid=7
            if make!='native':c.execute('INSERT INTO List_CarMake VALUES(8,?,?)',(make,make+' name'));makeid=8
            c.execute('INSERT INTO Data_Car VALUES(12,?,?,12,21,456,?)',(name,makeid,'game:/media/stripped/RC0/Thumbnail_12.png'))
            c.execute('INSERT INTO List_Wheels VALUES(21,?,?)',(name,name))
            c.execute('INSERT INTO List_UpgradeRearWing VALUES(1,12,200)')
            c.execute('INSERT INTO Data_Engine VALUES(1,?)',(name,))
            c.execute('INSERT INTO List_UpgradeEngine VALUES(1,12,1)')
            c.execute('INSERT INTO List_TorqueCurve VALUES(1,1.5)')
            c.execute('INSERT INTO List_UpgradeEngineCamshaft VALUES(1,1,1)')
        own=files/'mediapc/cars'/name.lower();own.mkdir(parents=True)
        (own/(name+'.carbin')).write_bytes(b'scene fixture')
        wheel=own/'scene/_library/scene/wheels'/(name+'_wheelLF.modelbin');wheel.parent.mkdir(parents=True);wheel.write_bytes(b'burG'+b'\0'*12)
        finalize(files,name,'native')
        (package/'package.json').write_text(json.dumps(dict(newCarId=12,newMedia=name,donorMedia='native',sourceCar=dict(sourceGame='FH6',mediaName='SOURCE_'+name),limitations=[])))
        delta.reseal(package);delta.seal(package,self.native,self.mount);validate(package)
        return package

    def install(self,package):
        installer.run(package,self.root,self.mount,'install',None)
        return next(p for p in (self.root/'_forzaport-backups').glob('*/receipt.json') if json.loads(p.read_text()).get('sourceKey')==installer.source_key(delta.load(package)))

    def test_new_archive_manifest_resolves_through_official_loose_mount_and_undo(self):
        import zip_manifest
        package=self.package('GENERIC_ARCHIVE')
        receipt=self.install(package)
        operation=json.loads(receipt.read_text())
        owned=[x for x in operation['manifest']['entries'] if x['owned']]
        self.assertEqual(len(owned),2)
        # Staging keeps the complete editable tree, but runtime deployment has
        # one authoritative representation. Official folder mounts outrank ZIPs.
        self.assertTrue((package/'files/mediapc/cars/generic_archive/GENERIC_ARCHIVE.carbin').is_file())
        self.assertFalse((self.mount/'mediapc/cars/generic_archive').exists())
        self.assertFalse(any('/cars/generic_archive/' in x['path'].lower() for x in operation['files']))
        for entry in owned:
            virtual=entry['path']
            self.assertTrue(virtual.startswith('game:\\media\\'))
            mapped=self.mount/'mediapc'/virtual[len('game:\\media\\'):].replace('\\','/')
            self.assertEqual(mapped,self.mount/entry['physical'])
            self.assertTrue(mapped.is_file())
            self.assertEqual(zip_manifest.central_directory(mapped),
                             {k:entry['entry'][k] for k in ['dirstart','dirsize','direntries']})
            self.assertFalse((self.mount/entry['physical'].replace('mediapc/','media/',1)).exists())
        installer.undo(receipt,self.root,self.mount,confirm_unused=True)
        for entry in owned:self.assertFalse((self.mount/entry['physical']).exists())

    def cars(self):
        with contextlib.closing(delta.connect(delta.effective(self.mount,delta.DB))) as c:return list(c.execute('SELECT Id,MediaName FROM Data_Car ORDER BY Id'))

    def test_repeated_import_middle_undo_fourth_import_and_all_namespaces(self):
        packages=[self.package(n) for n in ['GR_FIXTURE','POR_FIXTURE','OTHER_FIXTURE','FOURTH_FIXTURE']]
        receipts=[self.install(p) for p in packages[:3]]
        self.assertEqual([n for _,n in self.cars()],['native','GR_FIXTURE','POR_FIXTURE','OTHER_FIXTURE'])
        with contextlib.closing(delta.connect(self.mount/delta.DB)) as c:
            for t,k in [('List_Wheels','ID'),('Data_Engine','EngineID'),('List_UpgradeRearWing','Id'),('List_TorqueCurve','TorqueCurveID')]:
                values=[r[0] for r in c.execute('SELECT '+k+' FROM '+t)];self.assertEqual(len(values),len(set(values)))
            self.assertEqual(c.execute('SELECT BaseCost FROM Data_Car WHERE Id=11').fetchone(),(123,))
            self.assertEqual(c.execute('SELECT count(*) FROM List_UpgradeEngineCamshaft a JOIN Data_Engine e ON a.EngineID=e.EngineID JOIN List_TorqueCurve t ON a.TorqueCurveFullThrottleID=t.TorqueCurveID').fetchone(),(3,))
        with self.assertRaisesRegex(ValueError,'explicit confirmation'):installer.undo(receipts[1],self.root,self.mount)
        installer.undo(receipts[1],self.root,self.mount,True)
        self.install(packages[3]);self.assertEqual([n for _,n in self.cars()],['native','GR_FIXTURE','OTHER_FIXTURE','FOURTH_FIXTURE'])
        self.assertEqual(self.native.read_bytes(),self.native_bytes)

    def test_removed_car_and_part_identities_are_not_recycled(self):
        a=self.package('REMOVED');self.install(a)
        receipt=next((self.root/'_forzaport-backups').glob('incremental-*/receipt.json'))
        first=json.loads(receipt.read_text());installer.undo(receipt,self.root,self.mount,True)
        self.install(self.package('NEXT'))
        current=installer.registry(self.root)['imports']['FH6:source_next']
        self.assertGreater(current['carId'],first['carId'])
        with contextlib.closing(delta.connect(self.mount/delta.DB)) as c:
            self.assertGreater(c.execute('SELECT max(Id) FROM List_UpgradeRearWing').fetchone()[0],max(first['idMaps']['List_UpgradeRearWing'].values()))

    def test_duplicate_source_refused_and_package_has_no_database(self):
        p=self.package('CAR_A');self.install(p)
        with self.assertRaisesRegex(ValueError,'already imported'):self.install(p)
        self.assertFalse((p/'files'/delta.DB).exists());self.assertIn('rows',delta.load(p))

    def test_unrelated_modification_is_preserved_when_importing_again(self):
        p=self.package('CAR_A');q=self.package('CAR_B');self.install(p)
        with contextlib.closing(sqlite3.connect(self.mount/delta.DB)) as c,c:c.execute('UPDATE Data_Car SET BaseCost=999 WHERE Id=11')
        self.install(q)
        with contextlib.closing(delta.connect(self.mount/delta.DB)) as c:self.assertEqual(c.execute('SELECT BaseCost FROM Data_Car WHERE Id=11').fetchone(),(999,))

    def test_shared_manufacturer_reuse_and_dependent_removal_refusal(self):
        a=self.package('CAR_A','newmake');b=self.package('CAR_B','newmake');receipt=self.install(a);self.install(b)
        with contextlib.closing(delta.connect(self.mount/delta.DB)) as c:self.assertEqual(c.execute('SELECT count(*) FROM List_CarMake').fetchone(),(2,))
        with self.assertRaisesRegex(ValueError,'referenced'):installer.undo(receipt,self.root,self.mount,True)

    def test_unknown_schema_and_tampered_delta_refused(self):
        p=self.package('CAR_A');d=delta.load(p)
        with contextlib.closing(sqlite3.connect(self.native)) as c,c:c.execute('ALTER TABLE Data_Car ADD COLUMN surprise INT')
        with self.assertRaisesRegex(ValueError,'schema'):installer.apply_database(d,self.native,self.base/'bad.sqlite')
        (p/'registration-delta.json').write_text('{}')
        with self.assertRaisesRegex(ValueError,'integrity'):delta.load(p)

    def test_failure_restores_db_assets_and_registry(self):
        p=self.package('CAR_A');self.install(p);q=self.package('CAR_B');before=(self.mount/delta.DB).read_bytes();reg=(self.root/'_forzaport-incremental.json').read_bytes()
        original=installer.os.replace
        def fail(source,target):
            if str(target).endswith('_forzaport-incremental.json'):raise OSError('injected failure')
            return original(source,target)
        # Fail only the forward registry write, allow rollback to restore it.
        fired=[]
        def once(source,target):
            if not fired and str(target).endswith('_forzaport-incremental.json'):fired.append(True);raise OSError('injected failure')
            return original(source,target)
        with patch.object(installer.os,'replace',side_effect=once),self.assertRaises(OSError):self.install(q)
        self.assertEqual((self.mount/delta.DB).read_bytes(),before);self.assertEqual((self.root/'_forzaport-incremental.json').read_bytes(),reg)
        self.assertFalse((self.mount/'mediapc/cars/car_b/CAR_B.carbin').exists())

    def test_changed_imported_row_blocks_undo(self):
        receipt=self.install(self.package('CAR_A'))
        with contextlib.closing(sqlite3.connect(self.mount/delta.DB)) as c,c:c.execute('UPDATE Data_Car SET BaseCost=55 WHERE Id=12')
        with self.assertRaisesRegex(ValueError,'changed'):installer.undo(receipt,self.root,self.mount,True)

    def test_repeated_nonunique_position_groups_preserve_multiplicity(self):
        with contextlib.closing(sqlite3.connect(self.native)) as c,c:c.execute('CREATE TABLE CarPartPositions(ID INT,Ordinal INT,PartId INT)')
        self.native_bytes=self.native.read_bytes();p=self.package('CAR_A')
        # Recreate a completed conversion with two equal native position rows.
        d=delta.load(p);d['rows']['CarPartPositions']=[dict(ID=1,Ordinal=12,PartId=0)]*2;d['keys']['CarPartPositions']='ID'
        with contextlib.closing(delta.connect(self.native)) as c:d['links']['CarPartPositions']={k:list(v) for k,v in delta.links(c,'CarPartPositions').items()}
        raw=json.dumps(d).encode();(p/'registration-delta.json').write_bytes(raw);m=json.loads((p/'package.json').read_text());m['registrationDelta']['sha256']=__import__('hashlib').sha256(raw).hexdigest();(p/'package.json').write_text(json.dumps(m))
        receipt=self.install(p)
        with contextlib.closing(delta.connect(self.mount/delta.DB)) as c:self.assertEqual(c.execute('SELECT count(*) FROM CarPartPositions').fetchone(),(2,))
        installer.undo(receipt,self.root,self.mount,True)
        with contextlib.closing(delta.connect(self.mount/delta.DB)) as c:self.assertEqual(c.execute('SELECT count(*) FROM CarPartPositions').fetchone(),(0,))

    def test_interrupted_journal_recovery_and_scope_guard(self):
        receipt=self.install(self.package('CAR_A'));m=json.loads(receipt.read_text());m['status']='INSTALLING';receipt.write_text(json.dumps(m))
        with self.assertRaisesRegex(RuntimeError,'Interrupted'):installer.no_pending(self.root)
        installer.recover(receipt,self.root)
        self.assertEqual(self.cars(),[(11,'native')]);self.assertEqual(self.native.read_bytes(),self.native_bytes)
        m['files'][0]['path']='azimuth.exe';receipt.write_text(json.dumps(m))
        with self.assertRaisesRegex(ValueError,'scope'):installer.recover(receipt,self.root)

    def test_portable_export_and_extraction_exclude_database(self):
        from export_package import export
        from portable_import import extract
        p=self.package('CAR_A');archive=self.base/'export.zip';export(p,archive)
        with zipfile.ZipFile(archive) as z:
            self.assertIn('registration-delta.json',z.namelist());self.assertFalse(any(n.endswith('.slt') for n in z.namelist()))
        dest=self.base/'extracted';extract(archive,dest);validate(dest);self.install(dest)
        bad=self.base/'bad.zip'
        with zipfile.ZipFile(bad,'w') as z:z.writestr('../outside','bad')
        with self.assertRaisesRegex(ValueError,'Unsafe'):extract(bad,self.base/'bad')

    def test_locale_collision_rebase_and_middle_key_removal(self):
        from string_table_codec import hash16,add,read
        name='BASE';k=hash16(name);pool='Native\0\0'.encode('utf-16le')
        chunks=[struct.pack('<IIHIHI',8+12+len(pool),1,k,0,65535,7)+pool,
                struct.pack('<IIHHI',8+8+5,1,k,0,0)+b'BASE\0',struct.pack('<II',8,0),struct.pack('<IIH',10,1,k)]
        header=bytearray(36);header[:4]=b'LSB2';struct.pack_into('<II',header,12,36,4);pos=36
        for i,c in enumerate(chunks):struct.pack_into('<I',header,20+4*i,pos);pos+=len(c)
        native=bytes(header)+b''.join(chunks);read(native)
        relative=delta.LOCALES[0];source=self.mount/relative.replace('mediapc/','media/');source.parent.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(source,'w') as z:z.writestr('Data_Car.str',native)
        token='_&'+str(hash16('Data_Car')<<16|hash16('BASE'))
        d=dict(strings={relative:{'Data_Car.str':{'BASE':'Imported'}}})
        files=self.base/'strings';tokens,added=delta.merge_strings(d,self.mount,files)
        self.assertNotEqual(tokens[token],token)
        with zipfile.ZipFile(files/relative) as z:
            data=z.read('Data_Car.str');later,_=add(data,{'LATER':'Keep later import'})
            removed=installer.remove_strings(later,added[relative]['Data_Car.str']);state=read(removed)
            self.assertEqual(state['values'][hash16('BASE')],'Native');self.assertEqual(state['values'][hash16('LATER')],'Keep later import')

    def test_overlay_appearing_during_prepare_is_not_overwritten(self):
        p=self.package('CAR_A')
        def race(*args):
            overlay=self.mount/delta.DB;overlay.parent.mkdir(parents=True,exist_ok=True);overlay.write_bytes(self.native_bytes)
        with patch('incremental_install.rebind_scene',side_effect=race),self.assertRaisesRegex(RuntimeError,'changed during staging'):
            self.install(p)
        self.assertEqual((self.mount/delta.DB).read_bytes(),self.native_bytes)
        self.assertFalse((self.root/'_forzaport-incremental.json').exists())

    def test_legacy_source_registry_blocks_duplicate(self):
        p=self.package('CAR_A');legacy=self.root/'_forzaport-imports.json'
        legacy.write_text(json.dumps(dict(imports={'SOURCE_CAR_A':dict(carId=11,mediaName='native')})))
        with self.assertRaisesRegex(ValueError,'previous importer'):self.install(p)

    def test_recovery_can_clear_only_a_dead_installer_lock(self):
        from install_package import target_lock
        lock=self.root/'_forzaport-install.lock';lock.write_text('12345')
        with patch('install_package.process_alive',return_value=True),self.assertRaisesRegex(RuntimeError,'still owns'):
            with target_lock(self.root,recover_stale=True):pass
        self.assertTrue(lock.exists())
        with patch('install_package.process_alive',return_value=False):
            with target_lock(self.root,recover_stale=True):self.assertTrue(lock.exists())
        self.assertFalse(lock.exists())

    def test_removed_car_can_be_imported_again_without_stale_asset_directories(self):
        p=self.package('CAR_A');receipt=self.install(p);installer.undo(receipt,self.root,self.mount,True)
        self.assertFalse((self.mount/'mediapc/cars/car_a').exists());self.install(p)
        self.assertEqual([name for _,name in self.cars()],['native','CAR_A'])

    def test_experimental_runtime_map_rebases_with_collision_and_undo_preserves_later_import(self):
        from experimental_steering import publish,NAME,sidecar
        import struct
        with contextlib.closing(sqlite3.connect(self.native)) as c,c:
            c.executescript('CREATE TABLE List_UpgradeSpringDamper(Id INTEGER PRIMARY KEY,Ordinal INT,Level INT,IsStock INT);INSERT INTO List_UpgradeSpringDamper VALUES(2000,11,0,1);CREATE TABLE Upgrades(id INTEGER PRIMARY KEY,TypeId INT,Level INT);INSERT INTO Upgrades VALUES(1,13,0);')
        self.native_bytes=self.native.read_bytes()
        original_seal=delta.seal
        def add_experiment(package,baseline,mount):
            own=package/'files/mediapc/cars/car_a';db=package/'files'/delta.DB
            with contextlib.closing(sqlite3.connect(db)) as c,c:
                c.execute('INSERT INTO List_UpgradeSpringDamper VALUES(1,12,0,1)')
            meta=json.loads((package/'package.json').read_text())
            report=dict(version=1,entries=[dict(carId=12,partId=1,maximumDegrees=53.0,filteredDegrees=31.0)],choices=[],runtimeVerified=False)
            meta['experimentalSteering']=report;publish(own,report);sidecar(package/'files','CAR_A',report)
            (package/'package.json').write_text(json.dumps(meta));finalize(package/'files','CAR_A','native');delta.reseal(package)
            return original_seal(package,baseline,mount)
        with patch('registration_delta.seal',side_effect=add_experiment):p=self.package('CAR_A')
        original=(p/'files/mediapc/cars/car_a'/NAME).read_bytes()
        other=self.package('CAR_B');self.install(other)
        with patch('game_runtime.require_experimental',return_value={}):receipt=self.install(p)
        self.install(self.package('CAR_C'))
        binary=(self.mount/'mediapc/cars/car_a.fpsteering').read_bytes()
        self.assertEqual(struct.unpack_from('<ii',binary,12),(13,2001))
        self.assertEqual((p/'files/mediapc/cars/car_a'/NAME).read_bytes(),original)
        installer.undo(receipt,self.root,self.mount,True)
        self.assertEqual([name for _,name in self.cars()],['native','CAR_B','CAR_C'])
        self.assertFalse((self.mount/'mediapc/cars/car_a.fpsteering').exists());self.assertFalse((self.mount/'mediapc/cars/car_a').exists())

if __name__=='__main__':unittest.main()

class HistoricalIdentityTests(unittest.TestCase):
 def test_undone_import_ids_remain_reserved_without_reading_saves(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp).resolve();p=root/'_forzaport-backups/incremental-1/receipt.json';p.parent.mkdir(parents=True)
   p.write_text(json.dumps(dict(format='incremental-car-v1',root=str(root),status='UNDONE',carId=2502,idMaps={'Data_Car':{'12':2502},'List_UpgradeRearWing':{'1':998}})))
   self.assertEqual(installer.historical_ids(root),{'Data_Car':{2502},'List_UpgradeRearWing':{998}})
