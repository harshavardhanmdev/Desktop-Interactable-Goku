"""Windows window enumeration via ctypes (no pywin32 dependency).

We walk the top level windows in z order, keep the visible, titled, non
minimised, non cloaked ones, and use the DWM extended frame bounds so the top
edge matches what the user actually sees. Our own process windows are skipped.
"""

from __future__ import annotations

import ctypes
import os
from ctypes import wintypes

from .base import Platform, PlatformProvider

user32 = ctypes.windll.user32
dwmapi = ctypes.windll.dwmapi

WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

DWMWA_CLOAKED = 14
DWMWA_EXTENDED_FRAME_BOUNDS = 9

user32.GetWindowThreadProcessId.restype = wintypes.DWORD
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


class WindowsProvider(PlatformProvider):
    def __init__(self):
        self._pid = os.getpid()

    def _extended_rect(self, hwnd) -> RECT | None:
        rect = RECT()
        res = dwmapi.DwmGetWindowAttribute(
            wintypes.HWND(hwnd),
            DWMWA_EXTENDED_FRAME_BOUNDS,
            ctypes.byref(rect),
            ctypes.sizeof(rect),
        )
        if res != 0:
            if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                return None
        return rect

    def _is_cloaked(self, hwnd) -> bool:
        val = ctypes.c_int(0)
        dwmapi.DwmGetWindowAttribute(
            wintypes.HWND(hwnd), DWMWA_CLOAKED, ctypes.byref(val), ctypes.sizeof(val)
        )
        return val.value != 0

    def platforms(self) -> list[Platform]:
        found: list[Platform] = []

        def callback(hwnd, _lparam):
            if not user32.IsWindowVisible(hwnd):
                return True
            if user32.IsIconic(hwnd):
                return True
            length = user32.GetWindowTextLengthW(hwnd)
            if length <= 0:
                return True
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == self._pid:
                return True
            if self._is_cloaked(hwnd):
                return True
            rect = self._extended_rect(hwnd)
            if rect is None:
                return True
            w = rect.right - rect.left
            h = rect.bottom - rect.top
            if w < 80 or h < 40:
                return True
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            found.append(
                Platform(
                    wid=int(hwnd),
                    left=rect.left,
                    right=rect.right,
                    top=rect.top,
                    title=buf.value,
                )
            )
            return True

        user32.EnumWindows(WNDENUMPROC(callback), 0)
        return found
