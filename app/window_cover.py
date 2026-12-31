"""A still picture of the main area, shown while the window behind it changes origin.

Moving a window's left or top edge moves its old pixels at once, but the page
repaints a few frames later, so the panels would flash in the wrong place. The
cover holds the old view on screen and the real window is clipped away until the
page has painted its new layout.
"""

import ctypes
from ctypes import wintypes as w

_user = ctypes.WinDLL('user32', use_last_error=True)
_gdi = ctypes.WinDLL('gdi32', use_last_error=True)


class _Blend(ctypes.Structure):
    _fields_ = [
        ('op', ctypes.c_ubyte),
        ('flags', ctypes.c_ubyte),
        ('alpha', ctypes.c_ubyte),
        ('format', ctypes.c_ubyte),
    ]


_user.GetDC.argtypes, _user.GetDC.restype = [w.HWND], w.HDC
_user.ReleaseDC.argtypes = [w.HWND, w.HDC]
_user.GetWindowLongPtrW.argtypes, _user.GetWindowLongPtrW.restype = [w.HWND, ctypes.c_int], ctypes.c_ssize_t
_user.SetWindowLongPtrW.argtypes = [w.HWND, ctypes.c_int, ctypes.c_ssize_t]
_user.SetWindowPos.argtypes = [w.HWND, w.HWND, *[ctypes.c_int] * 4, w.UINT]
_user.SetWindowRgn.argtypes = [w.HWND, w.HANDLE, w.BOOL]
_user.ShowWindow.argtypes = [w.HWND, ctypes.c_int]
_user.UpdateLayeredWindow.argtypes = [
    w.HWND,
    w.HDC,
    ctypes.POINTER(w.POINT),
    ctypes.POINTER(w.SIZE),
    w.HDC,
    ctypes.POINTER(w.POINT),
    w.DWORD,
    ctypes.POINTER(_Blend),
    w.DWORD,
]
_gdi.CreateCompatibleDC.argtypes, _gdi.CreateCompatibleDC.restype = [w.HDC], w.HDC
_gdi.CreateCompatibleBitmap.argtypes = [w.HDC, ctypes.c_int, ctypes.c_int]
_gdi.CreateCompatibleBitmap.restype = w.HBITMAP
_gdi.SelectObject.argtypes, _gdi.SelectObject.restype = [w.HDC, w.HANDLE], w.HANDLE
_gdi.DeleteObject.argtypes = [w.HANDLE]
_gdi.DeleteDC.argtypes = [w.HDC]
_gdi.CreateRectRgn.argtypes, _gdi.CreateRectRgn.restype = [ctypes.c_int] * 4, w.HANDLE
_gdi.BitBlt.argtypes = [w.HDC, *[ctypes.c_int] * 4, w.HDC, ctypes.c_int, ctypes.c_int, w.DWORD]

SRCCOPY_LAYERED = 0x40CC0020
LAYERED_CLICK_THROUGH = 0x80000 | 0x20 | 0x80 | 0x08000000  # layered, transparent to input, no taskbar, no focus


class WindowCover:
    """Every method runs on the window's UI thread."""

    def __init__(self, hwnd):
        self.hwnd = hwnd
        self.form = None
        self.active = False

    def _handle(self):
        if self.form is None:
            from System.Windows.Forms import Form, FormBorderStyle

            form = Form()
            form.FormBorderStyle = getattr(FormBorderStyle, 'None')
            form.ShowInTaskbar = False
            handle = form.Handle.ToInt64()
            _user.SetWindowLongPtrW(handle, -20, _user.GetWindowLongPtrW(handle, -20) | LAYERED_CLICK_THROUGH)
            self.form = form
        return self.form.Handle.ToInt64()

    def show(self, rect):
        """Cover ``rect`` (left, top, right, bottom on screen) and clip the real window away."""
        width, height = rect[2] - rect[0], rect[3] - rect[1]
        if width <= 0 or height <= 0:
            return False
        cover = self._handle()
        screen = _user.GetDC(None)
        memory = _gdi.CreateCompatibleDC(screen)
        bitmap = _gdi.CreateCompatibleBitmap(screen, width, height)
        previous = _gdi.SelectObject(memory, bitmap)
        try:
            _gdi.BitBlt(memory, 0, 0, width, height, screen, rect[0], rect[1], SRCCOPY_LAYERED)
            painted = _user.UpdateLayeredWindow(
                cover,
                None,
                ctypes.byref(w.POINT(rect[0], rect[1])),
                ctypes.byref(w.SIZE(width, height)),
                memory,
                ctypes.byref(w.POINT(0, 0)),
                0,
                ctypes.byref(_Blend(0, 0, 255, 0)),
                2,
            )
        finally:
            _gdi.SelectObject(memory, previous)
            _gdi.DeleteObject(bitmap)
            _gdi.DeleteDC(memory)
            _user.ReleaseDC(None, screen)
        if not painted:
            return False
        _user.SetWindowPos(cover, w.HWND(-1), 0, 0, 0, 0, 0x0053)  # topmost, shown, not activated
        _user.SetWindowRgn(self.hwnd, _gdi.CreateRectRgn(0, 0, 0, 0), True)
        self.active = True
        return True

    def hide(self):
        """Bring the real window back, then drop the picture."""
        if not self.active:
            return
        self.active = False
        _user.SetWindowRgn(self.hwnd, None, True)
        if self.form is not None:
            _user.ShowWindow(self.form.Handle.ToInt64(), 0)
