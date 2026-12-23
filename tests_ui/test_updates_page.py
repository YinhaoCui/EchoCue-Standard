"""Browser tests for the Updates group in Settings."""

import os
import unittest

from test_listen_page import FakeBridge, sync_playwright


@unittest.skipIf(sync_playwright is None, 'playwright is not installed (pip install -r requirements-dev.txt)')
class UpdatesPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        channel = os.environ.get('ECHOCUE_UI_BROWSER', 'msedge')
        cls.browser = cls.playwright.chromium.launch(channel=channel or None, headless=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def setUp(self):
        self.bridge = FakeBridge()
        self.page = self.browser.new_page(viewport={'width': 1180, 'height': 760})
        self.errors = []
        self.page.on('pageerror', lambda error: self.errors.append(str(error)))
        self.page.goto(self.bridge.url)
        self.page.wait_for_function("document.querySelector('#update-status').textContent.includes('1.0.0')")
        self.page.click('[data-section="preferences"]')

    def tearDown(self):
        self.page.close()
        self.bridge.close()
        self.assertEqual(self.errors, [])

    def show(self, **values):
        with self.bridge.lock:
            language = values.pop('language', None)
            if language:
                self.bridge.state['language'] = language
            self.bridge.state['update'].update(values)
            self.bridge.publish()

    def sent(self, action):
        for _ in range(50):
            with self.bridge.lock:
                if any(command['action'] == action for command in self.bridge.commands):
                    return
            self.page.wait_for_timeout(50)
        self.fail(action + ' was never sent')

    def expect(self, selector, text):
        self.page.wait_for_function(
            '([s, x]) => document.querySelector(s).textContent === x', arg=[selector, text], timeout=5000
        )

    def test_one_button_walks_through_check_download_and_restart(self):
        self.page.click('#update-next')
        self.sent('update_check')
        self.show(state='checking')
        self.expect('#update-status', 'Checking for updates…')
        self.assertTrue(self.page.is_disabled('#update-next'))
        self.show(state='available', latest='1.0.1')
        self.expect('#update-next', 'Download update')
        self.page.click('#update-next')
        self.sent('update_download')
        self.show(state='downloading', progress=42)
        self.expect('#update-status', 'Downloading version 1.0.1… 42%')
        self.show(state='ready')
        self.expect('#update-next', 'Restart and install')
        self.page.click('#update-next')
        self.sent('update_install')

    def test_reasons_and_buttons_are_shown_in_chinese(self):
        from updates import NOT_MAIN

        self.show(language='zh', state='blocked', latest='1.0.1', message=NOT_MAIN)
        self.expect('#update-status', '发现新版本 1.0.1，当前版本 1.0.0。')
        self.expect('#update-detail', '当前源码目录不在 main 分支，请用 git 手动更新。')
        self.expect('#update-next', '检查更新')

    def test_every_message_has_chinese_text(self):
        import updates

        messages = [v for k, v in vars(updates).items() if k.isupper() and isinstance(v, str) and v.endswith('.')]
        self.assertGreater(len(messages), 8)
        missing = self.page.evaluate('list => list.filter(text => !translations[text])', messages)
        self.assertEqual(missing, [])

    def test_buttons_do_not_touch_the_line_below(self):
        gap = self.page.evaluate(
            """() => {
              const row = document.querySelector('#check_updates').closest('label').getBoundingClientRect();
              return row.top - document.querySelector('#update-next').getBoundingClientRect().bottom;
            }"""
        )
        self.assertGreaterEqual(gap, 8)

    def test_start_up_check_is_off_until_chosen(self):
        self.assertEqual(self.page.input_value('#check_updates'), '0')
        self.page.select_option('#check_updates', '1')
        for _ in range(50):
            if any(values.get('check_updates') == '1' for values in self.bridge.settings_sent()):
                return
            self.page.wait_for_timeout(50)
        self.fail('check_updates was never saved')


if __name__ == '__main__':
    unittest.main()
