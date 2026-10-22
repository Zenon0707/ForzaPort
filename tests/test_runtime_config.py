import unittest
from runtime_config import enable_overrides


class ConfigTests(unittest.TestCase):
    def test_only_required_values_change_and_comments_and_line_endings_survive(self):
        original=b'; Header\r\n[Global]\r\nEnabled = 0 ; keep\r\n[Files]\r\nEnableMediaOverrides=0\r\n[Other]\r\nEnabled=0\r\n'
        result=enable_overrides(original)
        self.assertEqual(result,b'; Header\r\n[Global]\r\nEnabled = 1 ; keep\r\n[Files]\r\nEnableMediaOverrides=1\r\n[Other]\r\nEnabled=0\r\n')
        self.assertEqual(enable_overrides(result),result)

    def test_missing_sections_and_bom_are_supported(self):
        result=enable_overrides(b'\xef\xbb\xbf[Other]\nValue=2')
        self.assertTrue(result.startswith(b'\xef\xbb\xbf'))
        self.assertIn(b'Value=2\n',result)
        self.assertIn(b'EnableMediaOverrides=1',result)
