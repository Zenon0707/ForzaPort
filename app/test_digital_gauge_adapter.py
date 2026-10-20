import unittest,xml.etree.ElementTree as ET
from digital_gauge_adapter import adapt_xml,P,X
class GaugeTests(unittest.TestCase):
 def fixture(self):
  raw="""<Page xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml" xmlns:local="clr-namespace:ForzaUI"><local:FastTextBlock x:Name="Speed" Text="{Binding Speed}"/><Image Source="game:/media/cars/SOURCE/UI/Textures/speed.png"/></Page>"""
  contract=dict(tags=['Page','TextBlock','Image'],bindings=['{Binding Speed}'],configAttributes=[])
  return raw,contract
 def test_text_binding_and_texture_identity(self):
  raw,c=self.fixture();out,report=adapt_xml(raw,'SOURCE','OWN',c);root=ET.fromstring(out)
  self.assertEqual(root.get('{'+X+'}Class'),'ForzaUI.OWN');self.assertEqual(root[0].tag,'{'+P+'}TextBlock');self.assertEqual(root[0].get('Text'),'{Binding Speed}');self.assertEqual(root[1].get('Source'),'game:/media/cars/OWN/UI/Textures/speed.png');self.assertEqual(report['imageDependencies'],['UI/Textures/speed.swatchbin'])
 def test_unknown_binding_rejected(self):
  raw,c=self.fixture()
  with self.assertRaisesRegex(ValueError,'binding'):adapt_xml(raw.replace('Binding Speed','Binding Unsupported'),'SOURCE','OWN',c)
 def test_remote_or_traversing_image_rejected(self):
  raw,c=self.fixture()
  for bad in ['https://example.invalid/a.png','game:/media/cars/SOURCE/../secret.png']:
   with self.assertRaises(ValueError):adapt_xml(raw.replace('game:/media/cars/SOURCE/UI/Textures/speed.png',bad),'SOURCE','OWN',c)
 def test_unsupported_control_rejected(self):
  raw,c=self.fixture();c['tags'].remove('Image')
  with self.assertRaisesRegex(ValueError,'element'):adapt_xml(raw,'SOURCE','OWN',c)
 def test_design_namespaces_do_not_leave_unbound_ignorable_prefix(self):
  raw,c=self.fixture();raw=raw.replace('<Page ', '<Page xmlns:d="http://schemas.microsoft.com/expression/blend/2008" xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" mc:Ignorable="d" d:DesignWidth="1280" ')
  out,_=adapt_xml(raw,'SOURCE','OWN',c)
  root=ET.fromstring(out)
  self.assertFalse(any('Ignorable' in key or 'DesignWidth' in key for key in root.attrib))
