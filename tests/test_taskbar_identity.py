"""The taskbar must show the app's name, not the Python that runs it."""

import ctypes
from ctypes import wintypes
from pathlib import Path
import tempfile
import unittest

import taskbar_identity as identity


class TaskbarIdentityTests(unittest.TestCase):
    def test_pinned_button_starts_the_launcher_or_the_checkout_script(self):
        with tempfile.TemporaryDirectory() as folder:
            package = Path(folder) / 'my app'
            (package / '_internal').mkdir(parents=True)
            self.assertIn('launch.pyw', identity.relaunch_command(package))
            (package / 'EchoCue.exe').write_bytes(b'')
            expected = f'"{package / "EchoCue.exe"}"'
            self.assertEqual(identity.relaunch_command(package / '_internal'), expected)
            self.assertEqual(identity.relaunch_command(package), expected)

    def test_a_real_window_accepts_and_returns_every_property(self):
        ole = ctypes.WinDLL('ole32')
        ole.CoInitialize(None)
        user = ctypes.WinDLL('user32')
        user.CreateWindowExW.restype = wintypes.HWND
        user.DestroyWindow.argtypes = [wintypes.HWND]
        hwnd = user.CreateWindowExW(0, 'STATIC', 'test', 0, 0, 0, 0, 0, None, None, None, None)
        try:
            root = Path(__file__).resolve().parent.parent
            self.assertTrue(identity.apply(hwnd, root, 'EchoCue.Test', 'EchoCue'))
            shell = ctypes.WinDLL('shell32')
            shell.SHGetPropertyStoreForWindow.argtypes = [wintypes.HWND, ctypes.c_void_p, ctypes.c_void_p]
            store = ctypes.c_void_p()
            shell.SHGetPropertyStoreForWindow(hwnd, ctypes.byref(identity.PROPERTY_STORE), ctypes.byref(store))
            table = ctypes.cast(ctypes.cast(store, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
            get_value = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(table[5])
            for key, expected in identity.properties(root, 'EchoCue.Test', 'EchoCue'):
                value = identity.PropVariant()
                property_key = identity.PropertyKey(identity.APP_USER_MODEL, key)
                self.assertEqual(get_value(store, ctypes.byref(property_key), ctypes.byref(value)), 0)
                self.assertEqual((value.type, value.text), (identity.VT_LPWSTR, expected))
        finally:
            user.DestroyWindow(hwnd)
            ole.CoUninitialize()


if __name__ == '__main__':
    unittest.main()
