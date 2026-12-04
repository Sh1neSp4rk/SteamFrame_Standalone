#!/usr/bin/env python3
"""Steam Frame controls for Quake III VR (steam.app.3668573126, native q3vr).

Needs the engine patch patches/0003-frame-controller-inputs-and-zoom.patch (adds the actions
frame_bumper_left/right, frame_dpad_*, frame_view, frame_x, frame_y with their vr_button_map_<slot> cvars, and
makes "+zoom" drive the VR scope view). Apply it with q3_patch.sh.

1. Writes a frame_controller OpenXR binding to ~/PCVR/Q3VR-game/q3vr_frame_binding.json and selects it for the app
   with vrcmd (frame_controller_CurrentURL_openxr and the _250820_ variant). SteamVR saves that to steamvr.vrsettings
   itself and loads the file at the next app start, no VR restart. SteamVR must already know the frame_* actions:
   after installing the patched engine, start the game once so SteamVR generates its Touch default, then run this.
   (Until 2026-12 this overwrote the generated default and made it read-only; the SteamVR in SteamOS 20261201 no
   longer falls back to that file when its write fails, which left the game with no binding at all.)
2. Sets the vr_button_map_* cvars in q3config.cfg (game must be closed; backup q3config.cfg.bak-frame-controls).

Undo: vrcmd --set-settings-string steam.app.3668573126.frame_controller_CurrentURL_openxr "" (and the _250820_ key);
restore the q3config backup.
"""
import json, os, re, shutil, subprocess, sys

APP = "steam.app.3668573126"
CFG = os.path.expanduser("~/.config/openvr/config/openxr")
BINDING = os.path.expanduser("~/PCVR/Q3VR-game/q3vr_frame_binding.json")
VRCMD = "/opt/steamvr/bin/linuxarm64/vrcmd"
Q3CFG = os.path.expanduser("~/PCVR/Q3VR-game/home/baseq3/q3config.cfg")
SET = "/actions/running_action_set"
A = SET + "/in/"
L, R = "/user/hand/left/input/", "/user/hand/right/input/"

# Frame input -> q3vr slot -> command (Mike's layout, 2026-11-29)
LAYOUT = {
    "PRIMARYTRIGGER":   "+attack",     # right trigger: fire
    "SECONDARYTRIGGER": "+movedown",   # left trigger: crouch
    "LBUMPER":          "+moveup",     # left bumper: jump
    "RBUMPER":          "+zoom",       # right bumper: zoom (VR scope view, any weapon)
    "DPAD_LEFT":        "weapprev",    # left d-pad left: previous weapon
    "DPAD_RIGHT":       "weapnext",    # left d-pad right: next weapon
    "DPAD_DOWN":        "+button2",    # left d-pad down: use item
    "DPAD_UP":          "+button3",    # left d-pad up: gesture / taunt
    "VIEW":             "+scores",     # left view: scoreboard
    "A":                "+moveup",     # right A: jump (duplicate, as before)
    "B":                "weapnext",    # right B: next weapon (thumb stays on the move stick)
    "FRAME_X":          "weapprev",    # right X: previous weapon
    "FRAME_Y":          "weapon 1",    # right Y: gauntlet (weapon keys together on the right)
}

def btn(path, action):
    return {"path": path, "mode": "button", "inputs": {"click": {"output": A + action}},
            "parameters": {"force_input": "click", "haptic_amplitude": 0}}

sources = []
for H, side in ((L, "left"), (R, "right")):
    sources += [
        btn(H + "trigger", "index_" + side),
        {"path": H + "grip", "mode": "trigger", "inputs": {"pull": {"output": A + "grip_" + side}}},
        {"path": H + "thumbstick", "mode": "joystick",
         "inputs": {"position": {"output": A + "move_on_" + side + "_joy"},
                    "click": {"output": A + "thumbstick_" + side}}},
        btn(H + "bumper", "frame_bumper_" + side),
    ]
sources += [
    btn(R + "a", "button_a"), btn(R + "b", "button_b"),
    btn(R + "x", "frame_x"), btn(R + "y", "frame_y"), btn(R + "menu", "menu_action"),
    btn(L + "dpad_up", "frame_dpad_up"), btn(L + "dpad_down", "frame_dpad_down"),
    btn(L + "dpad_left", "frame_dpad_left"), btn(L + "dpad_right", "frame_dpad_right"),
    btn(L + "view", "frame_view"),
]
binding = {
    "name": "Quake III VR - Steam Frame layout",
    "description": "R: trigger fire, bumper zoom, A jump, B next weapon, X previous weapon, Y gauntlet, stick turn, menu. "
                   "L: trigger crouch, bumper jump, stick move, view scoreboard, d-pad weapons/use item/gesture. "
                   "Grips keep q3vr's weapon wheel (right) and two-hand stabilise (left).",
    "controller_type": "frame_controller", "category": "openxr",
    "interaction_profile": "/interaction_profiles/oculus/touch_controller",
    "options": {"mirror_actions": False},
    "bindings": {SET: {
        "chords": [], "eyetracking": [],
        "haptics": [{"output": A.replace("/in/", "/out/") + "vibrate_" + h + "_feedback",
                     "path": f"/user/hand/{h}/output/haptic"} for h in ("left", "right")],
        "poses": [{"output": A + "hand_pose_" + h, "path": f"/user/hand/{h}/pose/openxr_aim"}
                  for h in ("left", "right")],
        "sources": sources}},
}

def write_binding():
    generated = os.path.join(CFG, APP + "_oculus_touch_0_binding.json")
    if not os.path.exists(generated):
        sys.exit(f"{generated} missing: start Quake III VR once so SteamVR generates it, then rerun")
    known = json.load(open(generated))
    if known.get("controller_type") != "frame_controller":
        names = {v["output"].rsplit("/", 1)[1] for b in known["bindings"].values()
                 for s in b.get("sources", []) for v in s["inputs"].values()}
        missing = sorted({v["output"].rsplit("/", 1)[1] for s in sources for v in s["inputs"].values()} - names)
        if missing:
            sys.exit(f"SteamVR's default lacks {missing}: install the patched engine, start the game once, rerun")
    os.chmod(generated, 0o644)  # SteamVR manages its own default again (older versions of this script locked it)
    json.dump(binding, open(BINDING, "w"), indent=2)
    for key in ("frame_controller_CurrentURL_openxr", "frame_controller_250820_CurrentURL_openxr"):
        subprocess.run([VRCMD, "--set-settings-string", f"{APP}.{key}", "file://" + BINDING],
                       check=True, capture_output=True)
    print(f"binding: {BINDING} selected for {APP}")

def write_config():
    if subprocess.run(["pgrep", "-x", "q3vr"], capture_output=True).returncode == 0:
        sys.exit("Quake III VR is running; close it first (it rewrites q3config.cfg on exit)")
    if not os.path.exists(Q3CFG + ".bak-frame-controls"):
        shutil.copy(Q3CFG, Q3CFG + ".bak-frame-controls")
    text = open(Q3CFG).read()
    for slot, cmd in LAYOUT.items():
        line = f'seta vr_button_map_{slot} "{cmd}"'
        pat = re.compile(rf'^seta vr_button_map_{slot} .*$', re.M)
        text = pat.sub(line, text) if pat.search(text) else text.rstrip("\n") + "\n" + line + "\n"
    open(Q3CFG, "w").write(text)
    print(f"config: {len(LAYOUT)} button slots set in {Q3CFG}")

if __name__ == "__main__":
    write_binding()
    write_config()
