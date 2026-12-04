#!/bin/bash
# License note: the patches this script applies derive from RippeR37/q3vr (ioquake3), GPL-2.0, and are offered
# under that same license. The rest of this repository is MIT (see LICENSE).
# Applies every patches/*.patch in order (skipping ones already applied), rebuilds, and installs q3vr plus an
# intact pakQ3VR.pk3 into the game folder:
#   0001 HUD / screen overlay drawn into multiview targets (Mesa rejects multiview shaders on single-view FBOs)
#   0002 reconnect when a map_restart during a map download leaves the client at "Awaiting gamestate"
#   0003 every Frame controller input (bumpers, d-pad, View, right X/Y) on its own slot, and a working +zoom
# Then run q3_controls.py for the Frame binding and button layout.
# Undo: cp "$G/q3vr.pre-hudfix" "$G/q3vr"; git -C "$S" checkout -- code
set -e
S="$HOME/PCVR/Q3VR/src"; B="$HOME/PCVR/Q3VR/build"; G="$HOME/PCVR/Q3VR-game"
D="$(cd "$(dirname "$0")" && pwd)/patches"
[ -d "$D" ] || D="$HOME/PCVR/Q3VR/patches"
cd "$S"
for P in "$D"/*.patch; do
  if git apply --reverse --check "$P" 2>/dev/null; then
    echo "already applied: $(basename "$P")"
  else
    git apply "$P" && echo "applied: $(basename "$P")"
  fi
done
git diff --stat | tail -1
cmake --build "$B" -j6 2>&1 | grep -E -i ' error|FAILED|Linking C executable' | head
[ -f "$G/q3vr.pre-hudfix" ] || cp "$G/q3vr" "$G/q3vr.pre-hudfix"
cp -f "$B/Release/q3vr" "$G/q3vr"
# pakQ3VR.pk3 holds vr.shader (the HUD sprite shader). A copy taken while the pakQ3VR target was still writing
# it is truncated and silently ignored by the engine; only copy a complete archive.
unzip -tq "$S/assets/pakQ3VR.pk3" && cp -f "$S/assets/pakQ3VR.pk3" "$G/baseq3/pakQ3VR.pk3"
unzip -tq "$G/baseq3/pakQ3VR.pk3"
echo "Check: first launch logs 'Multiview HUD buffer: 1280x960, 2 views' in $G/q3vr-last.log"
