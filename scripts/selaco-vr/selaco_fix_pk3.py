#!/usr/bin/env python3
"""Build SelacoFix-TargetNull.pk3: two null guards for Selaco's own ZScript.

Selaco (v0.89-bf) aborted the VM twice in VR on 2026-11-29:

1. Player death: SelacoEnemy.isTargetVisible() (ACTORS/AI/AI_Controllers/TargetTracker.zsc)
   calls checkSight(target) without checking target, and a soldier still in its Missile
   state can have none once the player is dead. Guard: return false when target is null.
2. Weapon wheel: HUD.Tick() (zscripts/UI/hud/hud.zs) does curWeapon = SelacoWeapon(readyWeapon)
   and then reads curWeapon.Ammo1. Mid wheel-switch readyWeapon was null or not a SelacoWeapon.
   Guard: only take a real SelacoWeapon; otherwise keep the old one and log the class once
   ("Steam Frame fix: HUD skipped readyWeapon <class>") so the cause shows up in selaco.log.

The pk3 holds Selaco's copies of those two files with the guards added. Loaded after
Selaco.ipk3 (-file), the same full paths take precedence. Nothing in the game is modified.
If Selaco updates, rebuild: an old copy would shadow the new script.

Note: a 'Weapon' field type does not resolve inside class HUD, so the remembered class is a Name.

usage: selaco_fix_pk3.py <Selaco.ipk3> <out.pk3>
"""
import sys
import zipfile

TT = "actors/ai/ai_controllers/targettracker.zsc"
HUD = "zscripts/ui/hud/hud.zs"

TT_ANCHOR = "bool isTargetVisible(int framesVisible = 10, bool checkWeaponLOSRejection = true) {"
TT_ADD = "        if(!target) return false; // Steam Frame fix: target can be gone (player death); checkSight(null) aborts the VM"

HUD_FIELD = "\tSelacoWeapon curWeapon;"
HUD_FIELD_ADD = "\tName frameFixOddWeapon; // Steam Frame fix"
HUD_IF = "\t\tif(CPlayer.readyWeapon != curWeapon) {"
HUD_IF_NEW = [
    "\t\t// Steam Frame fix: only take a real SelacoWeapon; a null or foreign readyWeapon (seen mid weapon-wheel switch in VR) crashed at curWeapon.Ammo1",
    "\t\tif(CPlayer.readyWeapon != curWeapon && !SelacoWeapon(CPlayer.readyWeapon)) {",
    "\t\t\tName fixWn = 'NullWeapon';",
    "\t\t\tif(CPlayer.readyWeapon) fixWn = CPlayer.readyWeapon.GetClassName();",
    "\t\t\tif(fixWn != frameFixOddWeapon) { frameFixOddWeapon = fixWn; Console.Printf(\"Steam Frame fix: HUD skipped readyWeapon %s\", fixWn); }",
    "\t\t}",
    "\t\tif(CPlayer.readyWeapon != curWeapon && SelacoWeapon(CPlayer.readyWeapon)) {",
    "\t\t\tframeFixOddWeapon = 'None';",
]


def find(z, path):
    for n in z.namelist():
        if n.lower().replace("\\", "/") == path:
            return n
    sys.exit(f"{path} not found in the ipk3")


def patch(text, anchor, new_lines):
    nl = "\r\n" if "\r\n" in text else "\n"
    a = anchor + nl
    if text.count(a) != 1:
        sys.exit(f"anchor not found exactly once: {anchor.strip()}")
    return text.replace(a, nl.join(new_lines) + nl)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src = zipfile.ZipFile(sys.argv[1])
    tt_name, hud_name = find(src, TT), find(src, HUD)
    tt = src.read(tt_name).decode("utf-8")
    hud = src.read(hud_name).decode("utf-8")

    line = next((l for l in tt.splitlines() if l.strip() == TT_ANCHOR), None)
    if line is None:
        sys.exit("isTargetVisible anchor not found")
    tt = patch(tt, line, [line, TT_ADD])

    hud = patch(hud, HUD_FIELD, [HUD_FIELD, HUD_FIELD_ADD])
    hud = patch(hud, HUD_IF, HUD_IF_NEW)

    with zipfile.ZipFile(sys.argv[2], "w", zipfile.ZIP_DEFLATED) as out:
        out.writestr("ACTORS/AI/AI_Controllers/TargetTracker.zsc", tt)
        out.writestr("zscripts/UI/hud/hud.zs", hud)
    print("wrote", sys.argv[2])


if __name__ == "__main__":
    main()
