"""Standard edition shortcut, desktop menu and installed data boundaries."""

import ast
from pathlib import Path
import unittest
from hotkey_settings import DEFAULTS, validate
from tray_menu import menu_entries

APP = Path(__file__).resolve().parents[1] / 'app'


class StandardEditionTests(unittest.TestCase):
    def test_shortcuts_cover_standard_actions_and_monitor_capture(self):
        self.assertEqual(set(DEFAULTS), {'hotkey', 'topmost', 'transcription', 'capture_screen'})
        self.assertEqual(validate(DEFAULTS), DEFAULTS)

    def test_tray_actions_and_pin_state(self):
        entries = [entry for entry in menu_entries({'native': {'topmost': True}}) if entry]
        self.assertEqual([entry[0] for entry in entries], ['show', 'listen', 'settings', 'start', 'topmost', 'quit'])
        self.assertTrue(next(entry for entry in entries if entry[0] == 'topmost')[3])

    def test_window_modules_of_the_full_edition_are_never_imported(self):
        for path in APP.glob('*.py'):
            for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
                names = [item.name for item in node.names] if isinstance(node, ast.Import) else []
                if isinstance(node, ast.ImportFrom):
                    names = [node.module or '']
                self.assertFalse({'window_privacy', 'native_overlay'} & set(names), path.name)
