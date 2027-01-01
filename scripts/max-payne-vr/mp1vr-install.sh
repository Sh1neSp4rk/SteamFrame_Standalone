#!/bin/sh
# Max Payne 1 VR (evilSheep v1.0.2) on Steam Frame: the mod's Install.ps1 steps done by hand, add-only.
# Skipped on purpose: the 4 GB exe patch (Steamless) and the 4K textures.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
SA=$HOME/.local/share/Steam/steamapps
G="$SA/common/Max Payne"
P=$SA/compatdata/12140/pfx
P2=$SA/compatdata/12150/pfx
SRC=$HERE/MaxPayneVR-v1.0.2
LIST=$HERE/installed-files.txt

[ -f "$G/maxpayne.exe" ] && [ -f "$G/x_data.ras" ] || { echo "no Max Payne in $G"; exit 1; }
if pgrep -f 'Max Payne[\\]maxpayne\.exe' >/dev/null; then echo "Max Payne is running"; exit 1; fi
: > "$LIST.new"

add() { # add <source> <destination>: never overwrites
    if [ -e "$2" ]; then echo "KEPT (already there): $2"; else cp "$1" "$2"; echo "$2" >> "$LIST.new"; echo "added: $2"; fi
}

for n in d3d8.dll maxpaynevr.asi maxpaynevr_triggers.exe maxpaynevr_triggers_LICENSE.txt maxpaynevr.ini; do
    add "$SRC/mod/$n" "$G/$n"
done
for f in "$SRC"/mod/defaults/*; do add "$f" "$G/$(basename "$f")"; done

# No 4K pack installed: the mod applies [VR] HdTextures at each start, so it must say 0.
python3 - "$G/maxpaynevr.ini" <<'EOF'
import re, sys
p = sys.argv[1]
b = open(p, 'rb').read()
n = re.sub(rb'(?m)^HdTextures=1', b'HdTextures=0', b)
open(p, 'wb').write(n)
print('ini HdTextures:', re.findall(rb'(?m)^HdTextures=\d', n))
EOF

# VR Settings menu page (loose files under data/menu, built from the game's own x_data.ras)
if [ -e "$G/data/menu/menu.txt" ]; then echo "KEPT: data/menu/menu.txt"; else
    python3 "$HERE/mp1vr_menu.py" "$G" "$SRC/installer/vr_page.txt"
    echo "$G/data/menu/menu.txt" >> "$LIST.new"; echo "$G/data/menu/menuid.h" >> "$LIST.new"
fi

# Microsoft D3DX9 + shader compiler (the 32-bit copies already proven in Max Payne 2's prefix), beside the exe
add "$P2/drive_c/windows/syswow64/d3dx9_43.dll" "$G/d3dx9_43.dll"
add "$P2/drive_c/windows/syswow64/d3dcompiler_43.dll" "$G/d3dcompiler_43.dll"

# 32-bit openvr_api.dll where the plugin looks first (<SteamVR runtime>\bin\win32), as for Max Payne 2
mkdir -p "$P/drive_c/vrclient/bin/win32"
add "$P2/drive_c/vrclient/bin/win32/openvr_api.dll" "$P/drive_c/vrclient/bin/win32/openvr_api.dll"

printf 'Max Payne VR v1.0.2 installed %s by hand on Steam Frame; 4K textures off; no 4 GB patch\r\n' "$(date '+%Y-%m-%d %H:%M')" > "$HERE/mp1vr_install.txt"
add "$HERE/mp1vr_install.txt" "$G/mp1vr_install.txt"

cat "$LIST.new" >> "$LIST"; rm "$LIST.new"
chmod +x "$HERE/mp1vr-launch.sh" "$HERE/mp1vr-uninstall.sh"
echo "Done. $(wc -l < "$LIST") files recorded in $LIST"
