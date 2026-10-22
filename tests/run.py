"""Run named synthetic tests: python tests/run.py test_zip_manifest test_locale_layout."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
if __name__=='__main__':unittest.main(module=None)
