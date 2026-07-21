"""System tray icon and the shared context menu.

The same menu is used by the tray icon and by right clicking Goku, so it is
built on demand by build_menu(app).
"""

from __future__ import annotations

import os

from PySide6.QtGui import QAction, QActionGroup, QIcon
from PySide6.QtWidgets import QMenu, QMessageBox, QSystemTrayIcon

ICON_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "icon.png")

IDLE_OPTIONS = [
    ("Off", 0.0),
    ("1 hour", 60.0),
    ("2 hours", 120.0),
    ("4 hours", 240.0),
    ("6 hours", 360.0),
    ("8 hours", 480.0),
]


def build_menu(app) -> QMenu:
    cfg = app.config
    menu = QMenu()

    act_kame = QAction("Kamehameha now", menu)
    act_kame.triggered.connect(app.pet.kamehameha_now)
    menu.addAction(act_kame)

    act_jump = QAction("Jump", menu)
    act_jump.triggered.connect(app.pet.jump_now)
    menu.addAction(act_jump)

    if len(app.screens()) > 1:
        act_screen = QAction("Move to next screen", menu)
        act_screen.triggered.connect(app.pet.move_to_next_monitor)
        menu.addAction(act_screen)

    menu.addSeparator()

    act_pause = QAction("Pause", menu, checkable=True)
    act_pause.setChecked(cfg.paused)
    act_pause.toggled.connect(lambda v: app.set_option("paused", v))
    menu.addAction(act_pause)

    act_win = QAction("Stand on windows", menu, checkable=True)
    act_win.setChecked(cfg.window_platforms)
    act_win.toggled.connect(lambda v: app.set_option("window_platforms", v))
    menu.addAction(act_win)

    act_bub = QAction("Speech bubbles", menu, checkable=True)
    act_bub.setChecked(cfg.speech_bubbles)
    act_bub.toggled.connect(lambda v: app.set_option("speech_bubbles", v))
    menu.addAction(act_bub)

    act_follow = QAction("Follow mouse", menu, checkable=True)
    act_follow.setChecked(cfg.follow_mouse)
    act_follow.toggled.connect(lambda v: app.set_option("follow_mouse", v))
    menu.addAction(act_follow)

    size_menu = menu.addMenu("Size")
    size_group = QActionGroup(size_menu)
    size_group.setExclusive(True)
    for name in ("small", "medium", "large"):
        a = QAction(name.capitalize(), size_menu, checkable=True)
        a.setChecked(cfg.scale_name == name)
        a.triggered.connect(lambda _c=False, n=name: app.set_scale(n))
        size_group.addAction(a)
        size_menu.addAction(a)

    idle_menu = menu.addMenu("Idle Kamehameha")
    idle_group = QActionGroup(idle_menu)
    idle_group.setExclusive(True)
    for label, minutes in IDLE_OPTIONS:
        a = QAction(label, idle_menu, checkable=True)
        a.setChecked(abs(cfg.idle_minutes - minutes) < 0.01)
        a.triggered.connect(lambda _c=False, m=minutes: app.set_option("idle_minutes", m))
        idle_group.addAction(a)
        idle_menu.addAction(a)

    menu.addSeparator()

    act_about = QAction("About", menu)
    act_about.triggered.connect(app.show_about)
    menu.addAction(act_about)

    act_quit = QAction("Quit", menu)
    act_quit.triggered.connect(app.quit)
    menu.addAction(act_quit)

    return menu


class Tray:
    def __init__(self, app):
        self.app = app
        self.icon = QSystemTrayIcon(QIcon(ICON_PATH))
        self.icon.setToolTip("Goku Desktop Pet")
        self.icon.setContextMenu(build_menu(app))
        self.icon.activated.connect(self._on_activated)
        self.icon.show()

    def refresh(self) -> None:
        self.icon.setContextMenu(build_menu(self.app))

    def _on_activated(self, reason) -> None:
        if reason == QSystemTrayIcon.Trigger:
            self.app.pet.jump_now()


def show_about(parent=None) -> None:
    QMessageBox.information(
        parent,
        "Goku Desktop Pet",
        "Goku Desktop Pet\n\n"
        "A pixel art Goku who wanders your desktop, stands on your windows, "
        "reacts to the mouse, and charges a Kamehameha when left alone.\n\n"
        "Unofficial fan project. Dragon Ball and Goku are the property of their "
        "respective rights holders.",
    )
