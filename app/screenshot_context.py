"""Explicit window capture and image attachments; no automatic image collection."""

import base64
import ctypes
from ctypes import wintypes
from contextlib import contextmanager
import os
from pathlib import Path
import subprocess
import threading
import time
import tkinter as tk
import uuid


_user32 = ctypes.WinDLL('user32', use_last_error=True)
_user32.GetForegroundWindow.restype = wintypes.HWND
_user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
_user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_user32.IsWindowVisible.argtypes = [wintypes.HWND]
_user32.IsIconic.argtypes = [wintypes.HWND]
_user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
_WindowCallback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
_user32.EnumWindows.argtypes = [_WindowCallback, wintypes.LPARAM]
_MonitorCallback = ctypes.WINFUNCTYPE(
    wintypes.BOOL, wintypes.HANDLE, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM
)
_user32.EnumDisplayMonitors.argtypes = [wintypes.HDC, ctypes.c_void_p, _MonitorCallback, wintypes.LPARAM]
_dwm = ctypes.WinDLL('dwmapi')
_dwm.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
DWMWA_CLOAKED = 14
WS_EX_TOOLWINDOW = 0x80

# EchoCue's own processes; the desktop host adds itself when it starts.
own_processes = {os.getpid()}


def foreground_window():
    handle = _user32.GetForegroundWindow()
    process = wintypes.DWORD()
    _user32.GetWindowThreadProcessId(handle, ctypes.byref(process))
    title = ctypes.create_unicode_buffer(1024)
    _user32.GetWindowTextW(handle, title, len(title))
    if handle and process.value != os.getpid():
        return {'handle': int(handle), 'process': process.value, 'title': title.value or '未命名窗口'}


def open_windows():
    """Windows a user can pick for a screenshot, most recently used first."""
    found = []

    def visit(handle, _):
        if not _user32.IsWindowVisible(handle) or _user32.IsIconic(handle):
            return True
        if _user32.GetWindowLongW(handle, -20) & WS_EX_TOOLWINDOW:
            return True
        cloaked = wintypes.DWORD()  # suspended apps and windows on other virtual desktops
        _dwm.DwmGetWindowAttribute(handle, DWMWA_CLOAKED, ctypes.byref(cloaked), ctypes.sizeof(cloaked))
        process = wintypes.DWORD()
        _user32.GetWindowThreadProcessId(handle, ctypes.byref(process))
        title = ctypes.create_unicode_buffer(1024)
        _user32.GetWindowTextW(handle, title, len(title))
        kind = ctypes.create_unicode_buffer(64)
        _user32.GetClassNameW(handle, kind, len(kind))
        if title.value.strip() and not cloaked.value and process.value not in own_processes and kind.value != 'Progman':
            found.append({'handle': int(handle), 'process': process.value, 'title': title.value})
        return True

    _user32.EnumWindows(_WindowCallback(visit), 0)
    return found


def screens():
    """Bounds of each monitor in physical pixels, left to right."""
    found = []

    def visit(_monitor, _dc, area, _):
        area = area.contents
        found.append(dict(left=area.left, top=area.top, width=area.right - area.left, height=area.bottom - area.top))
        return True

    _user32.EnumDisplayMonitors(None, None, _MonitorCallback(visit), 0)
    return sorted(found, key=lambda s: (s['left'], s['top']))


def capture_window(target):
    helper = Path(__file__).with_name('capture_window.ps1')
    executable = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    try:
        result = subprocess.run(
            [
                str(executable),
                '-NoProfile',
                '-NonInteractive',
                '-ExecutionPolicy',
                'Bypass',
                '-File',
                str(helper),
                '-WindowHandle',
                str(target['handle']),
                '-WindowProcess',
                str(target['process']),
            ],
            capture_output=True,
            timeout=12,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError('截图超时，请检查目标窗口是否无响应。') from None
    if result.returncode:
        raise RuntimeError('无法截取该窗口：请保持窗口打开且未最小化；受保护窗口可能无法截图。')
    data = result.stdout.decode('ascii').strip()
    if not base64.b64decode(data, validate=True).startswith(b'\x89PNG\r\n\x1a\n'):
        raise RuntimeError('截图数据无效，请重试。')
    return dict(id=uuid.uuid4().hex, title=target['title'], created=time.strftime('%Y-%m-%d %H:%M:%S'), data=data)


def capture_screen(area=None):
    """Capture one monitor as it looks now: the given one, or the one under the pointer."""
    helper = Path(__file__).with_name('capture_screen.ps1')
    executable = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    try:
        result = subprocess.run(
            [
                str(executable),
                '-NoProfile',
                '-NonInteractive',
                '-ExecutionPolicy',
                'Bypass',
                '-File',
                str(helper),
                *(str(area[k]) for k in ('left', 'top', 'width', 'height') if area),
            ],
            capture_output=True,
            timeout=12,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError('屏幕截图超时，请重试。') from None
    if result.returncode:
        raise RuntimeError('无法截取当前屏幕，请重试。')
    data = result.stdout.decode('ascii').strip()
    if not base64.b64decode(data, validate=True).startswith(b'\x89PNG\r\n\x1a\n'):
        raise RuntimeError('截图数据无效，请重试。')
    return dict(id=uuid.uuid4().hex, title='屏幕截图', created=time.strftime('%Y-%m-%d %H:%M:%S'), data=data)


@contextmanager
def image_files(images, folder):
    paths = []
    try:
        for item in images:
            path = Path(folder) / ('attached-' + uuid.uuid4().hex + '.png')
            paths.append(path)
            path.write_bytes(base64.b64decode(item['data'], validate=True))
        yield [str(path) for path in paths]
    finally:
        for path in paths:
            path.unlink(missing_ok=True)


class Screenshots:
    def init_screenshots(self):
        self.capture_target = None
        self.screenshot_busy = False
        self.screenshot_note = tk.StringVar()
        self.update_screenshot_note()
        self.watch_foreground()

    def watch_foreground(self):
        if self.closed:
            return
        try:
            target = foreground_window()
            if target:
                self.capture_target = target
        finally:
            self.root.after(200, self.watch_foreground)

    def update_screenshot_note(self):
        self.screenshot_note.set(f'上下文截图 {len(self.context_images)} 张 · 准备上下文或回答时发送')

    def capture_targets(self):
        """What the page offers in its screenshot list."""
        active = foreground_window() or self.capture_target or {}
        # The window in use comes first; always-on-top ones would otherwise precede it.
        windows = sorted(open_windows(), key=lambda w: w['handle'] != active.get('handle'))
        return dict(
            windows=[dict(id=w['handle'], title=w['title']) for w in windows],
            screens=[dict(id=i, width=s['width'], height=s['height']) for i, s in enumerate(screens())],
        )

    def capture_choice(self, kind, identity):
        """Capture the window or monitor picked from that list, if it is still there."""
        if kind == 'window':
            target = next((w for w in open_windows() if w['handle'] == identity), None)
            if target:
                return self.capture_screenshot(target)
        elif kind == 'screen':
            areas = screens()
            if isinstance(identity, int) and 0 <= identity < len(areas):
                return self.capture_screen(area=areas[identity])
        self.status.set('所选窗口或屏幕已不可用，请重新选择。')

    def capture_screenshot(self, target=None):
        if self.screenshot_busy or getattr(self, 'closing', False):
            return
        target = target or foreground_window() or self.capture_target
        if not target:
            self.status.set('请先切到需要截图的窗口，再返回点击“截取活动窗口”。')
            return
        self.screenshot_busy = True
        revision = self.context_version
        self.status.set('正在截取：' + target['title'])

        def run():
            try:
                result = capture_window(target)
                error = ''
            except Exception as exc:
                result = None
                error = str(exc)
            self.events.put(('screenshot', (revision, result, error)))

        threading.Thread(target=run, daemon=True).start()

    def capture_screen(self, *, delay=0, area=None):
        if self.screenshot_busy or getattr(self, 'closing', False):
            return
        self.screenshot_busy = True
        revision = self.context_version
        self.status.set(
            '3 秒后截取鼠标所在屏幕，请切回目标内容并打开弹窗。'
            if delay
            else '正在截取所选屏幕…'
            if area
            else '正在截取鼠标所在屏幕…'
        )

        def run():
            if delay:
                time.sleep(delay)
            try:
                result = capture_screen(area) if area else capture_screen()
                error = ''
            except Exception as exc:
                result = None
                error = str(exc)
            self.events.put(('screenshot', (revision, result, error)))

        threading.Thread(target=run, daemon=True).start()

    def receive_screenshot(self, payload):
        revision, item, error = payload
        self.screenshot_busy = False
        if error:
            self.status.set(error)
            return
        if revision != self.context_version:
            self.status.set('上下文已变更，本次截图未加入，请重新截图。')
            return
        if any(existing['data'] == item['data'] for existing in self.context_images):
            self.status.set('截图内容未变化，已复用现有截图。')
            return
        if len(self.context_images) >= 20:
            self.status.set('上下文截图最多保留 20 张，请先移除不需要的截图。')
            return
        self.context_images.append(item)
        self.context_changed()
        self.update_screenshot_note()
        self.save_session()
        self.status.set('截图已加入上下文：' + item['title'] + '；可点击“查看截图”检查。')
