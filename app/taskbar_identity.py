"""Name the window for the taskbar.

The window belongs to pythonw.exe, so without a matching shortcut Windows titles
the taskbar menu "Python" and pins the bare interpreter. These window properties
give it the app's own name, icon and start command.
"""

import ctypes
from ctypes import wintypes
from pathlib import Path
import subprocess
import sys

VT_LPWSTR = 31


class GUID(ctypes.Structure):
    _fields_ = [('a', wintypes.DWORD), ('b', wintypes.WORD), ('c', wintypes.WORD), ('d', ctypes.c_ubyte * 8)]


class PropertyKey(ctypes.Structure):
    _fields_ = [('format', GUID), ('id', wintypes.DWORD)]


class PropVariant(ctypes.Structure):
    _fields_ = [
        ('type', ctypes.c_ushort),
        ('reserved', ctypes.c_ushort * 3),
        ('text', ctypes.c_wchar_p),
        ('padding', ctypes.c_void_p),
    ]


PROPERTY_STORE = GUID(0x886D8EEB, 0x8CF2, 0x4446, (ctypes.c_ubyte * 8)(0x8D, 0x02, 0xCD, 0xBA, 0x1D, 0xBD, 0xCF, 0x99))
APP_USER_MODEL = GUID(0x9F4C2855, 0x9F79, 0x4B39, (ctypes.c_ubyte * 8)(0xA8, 0xD0, 0xE1, 0xD4, 0x2D, 0xE1, 0xD5, 0xF3))
RELAUNCH_COMMAND, RELAUNCH_ICON, RELAUNCH_NAME, MODEL_ID = 2, 3, 4, 5


def relaunch_command(root):
    """What a pinned button starts: the launcher, or the script in a checkout that has none."""
    root = Path(root)
    folder = root.parent if root.name == '_internal' else root
    launcher = folder / 'EchoCue.exe'
    parts = [launcher] if launcher.is_file() else [sys.executable, root / 'app' / 'launch.pyw']
    return subprocess.list2cmdline([str(part) for part in parts])


def properties(root, app_id, name):
    """Window properties in the order they are set; the ID comes last and applies the others."""
    return [
        (RELAUNCH_COMMAND, relaunch_command(root)),
        (RELAUNCH_ICON, str(Path(root) / 'app' / 'assets' / 'echocue.ico') + ',0'),
        (RELAUNCH_NAME, name),
        (MODEL_ID, app_id),
    ]


def apply(hwnd, root, app_id, name):
    """Set the properties on a window. Returns False when Windows refuses; the app works without them."""
    shell = ctypes.WinDLL('shell32')
    shell.SHGetPropertyStoreForWindow.argtypes = [wintypes.HWND, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)]
    shell.SHGetPropertyStoreForWindow.restype = ctypes.c_long
    store = ctypes.c_void_p()
    if shell.SHGetPropertyStoreForWindow(hwnd, ctypes.byref(PROPERTY_STORE), ctypes.byref(store)) < 0:
        return False
    # IPropertyStore after IUnknown: GetCount, GetAt, GetValue, SetValue, Commit.
    table = ctypes.cast(ctypes.cast(store, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
    release = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(table[2])
    set_value = ctypes.WINFUNCTYPE(
        ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(PropertyKey), ctypes.POINTER(PropVariant)
    )(table[6])
    try:
        return all(
            set_value(
                store, ctypes.byref(PropertyKey(APP_USER_MODEL, key)), ctypes.byref(PropVariant(VT_LPWSTR, text=value))
            )
            >= 0
            for key, value in properties(root, app_id, name)
        )
    finally:
        release(store)
