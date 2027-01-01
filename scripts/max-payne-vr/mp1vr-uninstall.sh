#!/bin/sh
# Undo for Max Payne 1 VR on Steam Frame: removes exactly the files mp1vr-install.sh added, plus the
# mod's own logs and calibrations (maxpaynevr*), and clears the Steam launch options for app 12140.
# The game's own files, saves and prefix are not touched. Close the game first.
HERE=$(cd "$(dirname "$0")" && pwd)
G="$HOME/.local/share/Steam/steamapps/common/Max Payne"
P=$HOME/.local/share/Steam/steamapps/compatdata/12140/pfx
if pgrep -f 'Max Payne[\\]maxpayne\.exe' >/dev/null; then echo "Max Payne is running"; exit 1; fi
[ -f "$HERE/installed-files.txt" ] && while IFS= read -r f; do [ -n "$f" ] && rm -fv "$f"; done < "$HERE/installed-files.txt"
rm -fv "$G"/maxpaynevr*
rmdir "$G/data/menu" "$G/data" "$P/drive_c/vrclient/bin/win32" 2>/dev/null
python3 "$HOME/PCVR/bin/steam_eval.py" 'SteamClient.Apps.SetAppLaunchOptions(12140, "")'
echo "Removed. This folder ($HERE) can be deleted too."
