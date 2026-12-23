"""The in-page session panel: every step runs without opening a window."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import test_sessions
from glass_bridge import GlassBridge
from session_control import downloads_folder
from session_data import SessionStore


class SessionPanelTests(unittest.TestCase):
    def setUp(self):
        test_sessions.UITests.setUp(self)
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.ui.session_store = SessionStore(Path(self.folder.name) / 'sessions.sqlite3')
        self.bridge = GlassBridge.__new__(GlassBridge)
        self.bridge.app = self.ui
        window = patch('tkinter.Toplevel', side_effect=AssertionError('Unexpected window'))
        window.start()
        self.addCleanup(window.stop)

    tearDown = test_sessions.UITests.tearDown

    def ask(self, op, **data):
        self.bridge.command({'action': 'panel', 'id': 'request', 'op': op, **data})
        self.assertEqual(self.bridge.panel_result, 'request')
        return json.loads(self.bridge.panel_data['request'])

    def record(self, sequence, body):
        text = f'[12:00:0{sequence} 电脑]\n{body}'
        segment = dict(sequence=sequence, source='电脑', generation=1, body=body, text=text, ok=True)
        self.ui.live.records.append(segment)
        self.ui.remember_transcript(text, -sequence, select=False)

    def test_sessions_are_listed_restored_as_a_copy_and_deleted(self):
        store = self.ui.session_store
        store.save('old', {'title': 'Planning', 'profile': 'Saved notes'})
        with patch.object(self.ui, 'save_session'):
            [listed] = self.ask('sessions')['result']
            self.assertEqual((listed['id'], listed['title']), ('old', 'Planning'))
            self.ui.capture.active.return_value = True
            self.assertFalse(self.ask('restore_session', item='old')['ok'])
            self.ui.capture.active.return_value = False
            self.assertTrue(self.ask('restore_session', item='old')['ok'])
            self.assertEqual(self.ui.profile, 'Saved notes')
            self.assertNotEqual(self.ui.session_id, 'old')
            self.assertEqual(self.ask('delete_session', item='old')['result'], [])

    def test_any_segment_can_be_edited_and_answering_is_explicit(self):
        self.record(1, 'first')
        self.record(2, 'second')
        items = self.ask('transcript')['result']['items']
        self.assertEqual([i['id'] for i in items], ['-1', '-2'])
        with patch.object(self.ui, 'ask') as answer, patch.object(self.ui, 'save_session'):
            self.assertTrue(self.ask('save_transcript', item='-1', text='[12:00:01 电脑]\nfixed')['ok'])
            answer.assert_not_called()
            self.assertIn('fixed', self.ui.live_text)
            self.assertIn('second', self.ui.live_text)
            self.ask('save_transcript', item='-2', text='[12:00:02 电脑]\nalso', answer=True)
            answer.assert_called_once_with(reuse=True)
            self.assertEqual(self.ui.transcript_records[self.ui.selected_transcript]['id'], -2)
            self.assertFalse(self.ask('save_transcript', item='gone', text='x')['ok'])

    def test_vocabulary_is_saved(self):
        self.assertTrue(self.ask('save_terms', text='foo => bar')['ok'])
        self.assertEqual((self.ui.terms, self.ui.live.terms), ('foo => bar', 'foo => bar'))
        self.assertEqual(self.ask('terms')['result'], 'foo => bar')

    def test_exports_never_replace_a_file(self):
        self.ui.live_text = 'Spoken words'
        with patch('session_control.downloads_folder', return_value=Path(self.folder.name)):
            with patch('session_control.time.strftime', return_value='stamp'):
                paths = [self.ask('export', format='md')['result'] for _ in range(2)]
            self.assertTrue(
                json.loads(Path(self.ask('export', format='json')['result']).read_text('utf-8')) is not None
            )
        self.assertEqual(len(set(paths)), 2)
        self.assertIn('Spoken words', Path(paths[1]).read_text('utf-8'))
        self.assertFalse(self.ask('export', format='exe')['ok'])
        self.assertFalse(self.ask('format_disk')['ok'])

    def test_downloads_folder_exists(self):
        self.assertTrue(downloads_folder().is_absolute())


if __name__ == '__main__':
    unittest.main()
