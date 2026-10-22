import unittest,tempfile,zipfile
from pathlib import Path
from thumbnail_adapter import bucket,copy_native

class ThumbnailTests(unittest.TestCase):
 def test_dlc_bucket_parsed(self):self.assertEqual(bucket('game:\\Media\\Stripped\\RC17\\Thumbnail_2297.png'),'RC17')
 def test_unknown_reference_refused(self):
  with self.assertRaises(ValueError):bucket('game:/random/image.png')
 def test_dlc_images_copied_to_own_main_bucket(self):
  with tempfile.TemporaryDirectory() as temp:
   p=Path(temp);folder=p/'mount/media/stripped';folder.mkdir(parents=True)
   with zipfile.ZipFile(folder/'RC17.zip','w') as z:
    z.writestr('Thumbnail_2297_Big.swatchbin',b'big');z.writestr('Thumbnail_2297_Small.swatchbin',b'small')
   r=copy_native(p/'mount','game:/Media/Stripped/RC17/Thumbnail_2297.png',2297,3633,p/'files')
   self.assertEqual(len(r['files']),4)
   self.assertEqual((p/'files/mediapc/stripped/RC0/Thumbnail_3633_Big.swatchbin').read_bytes(),b'big')
   self.assertEqual(r['reference'],'game:\\Media\\Stripped\\RC0\\Thumbnail_3633.png')

if __name__=='__main__':unittest.main()
