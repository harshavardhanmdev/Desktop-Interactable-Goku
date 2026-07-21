#!/usr/bin/env bash
# Install Goku Desktop Pet on Linux into a private virtual environment and
# register a desktop launcher and icon. Run from the repo root:
#     bash packaging/install_linux.sh
# Add --autostart to also launch Goku when you log in.

set -e

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PREFIX="${HOME}/.local/share/goku-pet"
BIN_DIR="${HOME}/.local/bin"
APP_DIR="${HOME}/.local/share/applications"
ICON_DIR="${HOME}/.local/share/icons/hicolor/256x256/apps"
AUTOSTART_DIR="${HOME}/.config/autostart"

echo "Creating virtual environment at ${PREFIX} ..."
python3 -m venv "${PREFIX}/venv"
"${PREFIX}/venv/bin/pip" install --upgrade pip >/dev/null
"${PREFIX}/venv/bin/pip" install "${REPO_DIR}"

mkdir -p "${BIN_DIR}" "${APP_DIR}" "${ICON_DIR}"

cat > "${BIN_DIR}/goku-pet" <<EOF
#!/usr/bin/env bash
exec "${PREFIX}/venv/bin/goku-pet" "\$@"
EOF
chmod +x "${BIN_DIR}/goku-pet"

cp "${REPO_DIR}/gokupet/assets/icon.png" "${ICON_DIR}/goku-pet.png"

sed "s|^Exec=goku-pet|Exec=${BIN_DIR}/goku-pet|" \
    "${REPO_DIR}/packaging/goku-pet.desktop" > "${APP_DIR}/goku-pet.desktop"

if [ "${1:-}" = "--autostart" ]; then
    mkdir -p "${AUTOSTART_DIR}"
    cp "${APP_DIR}/goku-pet.desktop" "${AUTOSTART_DIR}/goku-pet.desktop"
    echo "Autostart enabled."
fi

echo
echo "Installed. Make sure ${BIN_DIR} is on your PATH, then run: goku-pet"
echo "You can also find Goku Desktop Pet in your application menu."
