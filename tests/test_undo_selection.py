import unittest
from install_package import validate_undo_selection

class UndoSelectionTests(unittest.TestCase):
 def test_completed_undo_is_not_sent_to_legacy_rollback(self):
  with self.assertRaisesRegex(ValueError,'records an undo'):
   validate_undo_selection(dict(format='incremental-undo-v1',status='UNDO_COMPLETE'))
 def test_original_install_receipt_is_accepted(self):
  validate_undo_selection(dict(format='incremental-car-v1',status='INSTALLED_RUNTIME_UNPROVEN'))
