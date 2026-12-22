"""Windows desktop host for EchoCue Standard."""

import json
import math
import os
from pathlib import Path
import subprocess
import sys
import threading
import urllib.request
from app_paths import ROOT
import single_instance

APP_ID = 'EchoCue-Standard.Desktop'
MIN_SIZE = (760, 560)


def set_topmost(window, value, sync_activation=lambda: None):
    """Apply pin and activation policy together on the native UI thread."""
    from System import Action

    def apply():
        # Reassigning TopMost also changes z-order, even when its value is unchanged.
        if window.on_top != bool(value):
            window.on_top = bool(value)
        sync_activation()

    if window.native.InvokeRequired:
        window.native.Invoke(Action(apply))
    else:
        apply()


def resize_size(width, height):
    """Validate a requested logical window size and keep it above the minimum."""
    try:
        width, height = float(width), float(height)
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(width) and math.isfinite(height)):
        return None
    return (int(min(10000, max(MIN_SIZE[0], width))), int(min(10000, max(MIN_SIZE[1], height))))


def resize_rect(width, height, left=None, top=None):
    size = resize_size(width, height)
    if size is None:
        return None
    if left is None and top is None:
        return size
    try:
        origin = float(left), float(top)
    except (ValueError, TypeError):
        return None
    if not all(math.isfinite(value) and abs(value) <= 100000 for value in origin):
        return None
    return (*size, *(int(value) for value in origin))


def host(url, token):
    import webview

    activation_guard = [None]
    surface_layout = [{}]

    def update_activation():
        guard = activation_guard[0]
        if guard is None:
            return
        policy = surface_layout[0]
        was_guarded = guard.enabled
        guard.set_enabled(bool(window.on_top and policy.get('mouse_only')))
        guard.set_topmost(window.on_top)
        if was_guarded and policy.get('keyboard_editing') is True:
            window.native.Activate()

    class API:
        def drag(self):
            """Use the native Windows move loop for either toolbar."""
            import ctypes
            from ctypes import wintypes
            from System import Action

            def move():
                user = ctypes.WinDLL('user32', use_last_error=True)
                user.ReleaseCapture.argtypes = []
                user.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
                user.SendMessageW.restype = ctypes.c_ssize_t
                user.ReleaseCapture()
                user.SendMessageW(window.native.Handle.ToInt64(), 0x00A1, 2, 0)

            window.native.Invoke(Action(move))

        def shape(self, layout):
            if not isinstance(layout, dict):
                return False
            surface_layout[0] = layout
            if activation_guard[0] is not None:
                from System import Action

                window.native.BeginInvoke(Action(update_activation))
            return True

        def resize(self, width, height, left=None, top=None):
            """Resize any edge; left/top drags also update the window origin."""
            if window.maximized:
                return False
            rect = resize_rect(width, height, left, top)
            if rect is None:
                return False
            window.resize(*rect[:2])
            if len(rect) == 4:
                window.move(*rect[2:])
            return True

        def bounds(self):
            return dict(width=window.width, height=window.height, left=window.x, top=window.y)

        def minimize(self):
            window.minimize()

        def maximize(self):
            if window.maximized:
                window.restore()
            else:
                window.maximize()

        def close(self):
            request_close()

        def close_to(self, choice):
            """The close prompt's answer: tray or quit."""
            if choice == 'tray':
                hide_to_tray()
            elif choice == 'quit':
                quit_app()

    window = webview.create_window(
        'EchoCue Standard',
        url + '/#' + token,
        js_api=API(),
        width=1180,
        height=840,
        min_size=MIN_SIZE,
        frameless=True,
        easy_drag=False,
        background_color='#18212a',
        text_select=True,
    )
    stopped = threading.Event()
    tray = [None]
    latest = [{}]
    quitting = [False]  # set before every real close; other closes ask first
    tray_hinted = [False]

    def fetch(path='/state', body=None):
        request = urllib.request.Request(
            url + path, data=body, headers={'X-Listener-Token': token, 'Content-Type': 'application/json'}
        )
        with urllib.request.urlopen(request, timeout=3) as response:
            return json.load(response)

    def send(payload):
        def run():
            try:
                fetch('/command', json.dumps(payload).encode('utf-8'))
            except (OSError, ValueError):
                pass

        threading.Thread(target=run, daemon=True).start()

    def quit_app():
        quitting[0] = True
        window.destroy()

    def hide_to_tray():
        if not tray[0]:  # no icon to come back from
            window.minimize()
            return
        window.hide()
        if not tray_hinted[0]:
            from System import Action
            from tray_menu import hint

            tray_hinted[0] = True
            text = hint(latest[0])
            window.native.BeginInvoke(Action(lambda: tray[0].notify(text)))

    def request_close():
        choice = latest[0].get('native', {}).get('close_action', 'ask')
        if choice == 'tray':
            hide_to_tray()
        elif choice == 'quit':
            quit_app()
        else:
            window.evaluate_js('window.askClose && askClose()')

    def show_window(view=None):
        import ctypes
        from ctypes import wintypes

        window.show()
        window.restore()
        user32 = ctypes.WinDLL('user32', use_last_error=True)
        user32.SetForegroundWindow.argtypes = [wintypes.HWND]
        user32.SetForegroundWindow.restype = wintypes.BOOL
        user32.SetForegroundWindow(window.native.Handle.ToInt64())
        if view:
            threading.Thread(
                target=lambda: window.evaluate_js(
                    "document.querySelector('button[data-view=%s]').click()" % json.dumps(view)
                ),
                daemon=True,
            ).start()

    def pick(key):
        if key in ('show', 'listen', 'settings'):
            show_window(None if key == 'show' else key)
        elif key in ('start', 'pause'):
            send({'action': 'listen'})
        elif key == 'topmost':
            send({'action': 'window', 'value': key})
        elif key == 'quit':
            quit_app()

    def closed():
        stopped.set()
        try:
            fetch('/command', b'{"action":"close"}')
        except (OSError, ValueError):
            pass
        if tray[0]:
            tray[0].dispose()

    window.events.closed += closed

    def sync():
        window.events.shown.wait()
        window.events.loaded.wait()
        if stopped.is_set():
            return
        from System import Action
        from System.Drawing import Icon
        from tray_menu import Tray
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)

        def initialize():
            from window_activation import MouseActivationGuard

            activation_guard[0] = MouseActivationGuard(window.native.Handle.ToInt64())
            update_activation()
            window.native.Icon = Icon(str(ROOT / 'app/assets/echocue.ico'))
            tray[0] = Tray(ROOT / 'app/assets/echocue.ico', lambda: latest[0], pick, show_window)

            def on_form_closing(sender, args):
                # Alt+F4 and the taskbar's Close follow the close setting; sign-out,
                # shutdown and Task Manager still close at once.
                if quitting[0] or str(args.CloseReason) != 'UserClosing':
                    return
                args.Cancel = True
                threading.Thread(target=request_close, daemon=True).start()

            window.native.FormClosing += on_form_closing

        window.native.Invoke(Action(initialize))
        # A second launch shows this window instead of starting another copy.
        threading.Thread(target=single_instance.watch, args=(APP_ID, stopped, show_window), daemon=True).start()
        failures = 0
        feed_boot, feed_rev = '', -1
        while not stopped.is_set():
            try:
                reply = fetch(f'/state?wait=1&boot={feed_boot}&rev={feed_rev}&tv=0&ov=0')
                if isinstance(reply, dict):
                    if reply.get('boot') and reply['boot'] != feed_boot:
                        feed_boot = reply['boot']
                    if isinstance(reply.get('rev'), int):
                        feed_rev = reply['rev']
                    if isinstance(reply.get('state'), dict):
                        latest[0] = reply['state']
                state = latest[0]
                if state.get('closing'):
                    quit_app()
                    return
                set_topmost(window, state.get('native', {}).get('topmost'), update_activation)
                failures = 0
            except (OSError, ValueError) as exc:
                failures += 1
                print(f'[glass-host] state poll error ({failures}): {exc}', file=sys.stderr, flush=True)
                if failures >= 20:
                    quit_app()
                    return
                stopped.wait(0.25)

    webview.start(sync, gui='edgechromium', private_mode=True)


def main():
    # Before anything writes logs or settings: a second copy only shows the first.
    instance = single_instance.claim(APP_ID)
    if instance is None:
        single_instance.show_running(APP_ID)
        return
    import tkinter as tk
    import audio_answer as a
    from glass_bridge import GlassBridge

    import app_log

    from app_paths import data_path

    app_log.setup(data_path(ROOT, 'logs'))
    app_log.get().info(
        'Starting EchoCue %s',
        (ROOT / 'VERSION').read_text(encoding='utf-8').strip() if (ROOT / 'VERSION').exists() else '',
    )
    root = tk.Tk()
    app_log.install_hooks(root)
    app = a.App(root)
    root.iconbitmap(str(ROOT / 'app/assets/echocue.ico'))
    bridge = GlassBridge(app)

    def window_hotkey(action):
        if action == 'topmost':
            bridge.window_state['topmost'] = not bridge.window_state['topmost']

    app.window_hotkey = window_hotkey
    root.withdraw()
    bridge.updates.begin(check=app.advanced['check_updates'].get() == '1')
    bridge.tick()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    # Avoid putting the session bearer token in process arguments or a disk file.
    env['ECHOCUE_WEB_TOKEN'] = bridge.token
    from app_paths import WORK

    log = (WORK / 'glass-host.log').open('w', encoding='utf-8')
    child = subprocess.Popen(
        [sys.executable, str(Path(__file__).resolve()), '--host', bridge.url],
        env=env,
        stdout=log,
        stderr=log,
        creationflags=0x08000000,
    )
    import screenshot_context

    original_foreground = screenshot_context.foreground_window
    last_target = [None]

    def foreground():
        target = original_foreground()
        if target and target['process'] != child.pid:
            last_target[0] = target
        return last_target[0]

    screenshot_context.foreground_window = foreground

    def check_host():
        if app.closed or getattr(app, 'closing', False):
            return
        code = child.poll()
        if code is not None:
            from tkinter import messagebox

            messagebox.showerror(
                'EchoCue', 'The desktop interface stopped. See work/glass-host.log for details.', parent=root
            )
            app.close()
            return
        root.after(1000, check_host)

    root.after(1500, check_host)
    try:
        root.mainloop()
    finally:
        bridge.close()
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill()
        log.close()


if __name__ == '__main__':
    if '--host' in sys.argv:
        host(sys.argv[-1], os.environ.pop('ECHOCUE_WEB_TOKEN'))
    else:
        main()
