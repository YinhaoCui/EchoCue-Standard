"""One running copy per edition: a second launch brings the first window back.

The controller holds a named mutex for as long as it runs. A later launch that
finds the mutex taken sets a named "show" event and exits; the desktop host
waits on that event and shows its window when it fires.
"""

import ctypes
from ctypes import wintypes

ERROR_ALREADY_EXISTS = 183
WAIT_OBJECT_0 = 0
ASFW_ANY = -1


def names(app_id):
    """(mutex, event) names for one edition, private to the signed-in user's session."""
    return 'Local\\%s.Instance' % app_id, 'Local\\%s.Show' % app_id


def _kernel():
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    kernel.CreateMutexW.restype = wintypes.HANDLE
    kernel.CreateEventW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
    kernel.CreateEventW.restype = wintypes.HANDLE
    kernel.SetEvent.argtypes = [wintypes.HANDLE]
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    return kernel


def claim(app_id):
    """Handles that keep this copy the running one, or None when another copy runs.

    Keep the returned handles open until exit; Windows releases them with the process.
    """
    kernel = _kernel()
    mutex_name, event_name = names(app_id)
    mutex = kernel.CreateMutexW(None, False, mutex_name)
    if not mutex:
        return ()  # cannot tell; let this copy run rather than refuse to start
    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        kernel.CloseHandle(mutex)
        return None
    # Auto-reset, so one launch shows the window once. Created before the host
    # starts, so a launch during start-up is not lost.
    return mutex, kernel.CreateEventW(None, False, False, event_name)


def show_running(app_id):
    """Ask the running copy to show its window. True when the request was sent."""
    kernel = _kernel()
    # The user just launched this copy, so it may hand the foreground on.
    ctypes.windll.user32.AllowSetForegroundWindow(ASFW_ANY)
    event = kernel.CreateEventW(None, False, False, names(app_id)[1])
    if not event:
        return False
    try:
        return bool(kernel.SetEvent(event))
    finally:
        kernel.CloseHandle(event)


def watch(app_id, stopped, on_show):
    """Call on_show each time another launch asks for the window, until stopped is set."""
    kernel = _kernel()
    event = kernel.CreateEventW(None, False, False, names(app_id)[1])
    if not event:
        return
    try:
        while not stopped.is_set():
            if kernel.WaitForSingleObject(event, 250) == WAIT_OBJECT_0 and not stopped.is_set():
                try:
                    on_show()
                except Exception:
                    pass  # a failed show must not end the watch
    finally:
        kernel.CloseHandle(event)
