#!/bin/bash
# License note: the patch this script applies derives from RippeR37/q3vr (ioquake3), GPL-2.0, and is offered
# under that same license. The rest of this repository is MIT (see LICENSE).
# q3vr on the Frame: HUD, reticle and SP postgame menu are invisible because Mesa rejects the port's multiview
# shaders on its single-view HUD / overlay framebuffers. Apply patches/0001-frame-multiview-hud-overlay.patch,
# rebuild, and install q3vr plus an intact pakQ3VR.pk3 into the game folder.
# Undo: cp "$G/q3vr.pre-hudfix" "$G/q3vr"; git -C "$S" apply -R <patch>
set -e
S="$HOME/PCVR/Q3VR/src"; B="$HOME/PCVR/Q3VR/build"; G="$HOME/PCVR/Q3VR-game"
P="$(cd "$(dirname "$0")" && pwd)/patches/0001-frame-multiview-hud-overlay.patch"
[ -f "$P" ] || P="$HOME/PCVR/Q3VR/patches/0001-frame-multiview-hud-overlay.patch"
cd "$S"
if git apply --reverse --check "$P" 2>/dev/null; then
  echo "patch already applied"
else
  git apply "$P"
fi
git diff --stat
cmake --build "$B" -j6 2>&1 | grep -E -i ' error|FAILED|Linking C executable' | head
[ -f "$G/q3vr.pre-hudfix" ] || cp "$G/q3vr" "$G/q3vr.pre-hudfix"
cp -f "$B/Release/q3vr" "$G/q3vr"
# pakQ3VR.pk3 holds vr.shader (the HUD sprite shader). A copy taken while the pakQ3VR target was still writing
# it is truncated and silently ignored by the engine; only copy a complete archive.
unzip -tq "$S/assets/pakQ3VR.pk3" && cp -f "$S/assets/pakQ3VR.pk3" "$G/baseq3/pakQ3VR.pk3"
unzip -tq "$G/baseq3/pakQ3VR.pk3"
echo "Check: first launch logs 'Multiview HUD buffer: 1280x960, 2 views' in $G/q3vr-last.log"
