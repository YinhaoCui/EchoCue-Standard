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

    def test_listen_controls_turn_see_through_with_the_panel(self):
        # The strongest background alpha of any visible control outside the menus.
        strongest = """amount => {
            const s = $('listen_transparency');
            s.value = amount;
            s.dispatchEvent(new Event('input'));
            const pen = Object.assign(document.createElement('canvas'), {width: 1, height: 1}).getContext('2d');
            return Math.max(...[...document.querySelectorAll('.listen-page :is(button, .meter, #model-badge)')]
                .filter(el => el.getClientRects().length && !el.closest('.menu, #context-drawer'))
                .map(el => {
                    pen.clearRect(0, 0, 1, 1);
                    pen.fillStyle = getComputedStyle(el).backgroundColor;
                    pen.fillRect(0, 0, 1, 1);
                    return pen.getImageData(0, 0, 1, 1).data[3] / 255;
                }));
        }"""
        self.page.add_style_tag(content='* { transition: none !important }')
        self.assertEqual(self.page.evaluate(strongest, 12), 1)  # the main button stays solid by default
        self.assertLess(self.page.evaluate(strongest, 99), 0.2)
        outline = "getComputedStyle(document.querySelector('#pause')).filter"
        self.assertIn('drop-shadow', self.page.evaluate(outline))
        self.page.evaluate(strongest, 12)
        self.assertEqual(self.page.evaluate(outline), 'none')

    def test_context_can_be_dragged_outside_the_listening_panels(self):
        # The app runs in a frame that stands in for the native window on a desktop.
        page = self.page
        page.set_viewport_size(dict(width=1900, height=1000))
        url = page.evaluate('location.origin') + '/#' + listen.TOKEN
        page.goto(url.split('/#')[0] + '/style.css')
        page.evaluate(
            """url => {
            document.documentElement.innerHTML = '<body style="margin:0;background:#fff"></body>';
            const frame = document.createElement('iframe');
            frame.name = 'app';
            frame.src = url;
            frame.style.cssText = 'position:fixed;border:0;left:300px;top:100px;width:1000px;height:700px';
            document.body.append(frame);
        }""",
            url,
        )
        page.wait_for_function("!!frames[0]?.document.querySelector('#context-toggle')?.onclick")
        app = page.frame(name='app')
        app.wait_for_function("typeof current !== 'undefined' && !!current?.native")
        app.evaluate("""() => {
            window.asked = [];
            window.moved = [];
            const frame = window.frameElement;
            window.pywebview = {api: {
                shape: () => Promise.resolve(true),
                main_moved: (...a) => { moved.push(a.slice(0, 4)); return Promise.resolve(true); },
                drag: (...a) => { window.nativeDrag = a; return Promise.resolve(); },
                room_limit: () => Promise.resolve({left: 300, top: 100, right: 600, bottom: 200}),
                room: (left, top, right, bottom) => {
                    asked.push([left, top, right, bottom]);
                    Object.assign(frame.style, {left: 300 - left + 'px', top: 100 - top + 'px',
                        width: 1000 + left + right + 'px', height: 700 + top + bottom + 'px'});
                    return new Promise(done => setTimeout(() => done(true), 30));
                },
            }};
            view('listen');
        }""")
        app.click('#context-toggle')
        answer, drawer = app.locator('.answer-panel'), app.locator('#context-drawer')
        before = answer.bounding_box()  # in desktop coordinates

        def drag(dx, dy):
            box = app.locator('#context-drawer .section-title').bounding_box()
            x, y = box['x'] + 100, box['y'] + 12
            page.mouse.move(x, y)
            page.mouse.down()
            page.mouse.move(x + dx / 2, y + dy / 2, steps=5)
            page.wait_for_timeout(200)
            page.mouse.move(x + dx, y + dy, steps=5)
            page.mouse.up()
            page.wait_for_timeout(300)

        start = drawer.bounding_box()
        drag(560, 60)  # past the right edge
        self.assertAlmostEqual(drawer.bounding_box()['x'], start['x'] + 560, delta=2)
        self.assertEqual(answer.bounding_box(), before)
        start = drawer.bounding_box()
        drag(20 - start['x'], 0)  # all the way to the left edge of the desktop
        self.assertAlmostEqual(drawer.bounding_box()['x'], 20, delta=2)
        self.assertEqual(answer.bounding_box(), before)
        # The window changed once, as Context opened: a change during a drag shows as a flash.
        self.assertEqual(app.evaluate('asked'), [[300, 100, 600, 200]])
        # Dropped across the listening area's edges, its title still takes the pointer.
        for corner in ('top-left', 'top-right', 'bottom-left'):
            edge = app.locator(f'[data-resize-edge="{corner}"]').bounding_box()
            title = app.locator('#context-drawer .section-title').bounding_box()
            drag(edge['x'] - title['x'] - 100, edge['y'] - title['y'] - 8)
            self.assertTrue(
                app.evaluate(
                    '''name => { const r = document.querySelector(`[data-resize-edge="${name}"]`).getBoundingClientRect();
                    return !!document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2).closest('#context-drawer'); }''',
                    corner,
                ),
                corner,
            )
        drag(20 - drawer.bounding_box()['x'], 0)
        # Moving the listening area leaves Context where it is, and never moves the window.
        still = drawer.bounding_box()
        grip = app.locator('.listen-toolbar').bounding_box()
        x, y = grip['x'] + grip['width'] / 2 + 60, grip['y'] + grip['height'] / 2
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x + 150, y + 60, steps=5)
        page.mouse.up()
        page.wait_for_timeout(200)
        now = answer.bounding_box()
        self.assertEqual((now['x'], now['y']), (before['x'] + 150, before['y'] + 60))
        self.assertEqual(drawer.bounding_box(), still)
        self.assertEqual(
            app.evaluate('[asked.length, moved.at(-1), window.nativeDrag]'), [1, [450, 160, 450, 140], None]
        )
        page.mouse.move(x + 150, y + 60)
        page.mouse.down()
        page.mouse.move(x, y, steps=5)
        page.mouse.up()
        page.wait_for_timeout(200)
        self.assertEqual(answer.bounding_box(), before)
        # Off the edge of the screen the whole window is carried on, held at the point that was grabbed.
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(-60, y, steps=8)
        app.wait_for_function('window.nativeDrag')
        page.mouse.up()
        self.assertEqual(app.evaluate('nativeDrag'), [x - 300, y - 100, 1])
        page.wait_for_timeout(500)
        self.assertEqual(app.evaluate('room.left + room.right'), 900)  # room is made again
        drag(20 - drawer.bounding_box()['x'], 0)
        # Closing gives the space back, and Context reopens where it was.
        app.click('#context-close')
        app.wait_for_function('SIDES.every(side => room[side] === 0)')
        self.assertEqual(app.evaluate('asked.at(-1)'), [0, 0, 0, 0])
        self.assertEqual(answer.bounding_box(), before)
        app.click('#context-toggle')
        page.wait_for_timeout(400)
        self.assertAlmostEqual(drawer.bounding_box()['x'], 20, delta=2)
        app.click('#context-reset')
        page.wait_for_timeout(200)
        self.assertAlmostEqual(drawer.bounding_box()['x'], before['x'] + before['width'] - 8 - 560, delta=2)
        self.assertEqual(answer.bounding_box(), before)

    def test_lock_size_stops_every_resize_target(self):
        self.page.evaluate('''() => { window.asked = []; window.pywebview = {api: {
            shape: layout => { window.layoutNow = layout; return Promise.resolve(true); },
            resize: (...rect) => { asked.push(rect); return Promise.resolve(true); },
        }}; lastShape = ''; scheduleShape(); }''')
        targets = self.page.locator('.side-grip, #listen > .splitter, .window-resize-edge')
        shown = lambda: targets.evaluate_all(
            "els => els.filter(el => el.checkVisibility({visibilityProperty: true})).length"
        )
        self.assertGreater(shown(), 10)
        self.page.wait_for_function('window.layoutNow?.rects.length > 10')
        self.page.click('#layout-button')
        self.page.click('#lock-size')
        self.wait_option('lock_size', '1')
        self.assertEqual(shown(), 0)
        self.page.keyboard.press('Escape')
        self.page.wait_for_function('window.layoutNow.rects.length < 10')
        before = self.page.locator('.answer-panel').bounding_box()
        self.page.mouse.move(before['x'] - 2, before['y'] + 100)
        self.page.mouse.down()
        self.page.mouse.move(before['x'] + 80, before['y'] + 100, steps=3)
        self.page.mouse.up()
        self.assertEqual(self.page.locator('.answer-panel').bounding_box(), before)
        self.assertEqual(self.page.evaluate('asked'), [])
        self.page.click('#layout-button')
        self.page.click('#lock-size')
        self.wait_option('lock_size', '0')
        self.assertGreater(shown(), 10)

    def test_context_has_its_own_transparency(self):
        self.page.click('#context-toggle')
        background = "getComputedStyle(document.querySelector('#context-drawer')).backgroundColor"
        panel = "getComputedStyle(document.querySelector('.answer-panel')).backgroundColor"
        before = self.page.evaluate(panel)
        self.assertEqual(self.page.evaluate(background), 'rgb(24, 24, 27)')
        self.page.click('#layout-button')
        self.page.fill('#context_transparency', '60')
        self.wait_option('context_transparency', '60')
        self.assertEqual(self.page.evaluate(background), 'rgba(24, 24, 27, 0.4)')
        self.assertEqual(self.page.evaluate(panel), before)

    def test_listen_opens_at_its_saved_sizes(self):
        self.page.evaluate("view('settings')")
        with self.bridge.lock:
            self.bridge.state['options']['listen_layout'] = '0,386,900,1000,1000'
            self.bridge.publish()
        self.page.wait_for_function("current.options.listen_layout.startsWith('0,386')")
        widths = '''() => new Promise(done => { view('listen'); requestAnimationFrame(() => done(
            ['.listen-toolbar', '.transcript-panel', '.answer-panel'].map(s => document.querySelector(s).offsetWidth))); })'''
        self.assertEqual(self.page.evaluate(widths), [900, 1000, 1000])

    def test_providers_shown_can_be_chosen_and_unused_usage_is_hidden(self):
        def row(name, found, key, shown, current=False, chosen=False):
            return dict(name=name, found=found, key=key, shown=shown, current=current, chosen=chosen)

        with self.bridge.lock:
            self.bridge.state.update(
                providers=['DeepSeek'],
                usage='',
                provider_list=[
                    row('Codex', False, False, False),
                    row('Gemini', False, True, False),
                    row('DeepSeek', True, True, True, current=True),
                ],
            )
            self.bridge.publish()
        self.settings('models')
        self.page.wait_for_function("document.querySelectorAll('#provider-rows input').length === 3")
        self.assertFalse(self.page.is_visible('#usage-card'))
        self.settings('preferences')
        self.page.click('#model-manager summary')
        box = self.page.locator('#provider-rows input')
        self.assertEqual([box.nth(n).is_checked() for n in range(3)], [False, False, True])
        self.assertTrue(box.nth(2).is_disabled())
        self.assertIn('No API key', self.page.text_content('#provider-rows'))
        box.nth(1).check()
        self.wait_option('provider_visibility', '{"Gemini":"1"}')
        # Opening a provider lists its models; the one in use cannot be hidden.
        self.bridge.panel_answers['provider_models'] = dict(
            ok=True,
            result=dict(models=[dict(id=m, shown=True) for m in ('deepseek-chat', 'deepseek-reasoner', 'x')]),
        )
        self.page.locator('.provider-row button').nth(2).click()
        models = self.page.locator('#provider-models input')
        models.nth(2).wait_for()
        self.assertEqual([models.nth(n).is_disabled() for n in range(3)], [True, False, False])
        # The rest of the list arrives by itself.
        self.bridge.panel_answers['provider_models']['result']['models'].append(dict(id='late', shown=True))
        with self.bridge.lock:
            self.bridge.state['provider_list'][2]['models'] = 4
            self.bridge.publish()
        models.nth(3).wait_for()
        self.bridge.panel_answers['provider_models']['result']['models'].pop()
        with self.bridge.lock:
            self.bridge.state['provider_list'][2]['models'] = 3
            self.bridge.publish()
        self.page.wait_for_function("document.querySelectorAll('#provider-models input').length === 3")
        models.nth(1).uncheck()
        self.wait_option('hidden_models', '{"DeepSeek":["deepseek-reasoner"]}')
        self.page.click('#provider-models button:has-text("Hide all")')
        self.wait_option('hidden_models', '{"DeepSeek":["deepseek-reasoner","x"]}')
        self.page.click('#provider-auto')
        self.wait_option('hidden_models', '')
        self.settings('usage-settings')
        self.assertFalse(self.page.is_visible('#quota-refresh'))
        self.assertTrue(self.page.is_visible('#balance-DeepSeek'))
        self.assertFalse(self.page.is_visible('#balance-Kimi'))

    def test_switching_provider_switches_its_models_at_once(self):
        catalogs = {'DeepSeek': ['deepseek-chat', 'deepseek-reasoner'], 'Kiro（本机登录）': ['auto', 'claude-x']}

        def switch(name):
            with self.bridge.lock:
                self.bridge.state.update(provider=name, model=catalogs[name][0], models=catalogs[name])
                self.bridge.publish()

        self.settings('models')
        picker, custom = self.page.locator('#model-picker'), self.page.locator('#model')
        self.assertFalse(custom.is_visible())
        # The app answers once, while the choice is still pending, and says nothing more.
        self.page.focus('#model-picker')
        self.page.evaluate('''() => { const el = $('provider'); el.value = 'Kiro（本机登录）';
            el.dispatchEvent(new Event('change')); }''')
        self.assertTrue(picker.is_disabled())
        switch('Kiro（本机登录）')
        self.page.wait_for_function("$('model-picker').value === 'auto'", timeout=450)
        self.assertTrue(picker.is_enabled())
        self.assertNotIn('deepseek-chat', picker.inner_text())
        # A model of its own: the ID field opens, and the list keeps showing it afterwards.
        self.page.evaluate('''() => { const el = $('model-picker'); el.value = CUSTOM_MODEL;
            el.dispatchEvent(new Event('change')); }''')
        self.assertTrue(custom.is_visible())
        custom.fill('my-model')
        custom.press('Tab')
        self.page.wait_for_function("!pending.has('model')")
        with self.bridge.lock:
            self.assertEqual(self.bridge.commands[-1], dict(action='settings', values=dict(model='my-model')))
            self.bridge.state['model'] = 'my-model'
            self.bridge.publish()
        self.page.wait_for_function("current.model === 'my-model'")
        self.assertTrue(custom.is_visible())
        # Thinking off makes the effort meaningless, so its row goes away.
        effort = self.page.locator('#effort')
        for policy, efforts, shown in (('自动', 3, True), ('关闭', 3, False), ('自动', 2, False)):
            with self.bridge.lock:
                self.bridge.state['options']['thinking_policy'] = policy
                self.bridge.state['efforts'] = ['自动', '服务默认', 'low'][:efforts]
                self.bridge.publish()
            self.page.wait_for_function(
                '([p, n]) => current.options.thinking_policy === p && current.efforts.length === n',
                arg=[policy, efforts],
            )
            self.assertEqual(effort.is_visible(), shown)

    def test_cancel_buttons_follow_the_running_answers(self):
        cancel = self.page.locator('[data-action="cancel"]')
        single = self.page.locator('#active-jobs button')

        def running(*ids):
            jobs = [dict(id=i, done=i not in ids, state='', elapsed=0, span=[0, 0]) for i in (1, 2)]
            with self.bridge.lock:
                self.bridge.state['jobs'] = jobs
                self.bridge.publish()
            self.page.wait_for_function('n => current.jobs.filter(j => !j.done).length === n', arg=len(ids))
            return cancel.is_visible(), single.count()

        self.assertFalse(cancel.is_visible())
        self.assertEqual(running(1), (True, 0))
        self.assertEqual(running(1, 2), (True, 2))
        self.assertEqual(running(), (False, 0))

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
