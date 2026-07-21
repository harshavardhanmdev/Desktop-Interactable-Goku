# PyInstaller spec for Goku Desktop Pet.
# Build from the repo root:  pyinstaller packaging/goku-pet.spec
# Produces a single self contained executable in dist/.

import os
import sys

block_cipher = None

root = os.path.abspath(os.getcwd())
assets = os.path.join(root, "gokupet", "assets")
icon_ico = os.path.join(assets, "icon.ico")
icon_png = os.path.join(assets, "icon.png")

datas = [(assets, os.path.join("gokupet", "assets"))]

a = Analysis(
    ["../run_pet.py"],
    pathex=[root],
    binaries=[],
    datas=datas,
    hiddenimports=["Xlib"] if sys.platform.startswith("linux") else [],
    hookspath=[],
    runtime_hooks=[],
    excludes=["numpy", "scipy", "PIL", "tkinter", "matplotlib"],
    cipher=block_cipher,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    name="goku-pet",
    debug=False,
    strip=False,
    upx=True,
    console=False,
    icon=icon_ico if os.path.exists(icon_ico) else None,
)
