#!/bin/sh
# Install or update evilSheep's Max Payne 2 VR on a Steam Frame, headless, over SSH.
#   sh mp2vr_install.sh <folder with the extracted release zip> [hotfix maxpayne2vr.asi]
# Run it detached (setsid nohup ... &): it takes about 20 minutes and an SSH drop would kill it.
# It runs the package's own install script with the package's bundled Windows Python under
# Proton 11.0 (ARM64), in a throwaway prefix, so the game's prefix is not touched. The installer
# builds the VR assets from your own game files and keeps its receipt in <game>/MP2VR-Install.
# An existing install is archived first; saves, settings and calibration are kept by the installer.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
PKG=$(cd "$1" && pwd); HOTFIX=${2:-}
SA=$HOME/.local/share/Steam/steamapps
G="$SA/common/Max Payne 2 The Fall of Max Payne"
M=$HOME/.local/share/mp2vr; S=$M/setup
PROTON="$SA/common/Proton 11.0 (ARM64)/proton"

[ -f "$G/maxpayne2.exe" ] || { echo "no Max Payne 2 in $G"; exit 1; }
[ -f "$PKG/setup-files/payload.json" ] || { echo "$PKG is not an extracted release"; exit 1; }
if pgrep -f 'Max Payne 2 The Fall of Max Payne[\\]maxpayne2\.exe' >/dev/null; then echo "close the game first"; exit 1; fi
# A stray .pyc fails the package's integrity check.
find "$PKG" -name __pycache__ -prune -exec rm -rf {} +

mkdir -p "$M/backup" "$S"
if [ -f "$G/maxpayne2vr.asi" ]; then   # archive the current mod files (everything the mod added at top level)
    ( cd "$G" && ls | grep -E '^(maxpayne2vr|maxpayne2gore|MP2VR_|mp2vr|reload_|shoot_|d3d8\.dll$|dinput\.dll$|Max Payne 2 VR\.exe$)' \
        | grep -v '\.log$' > "$M/backup/previous-files.txt" \
      && tar -cf "$M/backup/previous-$(date +%Y%m%d-%H%M).tar" -T "$M/backup/previous-files.txt" )
fi

w() { printf 'Z:%s' "$1" | tr / '\\'; }
export MP2VR_PKG="$(w "$PKG")" MP2VR_GAME="$(w "$G")" MP2VR_LOG="$(w "$S/install.log")"
export PYTHONDONTWRITEBYTECODE=1 STEAM_COMPAT_CLIENT_INSTALL_PATH=$HOME/.local/share/Steam STEAM_COMPAT_DATA_PATH=$S/proton-installer
mkdir -p "$STEAM_COMPAT_DATA_PATH"
cd "$PKG"
# Forward slashes for the script path: backslashes do not survive Proton's argument handling.
timeout 5400 "$PROTON" run setup-files/python/python.exe -I -B -u "Z:$HERE/run_install.py" > "$S/proton.log" 2>&1 || true
tail -n 3 "$S/install.log"
grep -q '^EXIT 0' "$S/install.log" || { echo "installer failed; see $S/install.log (game folder unchanged)"; exit 1; }

if [ -n "$HOTFIX" ]; then cp "$HOTFIX" "$G/maxpayne2vr.asi"; fi
cp "$G/maxpayne2vr.asi" "$M/backup/maxpayne2vr.asi.unpatched"
python3 "$HERE/mp2vr_patch_asi.py" "$G/maxpayne2vr.asi"
[ -f "$G/mp2vrcmp.dll" ] || echo "NOTE: mp2vrcmp.dll (the compatibility shim) is not in the game folder yet; see the game page."
rm -rf "$S"
echo "Done. Launch options: \"$M/mp2vr-launch.sh\" %command%"
