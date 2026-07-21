#!/usr/bin/env bash
# Build a single file Linux executable. Run from the repo root.
set -e

python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm packaging/goku-pet.spec

echo
echo "Done. The executable is at dist/goku-pet"
