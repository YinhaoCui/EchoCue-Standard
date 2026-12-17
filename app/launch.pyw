import ctypes
from pathlib import Path
import runpy
import sys
try:
    try:
        user32 = ctypes.WinDLL('user32')
        user32.SetProcessDpiAwarenessContext.argtypes = [ctypes.c_void_p]
        user32.SetProcessDpiAwarenessContext.restype = ctypes.c_int
        user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except Exception:
        try:
            shcore = ctypes.WinDLL('shcore')
            shcore.SetProcessDpiAwareness.argtypes = [ctypes.c_int]
            shcore.SetProcessDpiAwareness.restype = ctypes.c_long
            shcore.SetProcessDpiAwareness(2)
        except Exception:
            pass
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    entry = 'glass_desktop.py'
    runpy.run_path(str(Path(__file__).with_name(entry)), run_name='__main__')
except Exception as exc:
    import tkinter as tk
    from tkinter import messagebox
    root=tk.Tk(); root.withdraw()
    messagebox.showerror('启动失败', '启动遇到 '+type(exc).__name__+'：'+str(exc)+'。请确认已完整解压安装包，并保留 _internal 文件夹。', parent=root)
    root.destroy()
