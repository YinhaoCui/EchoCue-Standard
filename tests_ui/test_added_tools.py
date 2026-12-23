"""Browser tests for shortcuts, answer tabs, diagnostics, screenshots, blur and window edges."""

import time
import unittest

import test_listen_page as listen


@unittest.skipIf(listen.sync_playwright is None, 'playwright is not installed (pip install -r requirements-dev.txt)')
class AddedToolsTests(unittest.TestCase):
    setUpClass = classmethod(listen.ListenPageTests.setUpClass.__func__)
    tearDownClass = classmethod(listen.ListenPageTests.tearDownClass.__func__)
    setUp = listen.ListenPageTests.setUp
    tearDown = listen.ListenPageTests.tearDown
    wait_option = listen.ListenPageTests.wait_option
    drag = listen.ListenPageTests.drag

    def settings(self, section):
        self.page.evaluate("view('settings')")
        self.page.evaluate('name => showSection(name)', section)

    def test_shortcut_fields_record_the_keys_that_are_pressed(self):
        self.settings('shortcuts')
        field = self.page.locator('#hotkey-hotkey')
        field.press('Control+Shift+K')
        self.assertEqual(field.input_value(), 'Ctrl+Shift+K')
        field.press('F9')
        self.assertEqual(field.input_value(), 'F9')
        field.press('Backspace')
        self.assertEqual(field.input_value(), '')
        self.assertEqual(
            self.page.locator('#shortcuts .hotkey-group').evaluate_all('els => els.map(el => el.dataset.i)'),
            ['During a meeting', 'Window'],
        )
        field.press('F9')
        self.page.click('#hotkeys-save')
        self.page.wait_for_function("current.hotkeys.hotkey === 'F9'")

    def test_shortcut_conflicts_are_reported_while_binding(self):
        self.settings('shortcuts')
        field = self.page.locator('#hotkey-hotkey')
        note = self.page.locator('#hotkey-note-hotkey')
        field.focus()
        self.assertEqual(note.text_content(), '')
        # The same shortcut as another action: both fields say so at once.
        field.press('Control+Alt+T')
        self.assertEqual(note.text_content(), 'Same as Always on top. Choose another.')
        self.assertEqual(self.page.text_content('#hotkey-note-topmost'), 'Same as Create an answer. Choose another.')
        self.assertEqual(field.get_attribute('aria-invalid'), 'true')
        # A shortcut another program holds.
        field.press('Control+Alt+F12')
        self.page.wait_for_function(
            "document.querySelector('#hotkey-note-hotkey').textContent.startsWith('Already used by another program')"
        )
        self.assertEqual(self.page.text_content('#hotkey-note-topmost'), '')
        field.press('Control+Shift+K')
        self.page.wait_for_function("document.querySelector('#hotkey-note-hotkey').textContent === ''")
        self.assertEqual(field.get_attribute('aria-invalid'), 'false')
        self.page.locator('#hotkey-topmost').focus()
        self.page.locator('#hotkey-hotkey').focus()
        self.page.locator('#hotkey-topmost').focus()

        def recording():
            with self.bridge.lock:
                return [c['value'] for c in self.bridge.commands if c.get('action') == 'hotkey_recording']

        # Commands are sent one at a time, so they arrive in the order the focus moved.
        expected = [True, False, True, False, True, False, True]
        deadline = time.monotonic() + 10
        while len(recording()) < len(expected) and time.monotonic() < deadline:
            self.page.wait_for_timeout(50)
        self.assertEqual(recording(), expected)
        # A saved shortcut that could not be registered is marked on its own field.
        self.page.click('#hotkeys-save')
        self.page.wait_for_function("current.hotkeys.hotkey === 'Ctrl+Shift+K'")
        with self.bridge.lock:
            self.bridge.state['hotkey_failed'] = ['hotkey']
            self.bridge.publish()
        self.page.wait_for_function(
            "document.querySelector('#hotkey-note-hotkey').textContent.startsWith('Already used by another program')"
        )

    def test_answer_tabs_do_not_lose_output_or_change_running_tasks(self):
        with self.bridge.lock:
            self.bridge.state.update(
                output='First answer.\nSecond answer.',
                jobs=[
                    dict(id=1, done=True, completed=True, span=[0, 13], model='old-model', state='Done'),
                    dict(id=2, done=False, span=[14, 28], model='other-model', state='Running'),
                ],
            )
            self.bridge.publish()
        self.page.click('#answer-tab-1')
        self.assertEqual(self.page.locator('#output').text_content(), 'First answer.')
        self.assertIn('old-model', self.page.locator('.answer-task').text_content())
        with self.bridge.lock:
            self.bridge.state['output'] += ' More.'
            self.bridge.state['jobs'][1]['span'][1] += 6
            self.bridge.publish()
        self.page.wait_for_function("current.output.endsWith(' More.')")
        self.assertEqual(self.page.locator('#output').text_content(), 'First answer.')
        self.page.click('#answer-tab-2')
        self.assertIn('Second answer. More.', self.page.locator('#output').text_content())
        self.page.click('.answer-task button')
        for _ in range(50):
            if {'action': 'cancel_job', 'id': 2} in self.bridge.commands:
                break
            self.page.wait_for_timeout(50)
        self.assertIn({'action': 'cancel_job', 'id': 2}, self.bridge.commands)
        self.page.click('#answer-tab-all')
        self.assertIn('First answer.', self.page.locator('#output').text_content())
        self.assertIn('Second answer.', self.page.locator('#output').text_content())

    def test_diagnostics_share_usage_tab_and_render_results_without_windows(self):
        result = dict(
            time='12:00:00',
            provider='DeepSeek',
            model='test-model',
            effort='auto',
            first=0.2,
            elapsed=1.1,
            chars_per_second=30,
            output_tokens=12,
            status='完成',
            error='',
            text='def example(): pass',
        )
        with self.bridge.lock:
            self.bridge.state['diagnostics'] = dict(
                speed=dict(
                    provider='DeepSeek',
                    model='test-model',
                    models=['test-model'],
                    efforts=['auto'],
                    effort='auto',
                    mode='Coding',
                    fast=False,
                    busy=False,
                    status='完成',
                    results=[result],
                ),
                api=dict(busy=False, report='DeepSeek: available'),
                quota=dict(codex='Quota fixture', deepseek='', kimi='', legacy='Legacy fixture'),
            )
            self.bridge.publish()
        self.settings('usage-settings')
        for selector in ['#speed-start', '#api-start', '#quota-refresh']:
            self.assertTrue(self.page.is_visible(selector))
        self.page.click('#speed-start')
        for _ in range(50):
            if any(c.get('action') == 'speed_start' for c in self.bridge.commands):
                break
            self.page.wait_for_timeout(50)
        sent = next(c for c in self.bridge.commands if c.get('action') == 'speed_start')
        self.assertEqual(sent['model'], 'test-model')
        self.page.click('#api-start')
        for _ in range(50):
            if any(c.get('action') == 'check_apis' for c in self.bridge.commands):
                break
            self.page.wait_for_timeout(50)
        self.assertTrue(any(c.get('action') == 'check_apis' for c in self.bridge.commands))
        self.assertIn('test-model', self.page.locator('#speed-results').inner_text())
        self.assertEqual(self.page.locator('#speed-detail').inner_text(), 'def example(): pass')
        self.assertEqual(self.page.locator('#api-report').inner_text(), 'DeepSeek: available')
        self.assertEqual(len(self.page.context.pages), 1)

    def test_double_click_opens_full_image_with_zoom_and_escape(self):
        self.page.route(
            '**/image/*',
            lambda route: route.fulfill(
                content_type='image/svg+xml',
                body='<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="1200"><rect width="1800" height="1200" fill="lightblue"/></svg>',
            ),
        )
        with self.bridge.lock:
            self.bridge.state['images'] = [dict(id='full-size', title='Large screenshot')]
            self.bridge.publish()
        self.page.click('#context-toggle')
        self.page.locator('#context-images img').dblclick()
        self.page.wait_for_function('document.querySelector("#full-image").naturalWidth === 1800')
        self.assertTrue(self.page.is_visible('#image-viewer'))
        self.page.click('#image-actual')
        self.assertEqual(self.page.locator('#full-image').bounding_box()['width'], 1800)
        self.page.click('#image-plus')
        self.assertEqual(self.page.locator('#full-image').bounding_box()['width'], 2250)
        self.page.click('#image-fit')
        self.assertLess(self.page.locator('#full-image').bounding_box()['width'], 1180)
        self.page.keyboard.press('Escape')
        self.assertFalse(self.page.is_visible('#image-viewer'))
        self.assertFalse(self.page.locator('.shell').evaluate('el=>el.inert'))
        self.assertEqual(len(self.page.context.pages), 1)

    def test_all_outer_window_edges_have_resize_targets(self):
        for edge in ('left', 'right', 'top', 'bottom', 'top-left', 'top-right', 'bottom-left', 'bottom-right'):
            self.assertEqual(self.page.locator('[data-resize-edge="' + edge + '"]').count(), 1, edge)

    def test_outer_edges_delegate_to_native_resize(self):
        self.page.evaluate(
            "window.__rects=[];window.pywebview={api:{bounds:()=>Promise.resolve({width:1180,height:840,left:80,top:50}),resize:(...rect)=>{window.__rects.push(rect);return Promise.resolve(true)}}}"
        )
        edges = ('left', 'right', 'top', 'bottom', 'top-left', 'top-right', 'bottom-left', 'bottom-right')
        expected = (
            [1175, 840, 85, 50],
            [1185, 840],
            [1180, 835, 80, 55],
            [1180, 845],
            [1175, 835, 85, 55],
            [1185, 835, 80, 55],
            [1175, 845, 85, 50],
            [1185, 845],
        )
        for edge, rect in zip(edges, expected):
            self.drag('[data-resize-edge="' + edge + '"]', 5, 5)
            try:
                self.page.wait_for_function(
                    'rect => JSON.stringify(window.__rects.at(-1)) === JSON.stringify(rect)', arg=rect, timeout=3000
                )
            except Exception:
                self.fail(f'{edge}: expected {rect}, received {self.page.evaluate("window.__rects")}')

    def test_blur_is_saved_and_reported_to_the_window_from_both_sliders(self):
        self.page.evaluate("""() => {
            window.pywebview = {api: {shape: layout => { window.__layout = layout; return Promise.resolve(true); }}};
            lastShape = ''; scheduleShape();
        }""")
        self.page.wait_for_function('window.__layout?.frost === 0')
        self.page.click('#layout-button')
        self.page.fill('#live-listen-frost', '40')
        self.page.wait_for_function('window.__layout.frost === 40 && window.__layout.frost_rects.length > 0')
        self.wait_option('listen_frost', '40')
        self.settings('preferences')
        self.assertEqual(self.page.input_value('#settings-listen-frost'), '40')

    def test_every_section_opens_alone_and_fits(self):
        self.page.evaluate("view('settings')")
        sections = self.page.evaluate('SECTIONS')
        self.assertEqual(self.page.evaluate('openSection'), 'models')
        for width in (1180, 760):
            self.page.set_viewport_size(dict(width=width, height=760))
            for name, cards in sections.items():
                self.page.evaluate('name => showSection(name)', name)
                shown = self.page.locator('.settings-grid > .card').evaluate_all(
                    'els => els.filter(el => el.checkVisibility()).map(el => el.id)'
                )
                self.assertEqual(shown, cards)
                self.assertTrue(self.page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (name, width))

    def test_back_to_live_returns_to_the_newest_line(self):
        with self.bridge.lock:
            self.bridge.state['transcript'] = 'Line. ' * 3000
            self.bridge.publish()
        self.page.wait_for_function("document.querySelector('#transcript').scrollHeight > 2000")
        self.page.evaluate("document.querySelector('#transcript').scrollTop = 0")
        self.page.click('.back-to-live')
        self.page.wait_for_function("document.querySelector('.back-to-live').hidden")


if __name__ == '__main__':
    unittest.main()
