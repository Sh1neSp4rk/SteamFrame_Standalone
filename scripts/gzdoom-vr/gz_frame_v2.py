#!/usr/bin/env python3
"""GZDoomVR on the Steam Frame, layout v2 (2026-12-05). Writes into ~/PCVR/GZDoomVR:
  gzdoomvr_frame_v2_binding.json  SteamVR legacy binding (simulated Oculus Touch) for all GZDoom entries
  frame-gz.cfg                    binds shared by every entry (exec'd by the per-game cfgs)
  frame-doom.cfg / frame-brutal.cfg / frame-heretic.cfg   per-game binds, exec'd with +exec in the launch options
Why the binding looks odd: GZDoomVR only turns the right stick into weapon switching (MWHEELUP/DOWN) while
the right *grip* is held (vr_alternate_mappings: the grip is a shift key, stick past 0.9). So the physical
grips are unbound and right-stick north/south (dpad mode, 75%) presses the legacy right grip instead.
Frame input       -> legacy (Touch) input  -> GZDoom key   -> action
  right trigger   -> right trigger          RTrigger        +attack
  left trigger    -> left trigger           LTrigger        +crouch  (jump and crouch: frame_jumpcrouch.py can swap them)
  left bumper     -> left grip              LShoulder       +jump
  right bumper    -> left A (Touch X)       Pad_X           +altattack (Heretic/Hexen: invuse)
  right A         -> right A                Pad_A           +use (menus: select)
  right B         -> right B (app menu)     Pad_B           Brutal: reload; Heretic/Hexen: invnext; Doom: +use (menus: back)
  menu (right)    -> left Y (app menu)      Pad_Y           menu_main
  view (left)     -> right stick click      RThumb          togglemap
  left stick click-> left stick click       LThumb          +speed
  right stick up/down -> right grip + stick past 0.9        weapprev / weapnext (the engine's own)
  right stick left/right                                     snap turn (the engine's own)
Undo: point the shortcuts back at gzdoomvr_frame_binding.json / gzdoomvr_brutal_frame_binding.json
(vrcmd), restore frame-*.cfg from *.bak-20261205-v2, drop +exec frame-heretic.cfg from Heretic/Hexen."""
import json, os, shutil
D = os.path.expanduser("~/PCVR/GZDoomVR")
L = "/actions/legacy/in/"

def btn(path, out, **params):
    s = {"path": path, "mode": "button",
         "inputs": {"click": {"output": L + out + "_press"}, "touch": {"output": L + out + "_touch"}}}
    if params: s["parameters"] = params
    return s

base = json.load(open(f"{D}/gzdoomvr_frame_binding.json"))
lb = base["bindings"]["/actions/legacy"]
keep = [s for s in lb["sources"] if s["path"].endswith("/input/system")]
src = keep + [
    {"path": "/user/hand/right/input/trigger", "mode": "trigger",
     "inputs": {"pull": {"output": L + "right_axis1_value"}, "click": {"output": L + "right_axis1_press"},
                "touch": {"output": L + "right_axis1_touch"}}},
    {"path": "/user/hand/left/input/trigger", "mode": "trigger",
     "inputs": {"pull": {"output": L + "left_axis1_value"}, "click": {"output": L + "left_axis1_press"},
                "touch": {"output": L + "left_axis1_touch"}}},
    {"path": "/user/hand/left/input/thumbstick", "mode": "joystick",
     "inputs": {"position": {"output": L + "left_axis0_value"}, "click": {"output": L + "left_axis0_press"},
                "touch": {"output": L + "left_axis0_touch"}},
     "parameters": {"deadzone_pct": "10"}},
    {"path": "/user/hand/right/input/thumbstick", "mode": "joystick",
     "inputs": {"position": {"output": L + "right_axis0_value"}, "touch": {"output": L + "right_axis0_touch"}},
     "parameters": {"deadzone_pct": "10"}},
    {"path": "/user/hand/right/input/thumbstick", "mode": "dpad",
     "inputs": {"north": {"output": L + "right_grip_press"}, "south": {"output": L + "right_grip_press"}},
     "parameters": {"sub_mode": "touch", "deadzone_pct": "75", "overlap_pct": "0"}},
    btn("/user/hand/left/input/bumper", "left_grip"),
    btn("/user/hand/right/input/bumper", "left_a"),
    btn("/user/hand/right/input/a", "right_a"),
    btn("/user/hand/right/input/b", "right_applicationmenu"),
    btn("/user/hand/right/input/menu", "left_applicationmenu"),
    {"path": "/user/hand/left/input/view", "mode": "button",
     "inputs": {"click": {"output": L + "right_axis0_press"}}},
]
lb["sources"] = src
base["name"] = "GZDoomVR - Steam Frame layout v2"
base["description"] = ("LT jump, LB crouch, RB alt-fire, A use, B reload/inventory, menu = menu, view = map, "
                       "right stick up/down weapons, grips unbound.")
json.dump(base, open(f"{D}/gzdoomvr_frame_v2_binding.json", "w"), indent=3)

for f in ("frame-doom.cfg", "frame-brutal.cfg"):
    if os.path.exists(f"{D}/{f}") and not os.path.exists(f"{D}/{f}.bak-20261205-v2"):
        shutil.copy(f"{D}/{f}", f"{D}/{f}.bak-20261205-v2")
cfg = {
 "frame-gz.cfg": """// Steam Frame layout v2 for GZDoomVR: binds shared by every entry (see gz_frame_v2.py)
vr_alternate_mappings 1
bind RTrigger +attack
bind LTrigger +crouch
bind LShoulder +jump
bind Pad_A +use
bind Pad_Y menu_main
bind RThumb togglemap
bind LThumb +speed
unbind RShoulder
unbind RStickUp
unbind RStickDown
""",
 "frame-doom.cfg": "// Steam Frame layout v2: Doom\nexec frame-gz.cfg\nbind Pad_X +altattack\nbind Pad_B +use\n",
 "frame-brutal.cfg": "// Steam Frame layout v2: Brutal Doom\nexec frame-gz.cfg\nbind Pad_X +altattack\nbind Pad_B reload\n",
 "frame-heretic.cfg": "// Steam Frame layout v2: Heretic, Hexen, Deathkings\nexec frame-gz.cfg\nbind Pad_X invuse\nbind Pad_B invnext\n",
}
for f, t in cfg.items():
    open(f"{D}/{f}", "w").write(t)
print("written", len(src), "sources")
