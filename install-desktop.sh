#!/bin/sh
# Add SWD Flasher to the desktop's application menu (current user only).
# Run again after moving this folder; remove with: ./install-desktop.sh --remove
set -e
here=$(cd "$(dirname "$0")" && pwd)
apps="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
icons="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/scalable/apps"
if [ "$1" = "--remove" ]; then
    rm -f "$apps/swd-flasher.desktop" "$icons/swd-flasher.svg"
    echo "removed"; exit 0
fi
mkdir -p "$apps" "$icons"
cp "$here/assets/swd-flasher.svg" "$icons/swd-flasher.svg"
cat > "$apps/swd-flasher.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=SWD Flasher
Comment=Program nRF54L15 and other SWD targets with OpenOCD
Exec=python3 "$here/swd_flasher_gui.py" %f
Icon=swd-flasher
Terminal=false
Categories=Development;Electronics;
MimeType=text/x-hex;application/x-executable;
DESKTOP
command -v update-desktop-database >/dev/null && update-desktop-database "$apps" 2>/dev/null || true
echo "installed: $apps/swd-flasher.desktop"
