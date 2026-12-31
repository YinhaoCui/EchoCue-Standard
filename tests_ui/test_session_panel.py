"""Browser tests for the in-page session panel."""

import unittest

import test_listen_page as listen


@unittest.skipIf(listen.sync_playwright is None, 'playwright is not installed (pip install -r requirements-dev.txt)')
class SessionPanelPageTests(unittest.TestCase):
    setUpClass = classmethod(listen.ListenPageTests.setUpClass.__func__)
    tearDownClass = classmethod(listen.ListenPageTests.tearDownClass.__func__)
    setUp = listen.ListenPageTests.setUp
    tearDown = listen.ListenPageTests.tearDown

    def open(self, action):
        self.page.click('#more')
        self.page.click(f'#more-menu [data-action="{action}"]')
        self.page.wait_for_selector('#session-panel[open]')

    def sent(self, op):
        for _ in range(50):
            found = [c for c in self.bridge.commands if c.get('op') == op]
            if found:
                return found
            self.page.wait_for_timeout(50)
        self.fail('not sent: ' + op)

    def test_screenshot_button_offers_every_window_and_screen(self):
        self.bridge.panel_answers['capture_targets'] = dict(
            ok=True,
            result=dict(
                windows=[dict(id=11, title='Notes'), dict(id=22, title='<b>Slides</b>')],
                screens=[dict(id=0, width=1920, height=1080), dict(id=1, width=2560, height=1440)],
            ),
        )
        self.page.evaluate("view('listen')")
        button, menu = self.page.locator('.listen-toolbar [data-action="capture"]'), self.page.locator('#capture-menu')

        def sent():
            with self.bridge.lock:
                return [(c['kind'], c['target']) for c in self.bridge.commands if c.get('action') == 'capture']

        for label, expected in (('<b>Slides</b>', ('window', 22)), ('Screen 2', ('screen', 1))):
            button.click()
            menu.wait_for(state='visible')
            self.assertEqual(menu.locator('button').count(), 4)
            menu.locator('button', has_text=label).click()
            menu.wait_for(state='hidden')
            self.page.wait_for_timeout(200)
            self.assertEqual(sent()[-1], expected)
        button.click()
        menu.wait_for(state='visible')
        self.page.keyboard.press('Escape')
        self.assertTrue(menu.is_hidden())
        self.assertEqual(len(sent()), 2)
        button.click()  # the window in use is preselected
        menu.wait_for(state='visible')
        self.page.keyboard.press('Enter')
        menu.wait_for(state='hidden')
        self.page.wait_for_timeout(200)
        self.assertEqual(sent()[2:], [('window', 11)])

    def test_sessions_restore_and_confirm_delete(self):
        saved = [dict(id='a', time='12-22 10:00', title='Planning <b>x</b>')]
        self.bridge.panel_answers['sessions'] = dict(ok=True, result=saved)
        self.bridge.panel_answers['delete_session'] = dict(ok=True, result=[])
        self.open('sessions')
        self.page.wait_for_selector('.session-list li')
        self.assertIn('Planning <b>x</b>', self.page.text_content('.session-list li'))
        remove = self.page.locator('.session-list button.quiet')
        remove.click()
        self.assertEqual(remove.text_content(), 'Click again to delete')
        self.assertFalse([c for c in self.bridge.commands if c.get('op') == 'delete_session'])
        remove.click()
        self.assertEqual(self.sent('delete_session')[0]['item'], 'a')
        self.page.wait_for_function("!document.querySelector('.session-list')")
        self.assertEqual(len(self.page.context.pages), 1)

    def test_transcript_edits_survive_switching_and_need_confirming_to_drop(self):
        items = [dict(id='-1', label='1. 10:00', text='one'), dict(id='-2', label='2. 10:01', text='two')]
        self.bridge.panel_answers['transcript'] = dict(ok=True, result=dict(selected=1, items=items))
        self.open('edit_transcript')
        area = self.page.locator('#session-panel textarea')
        self.assertEqual(area.input_value(), 'two')
        area.fill('two fixed')
        self.page.select_option('#transcript-segment', '0')
        self.assertEqual(area.input_value(), 'one')
        area.fill('one fixed')
        self.page.click('#session-panel-close')
        self.assertTrue(self.page.is_visible('#session-panel'))
        self.page.click('#session-panel button.primary')
        self.page.wait_for_function("!document.querySelector('#session-panel').open")
        self.assertEqual(
            [(c['item'], c['text'], c.get('answer')) for c in self.sent('save_transcript')],
            [('-2', 'two fixed', None), ('-1', 'one fixed', False)],
        )

    def test_vocabulary_export_and_errors_stay_in_the_panel(self):
        self.bridge.panel_answers['terms'] = dict(ok=True, result='foo => bar')
        self.open('edit_terms')
        self.assertEqual(self.page.input_value('#session-panel textarea'), 'foo => bar')
        self.page.fill('#session-panel textarea', 'new term')
        self.page.click('#session-panel button.primary')
        self.assertEqual(self.sent('save_terms')[0]['text'], 'new term')
        self.page.wait_for_function("!document.querySelector('#session-panel').open")
        self.bridge.panel_answers['export'] = dict(ok=False, error='Disk full')
        self.open('export_session')
        self.page.click('#session-panel button.primary')
        self.page.wait_for_function("document.querySelector('.session-panel-notice').textContent === 'Disk full'")
        self.page.keyboard.press('Escape')
        self.page.wait_for_function("!document.querySelector('#session-panel').open")


if __name__ == '__main__':
    unittest.main()
