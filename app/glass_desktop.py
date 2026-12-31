"""WebView host and the existing Tk controller run on independent main threads."""

import json
import math
import os
from pathlib import Path
import subprocess
import sys
import threading
import urllib.request
import single_instance
import taskbar_identity

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'vendor'))

APP_ID = 'EchoCue-Standard.Desktop'
APP_NAME = 'EchoCue Standard'


def hit_surfaces(rects, scale):
    """Turn the page's logical surface rects into physical (x, y, w, h, radius)."""
    surfaces = []
    for rect in rects:
        if not isinstance(rect, list) or len(rect) != 5:
            continue
        try:
            x, y, w, h, radius = [float(v) * scale for v in rect]
        except (TypeError, ValueError):
            continue
        if all(math.isfinite(v) for v in (x, y, w, h, radius)) and w > 0 and h > 0:
            surfaces.append((x, y, w, h, max(0.0, min(radius, w / 2, h / 2))))
    return surfaces


def on_surface(px, py, surfaces):
    """True when a physical client point is on one of the rounded surfaces."""
    for x, y, w, h, r in surfaces:
        if not (x <= px < x + w and y <= py < y + h):
            continue
        # Inside the box; only the four rounded corners can still miss.
        dx = max(x + r - px, px - (x + w - r), 0)
        dy = max(y + r - py, py - (y + h - r), 0)
        if dx * dx + dy * dy <= r * r:
            return True
    return False


def host_state(reply):
    """The window settings and closing flag from a /state reply.

    /state answers {'boot', 'rev', 'state': {...}}; a reader with no revision
    always gets the full 'state'. Older replies were the snapshot itself.
    """
    state = reply.get('state', reply) if isinstance(reply, dict) else {}
    native = state.get('native') if isinstance(state, dict) else None
    return (native if isinstance(native, dict) else {}), bool(isinstance(state, dict) and state.get('closing'))


def set_topmost(window, value, sync_activation=lambda: None):
    """pywebview's WinForms on_top setter does not marshal to the UI thread."""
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


MIN_SIZE = (760, 560)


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


def room_limits(main, monitors):
    """How far a window at ``main`` (left, top, right, bottom) can grow on each side.

    ``monitors`` is [(rect, dpi)]. The desktop may be spanned only when every
    monitor has the same scale, because Windows resizes a window whose scale
    changes; otherwise the limit is the monitor holding most of the window.
    """

    def shared(rect):
        return max(0, min(main[2], rect[2]) - max(main[0], rect[0])) * max(
            0, min(main[3], rect[3]) - max(main[1], rect[1])
        )

    if not monitors:
        return (0, 0, 0, 0)
    if len({dpi for _, dpi in monitors}) == 1:
        rects = [rect for rect, _ in monitors]
    else:
        rects = [max((rect for rect, _ in monitors), key=shared)]
    return (
        max(0, main[0] - min(rect[0] for rect in rects)),
        max(0, main[1] - min(rect[1] for rect in rects)),
        max(0, max(rect[2] for rect in rects) - main[2]),
        max(0, max(rect[3] for rect in rects) - main[3]),
    )


def monitor_areas():
    """[(work area, true dpi)] of every monitor, in this process's window coordinates."""
    import ctypes
    from ctypes import wintypes

    class Info(ctypes.Structure):
        _fields_ = [
            ('size', wintypes.DWORD),
            ('full', wintypes.RECT),
            ('work', wintypes.RECT),
            ('flags', wintypes.DWORD),
        ]

    user, shcore = ctypes.WinDLL('user32'), ctypes.WinDLL('shcore')
    callback = ctypes.WINFUNCTYPE(
        wintypes.BOOL, wintypes.HANDLE, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM
    )
    user.EnumDisplayMonitors.argtypes = [wintypes.HDC, ctypes.c_void_p, callback, wintypes.LPARAM]
    user.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.POINTER(Info)]
    user.SetThreadDpiAwarenessContext.argtypes = [ctypes.c_void_p]
    user.SetThreadDpiAwarenessContext.restype = ctypes.c_void_p
    shcore.GetDpiForMonitor.argtypes = [
        wintypes.HANDLE,
        ctypes.c_int,
        ctypes.POINTER(wintypes.UINT),
        ctypes.POINTER(wintypes.UINT),
    ]
    found = []

    def visit(monitor, _dc, _rect, _):
        info, x, y = Info(ctypes.sizeof(Info)), wintypes.UINT(96), wintypes.UINT(96)
        if user.GetMonitorInfoW(monitor, ctypes.byref(info)):
            # This process may see every monitor at one scale; ask for the real one.
            before = user.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
            try:
                shcore.GetDpiForMonitor(monitor, 0, ctypes.byref(x), ctypes.byref(y))
            finally:
                if before:
                    user.SetThreadDpiAwarenessContext(before)
            work = info.work
            found.append(((work.left, work.top, work.right, work.bottom), x.value))
        return True

    user.EnumDisplayMonitors(None, None, callback(visit), 0)
    return found


def host(url, token):
    # Set the controller's transparent base before WebView2 initialization.
    os.environ['WEBVIEW2_DEFAULT_BACKGROUND_COLOR'] = '00000000'
    import webview
    import ctypes

    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    surface_layout = [None]
    shape_sent = [0.0]
    shape_lock = threading.Lock()
    surfaces = [None]  # physical hit rects; None until the page reports them
    region_cleared = [False]
    activation_guard = [None]
    backdrop = [None]
    refresh_backdrop = [lambda: None]
    cover = [None]  # holds the old view while the window's origin moves
    room = [(0, 0, 0, 0)]  # physical pixels added around the main area for Context

    def update_activation():
        guard = activation_guard[0]
        if guard is None:
            return
        policy = surface_layout[0] or {}
        was_guarded = guard.enabled
        # Only a pinned reading window should leave focus with the other app.
        guard.set_enabled(bool(window.on_top and policy.get('mouse_only')))
        guard.set_topmost(window.on_top)
        if was_guarded and policy.get('keyboard_editing') is True:
            window.native.Activate()

    class API:
        def drag(self, x=None, y=None, scale=1):
            """Use the native Windows move loop for either toolbar.

            x and y are the page point that was grabbed, when the pointer has left
            the window since; the window is first brought back under it.
            """
            import ctypes
            from ctypes import wintypes
            from System import Action

            def move():
                user = ctypes.WinDLL('user32', use_last_error=True)
                user.ReleaseCapture.argtypes = []
                user.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
                user.SendMessageW.restype = ctypes.c_ssize_t
                if x is not None:
                    point = wintypes.POINT()
                    user.GetCursorPos(ctypes.byref(point))
                    user.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, *[ctypes.c_int] * 4, wintypes.UINT]
                    user.SetWindowPos(
                        window.native.Handle.ToInt64(),
                        None,
                        point.x - round(x * scale),
                        point.y - round(y * scale),
                        0,
                        0,
                        0x0015,  # keep size, z-order and focus
                    )
                    # Released meanwhile: the move loop would hold on until the next click.
                    user.GetAsyncKeyState.restype = ctypes.c_short
                    if not user.GetAsyncKeyState(2 if user.GetSystemMetrics(23) else 1) & 0x8000:
                        return
                user.ReleaseCapture()
                user.SendMessageW(window.native.Handle.ToInt64(), 0x00A1, 2, 0)

            window.native.Invoke(Action(move))

        def shape(self, layout):
            """Record where the visible web surfaces are, for click-through.

            The window is not clipped: DWM blends the page's own alpha, so every
            rounded edge keeps its anti-aliasing. A binary GDI window region cut
            those edges into steps and showed a pale ring wherever it held no paint.
            """
            import ctypes
            from ctypes import wintypes

            if not isinstance(layout, dict) or not 100 <= layout.get('width', 0) <= 10000:
                return
            rectangles = layout.get('rects', [])
            if not isinstance(rectangles, list) or len(rectangles) > 40:
                return
            sent, scale = layout.get('sent', 0), layout.get('scale', 0)
            with shape_lock:  # each call has its own thread, so they can arrive out of order
                if sent and sent < shape_sent[0]:
                    return True
                shape_sent[0] = sent
                surface_layout[0] = layout
            if activation_guard[0] is not None:
                from System import Action

                # Do not wait on the UI thread from a WebView bridge callback.
                window.native.BeginInvoke(Action(update_activation))
            user = ctypes.WinDLL('user32')
            user.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
            user.SetWindowRgn.argtypes = [wintypes.HWND, wintypes.HANDLE, wintypes.BOOL]
            hwnd = window.native.Handle.ToInt64()
            client = wintypes.RECT()
            if not user.GetClientRect(hwnd, ctypes.byref(client)) or client.right <= 0:
                return
            # The window may already have its next size; the page's own scale still fits its report.
            if not 0.25 <= scale <= 10:
                scale = client.right / layout['width']
            with shape_lock:
                if surface_layout[0] is layout:
                    surfaces[0] = hit_surfaces(rectangles, scale)
            if not region_cleared[0]:
                user.SetWindowRgn(hwnd, None, True)  # drop any region an older build set
                region_cleared[0] = True
            from System import Action

            window.native.BeginInvoke(Action(refresh_backdrop[0]))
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

        def _main_rect(self):
            """The main area on screen: the window without its extra room."""
            import ctypes
            from ctypes import wintypes

            user, rect = ctypes.WinDLL('user32'), wintypes.RECT()
            user.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
            if not user.GetWindowRect(window.native.Handle.ToInt64(), ctypes.byref(rect)):
                return None
            left, top, right, bottom = room[0]
            return rect.left + left, rect.top + top, rect.right - right, rect.bottom - bottom

        def room_limit(self, scale):
            """The most room, in page pixels, the desktop has around the main area."""
            main = self._main_rect()
            if main is None or window.maximized or not 0.25 <= scale <= 10:
                return None
            limits = room_limits(main, monitor_areas())
            return {side: int(value / scale) for side, value in zip(('left', 'top', 'right', 'bottom'), limits)}

        def room(self, left, top, right, bottom, scale):
            """Grow the see-through window around the main area, which stays where it is."""
            import ctypes
            from ctypes import wintypes
            from System import Action

            sides = (left, top, right, bottom)
            if window.maximized or not 0.25 <= scale <= 10 or not all(0 <= side <= 10000 for side in sides):
                return False
            wanted = tuple(round(side * scale) for side in sides)
            moves = wanted[:2] != room[0][:2]

            def apply():
                main = self._main_rect()
                if main is None:
                    return
                user = ctypes.WinDLL('user32')
                user.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, *[ctypes.c_int] * 4, wintypes.UINT]
                if moves:
                    try:
                        if cover[0] is None:
                            from window_cover import WindowCover

                            cover[0] = WindowCover(window.native.Handle.ToInt64())
                        cover[0].show(main)
                    except Exception as error:  # without a cover the panels only flicker
                        print('Window cover unavailable:', error, flush=True)
                x, y = main[0] - wanted[0], main[1] - wanted[1]
                width, height = main[2] + wanted[2] - x, main[3] + wanted[3] - y
                # One call moves and resizes together; keep z-order and focus.
                if user.SetWindowPos(window.native.Handle.ToInt64(), None, x, y, width, height, 0x0014):
                    room[0] = wanted

            window.native.Invoke(Action(apply))
            if moves:  # the page calls room_ready; never stay covered without it
                threading.Timer(0.6, self.room_ready).start()
            return room[0] == wanted

        def frost(self, rectangles, sent):
            """New places for the blur alone, while the main area is being dragged."""
            if not isinstance(rectangles, list) or len(rectangles) > 40:
                return
            with shape_lock:
                if not surface_layout[0] or sent < shape_sent[0]:
                    return
                shape_sent[0] = sent
                surface_layout[0] = dict(surface_layout[0], frost_rects=rectangles)
            from System import Action

            window.native.BeginInvoke(Action(refresh_backdrop[0]))

        def main_moved(self, left, top, right, bottom, scale):
            """The page moved the main area inside the window; the window stays put."""
            sides = (left, top, right, bottom)
            if not 0.25 <= scale <= 10 or not all(0 <= side <= 10000 for side in sides):
                return False
            room[0] = tuple(round(side * scale) for side in sides)
            return True

        def room_ready(self):
            """The page has painted at its new offsets."""
            from System import Action

            if cover[0] is not None and cover[0].active and not stopped.is_set():
                window.native.Invoke(Action(cover[0].hide))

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

    desktop_api = API()
    window = webview.create_window(
        APP_NAME,
        url + '/#' + token,
        js_api=desktop_api,
        width=1180,
        height=840,
        min_size=MIN_SIZE,
        frameless=True,
        easy_drag=False,
        transparent=True,
        text_select=True,
    )
    stopped = threading.Event()

    def fetch(path='/state', body=None):
        request = urllib.request.Request(
            url + path, data=body, headers={'X-Listener-Token': token, 'Content-Type': 'application/json'}
        )
        with urllib.request.urlopen(request, timeout=3) as response:
            return json.load(response)

    latest = [{}]  # the newest full /state snapshot, for the tray menu
    tray = [None]
    quitting = [False]  # set before every real close; other closes ask first
    tray_hinted = [False]

    def send(payload):
        threading.Thread(target=lambda: fetch('/command', json.dumps(payload).encode('utf-8')), daemon=True).start()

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
        window.show()
        window.restore()
        set_topmost(window, latest[0].get('native', {}).get('topmost'), update_activation)
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.WinDLL('user32', use_last_error=True)
        user32.SetForegroundWindow.argtypes = [wintypes.HWND]
        user32.SetForegroundWindow.restype = wintypes.BOOL
        user32.SetForegroundWindow(window.native.Handle.ToInt64())
        if view:  # evaluate_js waits on the UI thread, so never call it from there
            threading.Thread(
                target=lambda: window.evaluate_js(
                    "document.querySelector('button[data-view=%s]').click()" % json.dumps(view)
                ),
                daemon=True,
            ).start()

    def tray_pick(key):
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
        # Tell the controller first: nothing below may keep it running.
        try:
            fetch('/command', b'{"action":"close"}')
        except Exception:
            pass
        if tray[0]:  # otherwise a dead icon stays in the tray until hovered
            try:
                tray[0].dispose()
            except Exception:
                pass

    window.events.closed += closed

    def click_through(hwnd):
        """Let clicks on empty, see-through parts of the window reach the desktop.

        Windows routes a click by window, not by pixel alpha, so this follows the
        cursor: off every surface the window becomes WS_EX_LAYERED|WS_EX_TRANSPARENT,
        on one it takes clicks again. A held button never flips it, so a drag that
        leaves a surface keeps its capture.
        """
        import ctypes
        from ctypes import wintypes
        from System import Action

        user = ctypes.WinDLL('user32')
        user.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
        user.ScreenToClient.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
        user.GetAsyncKeyState.argtypes = [ctypes.c_int]
        user.GetAsyncKeyState.restype = ctypes.c_short
        user.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
        user.GetWindowLongPtrW.restype = ctypes.c_ssize_t
        user.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
        state = None
        while not stopped.wait(0.03):
            point = wintypes.POINT()
            if not user.GetCursorPos(ctypes.byref(point)) or not user.ScreenToClient(hwnd, ctypes.byref(point)):
                continue
            held = any(user.GetAsyncKeyState(key) & 0x8000 for key in (1, 2, 4))
            if held and state is not None:
                continue
            through = surfaces[0] is not None and not on_surface(point.x + 0.5, point.y + 0.5, surfaces[0])
            if through == state:
                continue

            def apply_through(through=through):
                flags = user.GetWindowLongPtrW(hwnd, -20)
                user.SetWindowLongPtrW(hwnd, -20, (flags | 0x20 | 0x80000) if through else (flags & ~0x20))

            # Style changes send window messages synchronously. Serialize them
            # on the UI thread instead of holding a worker lock across SendMessage.
            window.native.Invoke(Action(apply_through))
            state = through

    def native():
        import ctypes
        from ctypes import wintypes
        from System import Action
        from System.Drawing import Color, Icon

        window.events.shown.wait()
        window.events.loaded.wait()
        if stopped.is_set():
            return
        # Let DWM composite the WebView alpha channel instead of cutting every
        # rounded edge with a binary GDI region.
        apply_background = [lambda mode: None]

        def enable_composition():
            # Never fade the HWND: background alpha belongs exclusively to CSS.
            window.native.Opacity = 1.0
            window.native.Icon = Icon(str(ROOT / 'app/assets/echocue.ico'))
            taskbar_identity.apply(window.native.Handle.ToInt64(), ROOT, APP_ID, APP_NAME)
            window.native.webview.DefaultBackgroundColor = Color.FromArgb(0, 0, 0, 0)

            class Margins(ctypes.Structure):
                _fields_ = [(n, ctypes.c_int) for n in ('left', 'right', 'top', 'bottom')]

            class Blur(ctypes.Structure):
                _fields_ = [
                    ('flags', wintypes.DWORD),
                    ('enable', wintypes.BOOL),
                    ('region', wintypes.HANDLE),
                    ('transition', wintypes.BOOL),
                ]

            class Accent(ctypes.Structure):
                _fields_ = [
                    ('state', ctypes.c_int),
                    ('flags', ctypes.c_int),
                    ('color', wintypes.DWORD),
                    ('animation', ctypes.c_int),
                ]

            class Composition(ctypes.Structure):
                _fields_ = [('attribute', ctypes.c_int), ('data', ctypes.c_void_p), ('size', ctypes.c_size_t)]

            dwm = ctypes.WinDLL('dwmapi')
            dwm.DwmExtendFrameIntoClientArea.argtypes = [wintypes.HWND, ctypes.POINTER(Margins)]
            dwm.DwmEnableBlurBehindWindow.argtypes = [wintypes.HWND, ctypes.POINTER(Blur)]
            hwnd = window.native.Handle.ToInt64()
            margins = Margins(-1, -1, -1, -1)
            blur = Blur(1, True, None, False)
            if (
                dwm.DwmExtendFrameIntoClientArea(hwnd, ctypes.byref(margins)) == 0
                and dwm.DwmEnableBlurBehindWindow(hwnd, ctypes.byref(blur)) == 0
            ):
                window.native.BackColor = Color.Black
                reset = ctypes.WinDLL('user32')

                # Accent blur affects the entire HWND, even outside its GDI region.
                # Keep it disabled; material choices are confined to CSS surfaces.
                def set_background(mode):
                    # Transparent-gradient accent also paints the full HWND on
                    # Windows 11. Disable every native accent, including state 2.
                    accent = Accent(0, 0, 0, 0)
                    composition = Composition(
                        19, ctypes.cast(ctypes.pointer(accent), ctypes.c_void_p), ctypes.sizeof(accent)
                    )
                    try:
                        reset.SetWindowCompositionAttribute.argtypes = [wintypes.HWND, ctypes.POINTER(Composition)]
                        reset.SetWindowCompositionAttribute.restype = wintypes.BOOL
                        if not reset.SetWindowCompositionAttribute(hwnd, ctypes.byref(composition)):
                            raise OSError('Windows rejected desktop blur')
                        # Accent reset can reset DWM's alpha-composition state.
                        # Restore it after the reset, using an explicit empty blur
                        # region so no desktop blur covers the rectangular host.
                        gdi = ctypes.WinDLL('gdi32')
                        gdi.CreateRectRgn.argtypes = [ctypes.c_int] * 4
                        gdi.CreateRectRgn.restype = wintypes.HANDLE
                        gdi.DeleteObject.argtypes = [wintypes.HANDLE]
                        region = gdi.CreateRectRgn(0, 0, -1, -1)
                        try:
                            alpha = Blur(3, True, region, False)
                            dwm.DwmExtendFrameIntoClientArea(hwnd, ctypes.byref(margins))
                            dwm.DwmEnableBlurBehindWindow(hwnd, ctypes.byref(alpha))
                        finally:
                            gdi.DeleteObject(region)
                    except (AttributeError, OSError):
                        fetch('/command', b'{"action":"visual_warning"}')

                apply_background[0] = set_background

        window.native.Invoke(Action(enable_composition))

        # Build/load outside the UI thread. The compositor itself has UI affinity.
        backdrop_type = None
        backdrop_failed = [False]
        try:
            from desktop_backdrop import load_backdrop_type, backdrop_parameters, blur_mix

            backdrop_type = load_backdrop_type()
        except Exception as error:
            print('Desktop backdrop unavailable:', error, flush=True)
            backdrop_failed[0] = True
            fetch('/command', b'{"action":"backdrop_error"}')
        last_backdrop = [None]

        def update_backdrop():
            if backdrop_failed[0] or stopped.is_set():
                return
            try:
                layout = surface_layout[0]
                if not layout:
                    return
                scale = layout.get('scale') or window.native.ClientSize.Width / layout['width']
                amount, rectangles = backdrop_parameters(layout, scale)
                signature = (amount, tuple(rectangles))
                if signature == last_backdrop[0]:
                    return
                if amount > 0 and backdrop[0] is None:
                    backdrop[0] = backdrop_type(window.native.Handle)
                if backdrop[0] is not None:
                    from System import Array, Single

                    backdrop[0].Update(*blur_mix(amount), Array[Single](rectangles))
                last_backdrop[0] = signature
            except Exception as error:
                print('Desktop backdrop failed:', error, flush=True)
                backdrop_failed[0] = True
                if backdrop[0] is not None:
                    try:
                        backdrop[0].Dispose()
                    except Exception:
                        pass
                    backdrop[0] = None
                # Do not block a WebView callback on a controller request.
                threading.Thread(target=lambda: fetch('/command', b'{"action":"backdrop_error"}'), daemon=True).start()

        refresh_backdrop[0] = update_backdrop
        window.native.Invoke(Action(update_backdrop))

        def dispose_backdrop(*_):
            if backdrop[0] is not None:
                backdrop[0].Dispose()
                backdrop[0] = None

        window.native.FormClosed += dispose_backdrop

        def on_form_closing(sender, args):
            # Alt+F4 and the taskbar's Close follow the close setting; sign-out,
            # shutdown and Task Manager still close at once.
            if quitting[0] or str(args.CloseReason) != 'UserClosing':
                return
            args.Cancel = True
            threading.Thread(target=request_close, daemon=True).start()

        window.native.FormClosing += on_form_closing

        def install_activation_guard():
            from window_activation import MouseActivationGuard

            activation_guard[0] = MouseActivationGuard(window.native.Handle.ToInt64())
            update_activation()

        window.native.Invoke(Action(install_activation_guard))

        def make_tray():
            from tray_menu import Tray

            tray[0] = Tray(ROOT / 'app/assets/echocue.ico', lambda: latest[0], tray_pick, show_window)

        try:
            window.native.Invoke(Action(make_tray))
        except Exception:
            pass  # the window still works without a tray icon
        # A second launch shows this window instead of starting another copy.
        threading.Thread(target=single_instance.watch, args=(APP_ID, stopped, show_window), daemon=True).start()
        threading.Thread(target=click_through, args=(window.native.Handle.ToInt64(),), daemon=True).start()
        previous = {}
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
                values, closing = host_state({'state': latest[0]})
                failures = 0
                if closing:
                    quit_app()
                    return
                if values != previous:
                    if values.get('background') != previous.get('background'):
                        window.native.Invoke(Action(lambda: apply_background[0](values.get('background', 'frosted'))))
                        if surface_layout[0]:
                            window.native.Invoke(Action(lambda: desktop_api.shape(surface_layout[0])))
                    set_topmost(window, values.get('topmost', False), update_activation)
                    previous = dict(values)
            except Exception as exc:
                failures += 1
                print(f'[glass-host] state poll error ({failures}): {exc}', file=sys.stderr, flush=True)
                if failures >= 20:
                    quit_app()
                    return
                stopped.wait(0.25)

    webview.start(native, gui='edgechromium', private_mode=True)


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

    screenshot_context.own_processes.add(child.pid)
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
