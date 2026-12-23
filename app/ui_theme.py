"""Dark graphite theme for the remaining native Tk dialogs."""

import sys
import tkinter as tk
from tkinter import ttk

SURFACE = '#141417'
ELEVATED = '#1c1c21'
BACKGROUND = '#09090b'
BORDER = '#27272a'
PRIMARY_BG = '#f4f4f5'
PRIMARY_FG = '#09090b'
INK = '#f4f4f5'
MUTED = '#71717a'


def style_window_chrome(root):
    if sys.platform != 'win32':
        return

    def apply(event=None):
        if event is not None and event.widget is not root:
            return
        try:
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.WinDLL('user32')
            user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
            user32.GetAncestor.restype = wintypes.HWND
            hwnd = user32.GetAncestor(root.winfo_id(), 2)
            set_attribute = ctypes.WinDLL('dwmapi').DwmSetWindowAttribute
            set_attribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
            set_attribute.restype = ctypes.c_long
            # COLORREF stores 0x00BBGGRR:
            # 20: DWMWA_USE_IMMERSIVE_DARK_MODE = 1
            # 33: DWMWA_WINDOW_CORNER_PREFERENCE = 2 (DWMWCP_ROUND)
            # 34: DWMWA_BORDER_COLOR = #27272a -> 0x2a2727
            # 35: DWMWA_CAPTION_COLOR = #111114 -> 0x141111
            # 36: DWMWA_TEXT_COLOR = #f4f4f5 -> 0xf5f4f4
            values = {20: 1, 33: 2, 34: 0x2A2727, 35: 0x141111, 36: 0xF5F4F4}
            root._chrome_results = {}
            for attribute, value in values.items():
                data = wintypes.DWORD(value)
                root._chrome_results[attribute] = set_attribute(
                    hwnd, attribute, ctypes.byref(data), ctypes.sizeof(data)
                )
        except (OSError, AttributeError, tk.TclError):
            pass

    root.bind('<Map>', apply, add='+')
    root.after_idle(apply)


def apply_theme(root):
    style_window_chrome(root)
    root.configure(bg=BACKGROUND)
    for widget in ('Text', 'Listbox', 'Menu'):
        root.option_add('*' + widget + '.Font', ('Microsoft YaHei UI', 10))
    for key, value in {
        'background': SURFACE,
        'foreground': INK,
        'selectBackground': BORDER,
        'selectForeground': INK,
    }.items():
        root.option_add('*Listbox.' + key, value)
    for widget in ('Text', 'Menu', 'Canvas'):
        root.option_add('*' + widget + '.background', SURFACE)
        root.option_add('*' + widget + '.foreground', INK)
    root.option_add('*Text.insertBackground', INK)
    root.option_add('*Text.selectBackground', BORDER)
    root.option_add('*Menu.activeBackground', BORDER)
    root.option_add('*Menu.activeForeground', INK)
    root.option_add('*Toplevel.background', BACKGROUND)
    root.option_add('*Text.relief', 'flat')
    root.option_add('*Text.background', '#0c0c0e')
    root.option_add('*Text.highlightThickness', 1)
    root.option_add('*Text.highlightBackground', BORDER)
    root.option_add('*Text.highlightColor', '#52525b')
    root.option_add('*Text.padX', 10)
    root.option_add('*Text.padY', 8)

    style = ttk.Style(root)
    style.theme_use('clam')
    style.configure(
        '.',
        font=('Microsoft YaHei UI', 10),
        background=SURFACE,
        foreground=INK,
        bordercolor=BORDER,
        lightcolor=BORDER,
        darkcolor=BORDER,
    )
    style.configure('TFrame', background=SURFACE)
    style.configure('TLabel', background=SURFACE, foreground=INK)
    style.configure('Brand.TLabel', font=('Microsoft YaHei UI', 13, 'bold'), background=SURFACE, foreground=INK)
    style.configure('Muted.TLabel', background=SURFACE, foreground=MUTED)
    style.configure(
        'TButton',
        padding=(10, 6),
        relief='flat',
        borderwidth=1,
        background=ELEVATED,
        foreground=INK,
        bordercolor='#2e2e34',
        focusthickness=1,
        focuscolor='#52525b',
    )
    style.map(
        'TButton',
        background=[('disabled', SURFACE), ('pressed', BORDER), ('active', BORDER)],
        foreground=[('disabled', '#52525b')],
    )
    style.configure(
        'Primary.TButton',
        font=('Microsoft YaHei UI', 10, 'bold'),
        background=PRIMARY_BG,
        foreground=PRIMARY_FG,
        bordercolor=PRIMARY_BG,
    )
    style.map(
        'Primary.TButton',
        background=[('disabled', BORDER), ('pressed', '#d4d4d8'), ('active', '#ffffff')],
        foreground=[('disabled', '#52525b'), ('!disabled', PRIMARY_FG)],
    )
    style.configure('TCheckbutton', padding=(0, 4), indicatorbackground='#0c0c0e', indicatorforeground=PRIMARY_FG)
    style.map(
        'TCheckbutton',
        background=[('active', SURFACE)],
        indicatorbackground=[('selected', PRIMARY_BG), ('!selected', '#18181c')],
    )
    for name in ('TEntry', 'TCombobox'):
        style.configure(
            name,
            padding=6,
            fieldbackground='#0c0c0e',
            background=ELEVATED,
            bordercolor=BORDER,
            lightcolor=BORDER,
            darkcolor=BORDER,
            arrowsize=11,
            arrowcolor=MUTED,
            foreground=INK,
            insertcolor=INK,
        )
        style.map(name, bordercolor=[('focus', '#52525b')])
    style.map(
        'TCombobox',
        fieldbackground=[('readonly', '#0c0c0e')],
        selectbackground=[('readonly', '#0c0c0e')],
        selectforeground=[('readonly', INK)],
        bordercolor=[('focus', '#52525b')],
    )
    style.layout(
        'Vertical.TScrollbar',
        [
            (
                'Vertical.Scrollbar.trough',
                {'sticky': 'ns', 'children': [('Vertical.Scrollbar.thumb', {'expand': '1', 'sticky': 'nswe'})]},
            )
        ],
    )
    style.configure(
        'Vertical.TScrollbar',
        background=BORDER,
        troughcolor='#0c0c0e',
        borderwidth=0,
        bordercolor='#0c0c0e',
        lightcolor=BORDER,
        darkcolor=BORDER,
        arrowsize=8,
        width=7,
    )
    style.map('Vertical.TScrollbar', background=[('pressed', MUTED), ('active', '#3f3f46')])
    style.configure('Treeview', rowheight=32, fieldbackground=SURFACE, background=SURFACE, foreground=INK)
    style.map('Treeview', background=[('selected', BORDER)], foreground=[('selected', INK)])
