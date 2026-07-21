"""Application wiring: QApplication, single instance guard, tray, and the pet."""

from __future__ import annotations

import sys

from PySide6.QtCore import QSharedMemory
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from . import tray as tray_mod
from .assets import AssetManager, ASSET_ROOT
from .config import Config
from .pet import PetWidget
from .platforms import get_provider
from .tray import Tray


class GokuApp(QApplication):
    def __init__(self, argv, args):
        super().__init__(argv)
        self.setQuitOnLastWindowClosed(False)
        self.setApplicationName("Goku Desktop Pet")
        import os

        self.setWindowIcon(QIcon(os.path.join(ASSET_ROOT, "icon.png")))

        self.config = Config.load()
        self._apply_args(args)

        self.assets = AssetManager(self.config.scale)
        self.assets.load()

        self.provider = get_provider(self.config.window_platforms)
        self.pet = PetWidget(self.assets, self.config, self.provider, self._menu_factory)
        self.pet.set_debug(bool(getattr(args, "debug", False)))
        self.pet.show()

        self.tray = Tray(self)

    def _apply_args(self, args) -> None:
        if getattr(args, "scale", None):
            self.config.scale_name = args.scale
        if getattr(args, "idle_minutes", None) is not None:
            self.config.idle_minutes = args.idle_minutes
        if getattr(args, "no_window_platforms", False):
            self.config.window_platforms = False
        if getattr(args, "no_bubbles", False):
            self.config.speech_bubbles = False
        if getattr(args, "follow_mouse", False):
            self.config.follow_mouse = True

    def _menu_factory(self):
        return tray_mod.build_menu(self)

    # menu callbacks --------------------------------------------------------

    def set_option(self, name: str, value) -> None:
        setattr(self.config, name, value)
        self.config.save()
        if name == "window_platforms":
            self.provider.close()
            self.provider = get_provider(value)
            self.pet.provider = self.provider
        self.tray.refresh()

    def set_scale(self, name: str) -> None:
        self.config.scale_name = name
        self.config.save()
        self.pet.rescale()
        self.tray.refresh()

    def show_about(self) -> None:
        tray_mod.show_about(None)

    def quit(self) -> None:  # type: ignore[override]
        try:
            self.pet.shutdown()
        except Exception:
            pass
        super().quit()


def run(argv=None) -> int:
    from .cli import parse_args

    args = parse_args(argv)

    # Single instance guard: a named shared memory segment.
    guard = QSharedMemory("goku-desktop-pet-single-instance")
    app_argv = sys.argv if argv is None else [sys.argv[0]]
    if not guard.create(1):
        # Already running.
        print("Goku is already on your desktop.")
        return 0

    app = GokuApp(app_argv, args)
    app._guard = guard  # keep a reference so it is not garbage collected
    return app.exec()
