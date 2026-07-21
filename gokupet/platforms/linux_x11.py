"""Linux window enumeration via python-xlib and EWMH hints.

Reads _NET_CLIENT_LIST_STACKING for the stacking order, filters out docks,
panels and desktops by _NET_WM_WINDOW_TYPE, and adds frame extents so the top
edge matches the visible titlebar. This works on X11 sessions. Under Wayland
there is no equivalent client accessible list, so this provider simply returns
nothing and Goku stays on the desktop floor.
"""

from __future__ import annotations

import os

from .base import Platform, PlatformProvider

try:
    from Xlib import X, display
    from Xlib.error import XError
    _HAVE_XLIB = True
except Exception:  # pragma: no cover - import guard for non X11 machines
    _HAVE_XLIB = False


class X11Provider(PlatformProvider):
    def __init__(self):
        if not _HAVE_XLIB:
            raise RuntimeError("python-xlib not available")
        if os.environ.get("WAYLAND_DISPLAY") and not os.environ.get("DISPLAY"):
            raise RuntimeError("Wayland session; window platforms unavailable")
        self._d = display.Display()
        self._root = self._d.screen().root
        self._a_list = self._d.intern_atom("_NET_CLIENT_LIST_STACKING")
        self._a_type = self._d.intern_atom("_NET_WM_WINDOW_TYPE")
        self._a_extents = self._d.intern_atom("_NET_FRAME_EXTENTS")
        self._skip_types = {
            self._d.intern_atom(n)
            for n in (
                "_NET_WM_WINDOW_TYPE_DOCK",
                "_NET_WM_WINDOW_TYPE_DESKTOP",
                "_NET_WM_WINDOW_TYPE_TOOLBAR",
                "_NET_WM_WINDOW_TYPE_SPLASH",
                "_NET_WM_WINDOW_TYPE_MENU",
            )
        }

    def _prop(self, win, atom):
        try:
            p = win.get_full_property(atom, X.AnyPropertyType)
            return p.value if p else None
        except XError:
            return None

    def platforms(self) -> list[Platform]:
        stacking = self._prop(self._root, self._a_list)
        if not stacking:
            return []
        result: list[Platform] = []
        # Stacking is bottom to top; reverse so topmost comes first.
        for wid in reversed(list(stacking)):
            try:
                win = self._d.create_resource_object("window", wid)
                attrs = win.get_attributes()
                if attrs is None or attrs.map_state != X.IsViewable:
                    continue
                types = self._prop(win, self._a_type)
                if types and any(t in self._skip_types for t in types):
                    continue
                geom = win.get_geometry()
                coords = win.translate_coords(self._root, 0, 0)
                x = -coords.x
                y = -coords.y
                extents = self._prop(win, self._a_extents)
                top_ext = extents[2] if extents and len(extents) >= 3 else 0
                left_ext = extents[0] if extents else 0
                right_ext = extents[1] if extents else 0
                left = x - left_ext
                right = x + geom.width + right_ext
                top = y - top_ext
                if geom.width < 80 or geom.height < 40:
                    continue
                name = win.get_wm_name() or ""
                result.append(Platform(wid=int(wid), left=left, right=right, top=top, title=str(name)))
            except XError:
                continue
        return result

    def close(self) -> None:
        try:
            self._d.close()
        except Exception:
            pass
