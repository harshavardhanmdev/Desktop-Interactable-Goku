@echo off
REM Build a single file Windows executable. Run from the repo root.
setlocal

python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm packaging\goku-pet.spec

echo.
echo Done. The executable is at dist\goku-pet.exe
endlocal
