from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch
from gui import App
import game_runtime


class GuiFlowTests(unittest.TestCase):
    def setUp(self):
        routes=patch('zip_manifest.check_shared_routes');routes.start();self.addCleanup(routes.stop)
    def app(self):
        return SimpleNamespace(values={'game':SimpleNamespace(get=lambda:'fixture')},prepare_runtime=Mock(return_value={'changed':True}))

    def test_supported_official_runtime_does_not_prompt_again(self):
        app=self.app()
        with patch('game_runtime.supported',return_value=Path('fixture')),patch('game_runtime.check',return_value={'proxySHA256':game_runtime.PROXY_SHA256}):
            App.ensure_runtime(app)
        app.prepare_runtime.assert_not_called()

    def test_inconsistent_shared_archives_stop_before_any_runtime_changes(self):
        app=self.app()
        with patch('game_runtime.supported',return_value=Path('fixture')),patch('zip_manifest.check_shared_routes',side_effect=ValueError('stale shadow')):
            with self.assertRaisesRegex(ValueError,'stale shadow'):App.ensure_runtime(app)
        app.prepare_runtime.assert_not_called()

    def test_missing_or_legacy_runtime_offers_transactional_preparation(self):
        app=self.app()
        with patch('game_runtime.supported',return_value=Path('fixture')),patch('game_runtime.check',side_effect=ValueError('missing')):
            App.ensure_runtime(app)
        app.prepare_runtime.assert_called_once()

    def test_cancelled_runtime_setup_refuses_to_continue(self):
        app=self.app();app.prepare_runtime.return_value=None
        with patch('game_runtime.supported',return_value=Path('fixture')),patch('game_runtime.check',side_effect=ValueError('missing')):
            with self.assertRaisesRegex(ValueError,'cancelled'):App.ensure_runtime(app)

    def test_unknown_host_does_not_offer_blind_runtime_patching(self):
        app=self.app()
        with patch('game_runtime.supported',side_effect=ValueError('unsupported host')):
            with self.assertRaisesRegex(ValueError,'unsupported'):App.ensure_runtime(app)
        app.prepare_runtime.assert_not_called()
