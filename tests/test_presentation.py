"""Styles remain non-secret preferences; built-in prompts use the real request path."""

import unittest
import audio_answer as a
import test_sessions
from glass_bridge import GlassBridge, listen_layout
from prompt_templates import builtin_prompts, templates_with_writing_rules
from settings_state import presentation_value


class PresentationValidationTests(unittest.TestCase):
    def test_blur_limits(self):
        self.assertEqual(presentation_value('listen_frost', '0'), '0')
        self.assertEqual(presentation_value('lock_size', '1'), '1')
        self.assertEqual(presentation_value('listen_frost', 100), '100')
        for key, value in [
            ('listen_frost', -1),
            ('listen_frost', 101),
            ('listen_frost', 'x'),
            ('lock_size', 'yes'),
            ('context_transparency', 100),
            ('ui_theme', 'dark'),
        ]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                presentation_value(key, value)

    def test_builtin_catalog_is_complete_and_returns_independent_entries(self):
        prompts = builtin_prompts()
        self.assertEqual(
            {p['id'] for p in prompts},
            {'general', 'coding', 'interview', 'translate', 'meeting', 'learning', 'writing'},
        )
        self.assertEqual(len(prompts), 7)
        for entry in prompts:
            self.assertTrue(entry['name'] and entry['name_zh'] and entry['text'])
            self.assertIn('selected answer language', entry['text'])
            self.assertIn('Start with the answer; skip staged introductions.', entry['text'])
            self.assertIn('Preserve supported facts and uncertainty; add no new facts.', entry['text'])
            self.assertEqual(entry['text'].count('Writing rules:'), 1)
        prompts[0]['text'] = 'changed'
        self.assertNotEqual(builtin_prompts()[0]['text'], 'changed')

    def test_saved_templates_receive_rules_once_without_changing_source(self):
        stored = {'Tutor': 'Be a concise tutor'}
        first = templates_with_writing_rules(stored)
        self.assertEqual(stored['Tutor'], 'Be a concise tutor')
        self.assertEqual(first['Tutor'].count('Writing rules:'), 1)
        self.assertEqual(templates_with_writing_rules(first), first)


class PresentationSavingTests(unittest.TestCase):
    setUp = test_sessions.UITests.setUp
    tearDown = test_sessions.UITests.tearDown

    def test_blur_and_background_saved_without_credentials(self):
        bridge = GlassBridge.__new__(GlassBridge)
        bridge.app = self.ui
        bridge.window_state = {}
        self.ui.remember_keys.set(False)
        bridge.settings({'listen_frost': '80', 'background_mode': 'opaque'})
        payload = a.save_settings.call_args.args[1]
        self.assertNotIn('apis', payload)
        self.assertEqual((payload['layout']['listen_frost'], payload['layout']['background_mode']), ('80', 'opaque'))
        with self.assertRaises(ValueError):
            bridge.settings({'listen_frost': '101', 'listen_transparency': '50'})
        self.assertEqual(self.ui.advanced['listen_transparency'].get(), '12')

    def test_every_builtin_prompt_reaches_both_prompt_builders(self):
        from answer_jobs import build_prompt
        from generation_context import ContextPrompt

        bridge = GlassBridge(self.ui)
        try:
            self.ui.provider.set('Codex')
            self.assertEqual(len(bridge.snapshot()['prompt_presets']), 7)
            for preset in builtin_prompts():
                with self.subTest(preset=preset['id']):
                    bridge.command(
                        dict(
                            action='apply_context',
                            id=preset['id'],
                            version=self.ui.context_version,
                            values=dict(instructions=preset['text']),
                        )
                    )
                    inputs, error = self.ui.request_inputs()
                    self.assertIsNone(error)
                    self.assertIn(preset['text'], build_prompt(inputs, 'question'))
                    self.assertIn(preset['text'], ContextPrompt(inputs, 'question', 'SYSTEM').state['instructions'])
        finally:
            bridge.close()
