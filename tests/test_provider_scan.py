import json
import unittest
from unittest.mock import patch

import provider_scan as scan
import providers
import test_product
from settings_state import presentation_value
from usage_ui import usage_lines


class VisibilityTests(unittest.TestCase):
    def test_saved_choices_are_validated(self):
        saved = json.dumps({providers.KIMI: '1', providers.CODEX: '0'})
        self.assertEqual(json.loads(presentation_value('provider_visibility', saved)), json.loads(saved))
        self.assertEqual(presentation_value('provider_visibility', ''), '')
        self.assertEqual(presentation_value('provider_visibility', '{}'), '')
        for bad in ('[]', '{"Unknown":"1"}', '{"Kimi":true}', 'x'):
            with self.assertRaises(ValueError):
                presentation_value('provider_visibility', bad)

    def test_a_missing_tool_is_not_an_error(self):
        with patch('kiro_support.find_kiro', side_effect=RuntimeError('install it')):
            self.assertFalse(scan.scan_tools()[providers.KIRO])

    def test_only_used_providers_have_usage(self):
        self.assertEqual(usage_lines([], 's'), '')
        rows = [{'request': 's:1', 'provider': providers.CODEX, 'usage': {'input': 1, 'output': 1, 'total': 2}}]
        text = usage_lines(rows, 's')
        self.assertIn(providers.CODEX, text)
        self.assertEqual(len(text.splitlines()), 1)


class ProviderListTests(unittest.TestCase):
    setUp = test_product.ProductUITests.setUp
    tearDown = test_product.ProductUITests.tearDown

    def test_pickers_follow_the_scan_until_a_choice_is_made(self):
        ui = self.ui
        ui.provider_tools = {name: name == providers.CLAUDE for name in ui.provider_tools}
        for settings in ui.api_settings.values():
            settings['key'] = ''
        ui.key.set('')
        ui.provider.set(providers.CLAUDE)
        self.assertEqual(ui.shown_providers(), [providers.CLAUDE])
        ui.api_settings[providers.DEEPSEEK]['key'] = 'saved'
        self.assertEqual(ui.shown_providers(), [providers.CLAUDE, providers.DEEPSEEK])
        choices = {providers.KIMI: '1', providers.DEEPSEEK: '0', providers.CLAUDE: '0'}
        ui.advanced['provider_visibility'].set(json.dumps(choices))
        # The provider in use always stays in its picker.
        self.assertEqual(ui.shown_providers(), [providers.CLAUDE, providers.KIMI])
        from caption_models import WEB_TRANSLATORS

        offered = ui.caption_models.choices(providers.GEMINI)
        self.assertEqual(offered, [providers.CLAUDE, providers.GEMINI, providers.KIMI, *WEB_TRANSLATORS])

    def test_hidden_models_leave_pickers_but_not_the_one_in_use(self):
        ui = self.ui
        ui.cli_catalogs[providers.CLAUDE] = ['a', 'b', 'c']
        ui.advanced['hidden_models'].set(json.dumps({providers.CLAUDE: ['a', 'b']}))
        self.assertEqual(ui.visible_models(providers.CLAUDE, ['a', 'b', 'c'], 'b'), ['b', 'c'])
        self.assertEqual(ui.visible_models(providers.CODEX, ['a']), ['a'])
        ui.advanced['caption_model'].set('')
        self.assertEqual(ui.caption_models.catalog(providers.CLAUDE), ['c'])
        listed = ui.managed_models(providers.CLAUDE)['models']
        self.assertEqual([(m['id'], m['shown']) for m in listed], [('a', False), ('b', False), ('c', True)])
        for bad in ('{"Unknown":["a"]}', '{"Kimi":"a"}', '{"Kimi":[1]}'):
            with self.assertRaises(ValueError):
                presentation_value('hidden_models', bad)

    def test_model_status_says_what_to_do_next(self):
        ui = self.ui
        ui.locale.language = 'en'
        ui.provider_tools[providers.KIRO] = False
        ui.provider.set(providers.KIRO)
        self.assertEqual(('not installed' in ui.answer_model_status()[0], ui.answer_model_status()[1]), (True, False))
        ui.provider.set(providers.DEEPSEEK)
        ui.update_provider()
        ui.key.set('')
        self.assertEqual(ui.answer_model_status(), ('Enter an API key to use this provider.', False))
        ui.key.set('k')
        self.assertIn('built-in list', ui.answer_model_status()[0])
        ui.discovered_models[ui.model_catalog_key(providers.DEEPSEEK)] = ['deepseek-chat']
        self.assertEqual(ui.answer_model_status(), ('1 models read from the provider.', True))

    def test_opening_a_provider_reads_its_whole_list(self):
        import time

        ui = self.ui
        ui.provider_tools[providers.CODEX] = ui.provider_tools[providers.CLAUDE] = True
        ui.provider.set(providers.CLAUDE)
        ui.cli_catalogs.pop(providers.CODEX, None)

        def settle():
            deadline = time.monotonic() + 3
            while ui.catalog_busy(providers.CODEX) and time.monotonic() < deadline:
                ui.poll()
                time.sleep(0.01)

        row = lambda: next(r for r in ui.provider_list() if r['name'] == providers.CODEX)
        with patch('providers.read_cli_models', side_effect=RuntimeError('offline')) as read:
            ui.managed_models(providers.CODEX)
            self.assertTrue(row()['note'])
            settle()
            self.assertTrue(row()['failed'])
            ui.managed_models(providers.CODEX)  # a failure is not retried by itself
            self.assertEqual(read.call_count, 1)
        with patch('providers.read_cli_models', return_value=(['m1', 'm2', 'm3'], [])):
            ui.managed_models(providers.CODEX, retry=True)
            settle()
        self.assertEqual([m['id'] for m in ui.managed_models(providers.CODEX)['models']], ['m1', 'm2', 'm3'])
        self.assertEqual((row()['models'], row()['note'], row()['failed']), (3, '', False))
        self.assertEqual(ui.provider.get(), providers.CLAUDE)

    def test_saved_antigravity_levels_move_to_their_family(self):
        import antigravity_support as agy

        self.addCleanup(agy.set_model_catalog, agy._model_catalog)
        ui, name = self.ui, providers.ANTIGRAVITY
        ui.advanced['antigravity_model'].set('neon-high')
        ui.reasoning_settings[name + '|neon-high'] = 'medium'
        ui.advanced['hidden_models'].set(json.dumps({name: ['carbon-low', 'carbon-high', 'neon-low', 'other']}))
        models = agy.set_model_catalog(['neon-low', 'neon-high', 'carbon-low', 'carbon-high', 'other'])
        ui.receive_cli_models((name, models, '', ''))
        self.assertEqual(ui.advanced['antigravity_model'].get(), 'neon')
        self.assertEqual(ui.reasoning_settings[name + '|neon'], 'medium')
        self.assertEqual(ui.hidden_models(name), {'other', 'carbon'})

    def test_lists_from_last_time_show_at_once_and_are_checked_once(self):
        from catalog_cache import CatalogCache

        ui, name = self.ui, providers.CLAUDE
        path = self.folder / 'model_catalogs.json'
        from account_support import atomic_write

        writing = patch('catalog_cache.atomic_write', atomic_write)
        writing.start()
        self.addCleanup(writing.stop)
        ui.provider_tools[name] = True
        ui.api_settings[providers.DEEPSEEK]['key'] = 'secret-key'
        ui.catalog_cache = CatalogCache(path)
        ui.keep_catalog(name, ['a', 'b'])
        ui.keep_catalog(ui.model_catalog_key(providers.DEEPSEEK), ['deepseek-chat'])
        self.assertNotIn('secret-key', path.read_text(encoding='utf-8'))
        # The next start.
        ui.cli_catalogs, ui.discovered_models, ui.catalogs_requested = {}, {}, set()
        with patch('audio_answer.SETTINGS_FILE', self.folder / 'settings.dpapi'):
            ui.restore_catalogs()
        ui.provider.set(name)
        self.assertEqual(ui.cli_models(), ['a', 'b'])
        self.assertEqual(ui.catalog_size(providers.DEEPSEEK), 1)
        self.assertTrue(ui.first_catalog_load(name))
        self.assertFalse(ui.first_catalog_load(name))
        ui.receive_cli_models((name, ['a', 'b'], '', ''))
        self.assertEqual(ui.catalog_revision.get(name, 0), 0)  # unchanged: nothing moves on screen
        ui.receive_cli_models((name, ['a', 'c'], '', ''))
        self.assertEqual((ui.cli_models(), ui.catalog_revision[name]), (['a', 'c'], 1))
        ui.receive_cli_models((name, [], '', 'offline'))
        self.assertEqual(ui.cli_models(), ['a', 'c'])  # a failed check keeps the list
        self.assertEqual(CatalogCache(path).get(name)['models'], ['a', 'c'])
        path.write_text('broken', encoding='utf-8')
        self.assertEqual(CatalogCache(path).get(name), {})

    def test_first_run_starts_on_a_provider_that_exists(self):
        ui = self.ui
        found = {name: name == providers.KIRO for name in ui.provider_tools}
        with patch.object(scan, 'scan_tools', return_value=found), patch.object(scan, 'server_running') as probe:
            probe.return_value = False
            ui.saved = {}
            ui.provider.set(providers.CODEX)
            ui.init_provider_scan()
            self.assertEqual(ui.provider.get(), providers.KIRO)
            ui.saved = {'provider': providers.CODEX}  # a saved choice is never replaced
            ui.provider.set(providers.CODEX)
            ui.init_provider_scan()
            self.assertEqual(ui.provider.get(), providers.CODEX)


if __name__ == '__main__':
    unittest.main()
