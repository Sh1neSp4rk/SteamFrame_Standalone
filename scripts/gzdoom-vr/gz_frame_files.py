#!/usr/bin/env python3
"""Write the GZDoomVR Frame extras (2026-12-05).
- frame-doom.cfg: right stick up/down = previous/next weapon (GZDoomVR leaves RStickUp/RStickDown unbound).
- frame-brutal.cfg: the above plus Brutal Doom's reload/kick on the controller buttons the binding feeds.
- gzdoomvr_brutal_frame_binding.json: gzdoomvr_frame_binding.json (grip 80%) with
    right B      -> Touch X (left_a)            = Pad_X -> reload (game bind in frame-brutal.cfg)
    left bumper  -> Touch B (right appmenu)     = Pad_B -> +jump (GZDoomVR default), Frame-standard jump
  Right X/Y keep Touch B (jump). Everything else unchanged.
Undo: delete the three files, drop '+exec frame-*.cfg' from the launch options."""
import json, copy, os
D = os.path.expanduser("~/PCVR/GZDoomVR")
open(f"{D}/frame-doom.cfg", "w").write(
    "// Steam Frame extras for GZDoomVR (exec'd from the launch options)\n"
    "bind RStickUp weapprev\nbind RStickDown weapnext\n")
open(f"{D}/frame-brutal.cfg", "w").write(
    "// Steam Frame extras for Brutal Doom VR\nexec frame-doom.cfg\n"
    "bind Pad_X reload\n")
b = json.load(open(f"{D}/gzdoomvr_frame_binding.json"))
src = b["bindings"]["/actions/legacy"]["sources"]
out = []
for s in src:
    p = s["path"]
    if p == "/user/hand/right/input/b":
        s = {"path": p, "mode": "button", "inputs": {"click": {"output": "/actions/legacy/in/left_a_press"},
                                                      "touch": {"output": "/actions/legacy/in/left_a_touch"}}}
    elif p == "/user/hand/left/input/bumper":
        if "touch" not in s.get("inputs", {}):   # drop the second (axis1_value) bumper entry
            continue
        s = {"path": p, "mode": "button", "inputs": {"click": {"output": "/actions/legacy/in/right_applicationmenu_press"},
                                                      "touch": {"output": "/actions/legacy/in/right_applicationmenu_touch"}}}
    out.append(s)
b["bindings"]["/actions/legacy"]["sources"] = out
b["name"] = "Brutal Doom VR - Steam Frame"
b["description"] = "GZDoomVR Touch defaults moved onto the Frame: B reload, left bumper jump, grips at 80%."
json.dump(b, open(f"{D}/gzdoomvr_brutal_frame_binding.json", "w"), indent=3)
print("written")
