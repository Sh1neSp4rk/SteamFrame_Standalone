#!/usr/bin/env python3
"""One switch for jump and crouch on the Steam Frame's left hand, across every game that follows FRAME-LAYOUT.md.

  frame_jumpcrouch.py               show the setting and what each game has now
  frame_jumpcrouch.py bumper        standard: left trigger crouch, left bumper jump (the Quake games' layout)
  frame_jumpcrouch.py trigger       swapped:  left trigger jump,   left bumper crouch
  frame_jumpcrouch.py apply         re-apply the saved setting (run it after any per-game binding script,
                                    which always writes the standard)
  add --dry-run to print what would change without writing

The setting lives in ~/PCVR/frame-layout.conf (jump=bumper or jump=trigger). Every change is idempotent: the
tool knows which action is jump and which is crouch in each game and puts each on the side the setting asks
for, so running it twice changes nothing. Before its first write to a file it keeps <file>.bak-jumpcrouch.

Where the swap happens, per game:
  cfg      the game's own config line for each button (Counter-Strike, the GZDoom family, Doom 3 BFG)
  binding  the SteamVR OpenXR binding file: the left trigger and left bumper trade actions
           (Red Faction, Quake, Quake II, Quake III, Jedi Academy/Outcast, Unreal Revived)

Close the games first (Doom 3 rewrites its cfg on exit). A changed binding file is read when the game next
starts; if a game keeps the old buttons, restart the VR session:
  systemctl --user restart gamescope-session.target

Some games put an analog action on the trigger (Quake's run, Quake II's crouch, Jedi's crouch, Unreal's
crouch). Swapped, that action sits on the bumper as a plain click. SteamVR has to accept a click for an
analog action there; that is marked "click->analog" in the status and needs a check in the headset.
"""
import json, os, re, shutil, sys

HOME = os.path.expanduser("~")
CONF = f"{HOME}/PCVR/frame-layout.conf"
L_TRIG, L_BUMP = "/user/hand/left/input/trigger", "/user/hand/left/input/bumper"

# ----------------------------------------------------------------------------------------------- registry
# cfg games: (regex for the trigger line, regex for the bumper line, line template, jump value, crouch value)
CFG_GAMES = [
    {"name": "Counter-Strike VR", "files": [f"{HOME}/PCVR/CSVR/game/cstrike/frame_controls.cfg"],
     "trigger": ("vr_button_trigger_left", 'vr_button_trigger_left "{}"'),
     "bumper": ("vr_button_bumper_left", 'vr_button_bumper_left "{}"'),
     "jump": "+jump", "crouch": "+duck", "process": "xash3d"},
    {"name": "GZDoomVR (Doom, Brutal Doom, Heretic, Hexen)", "files": [f"{HOME}/PCVR/GZDoomVR/frame-gz.cfg"],
     "trigger": ("bind LTrigger", "bind LTrigger {}"),
     "bumper": ("bind LShoulder", "bind LShoulder {}"),
     "jump": "+jump", "crouch": "+crouch", "process": "gzdoomvr.exe"},
    # Doom 3 BFG VR: legacy OpenVR. The binding sends the left trigger as the legacy trigger (JOY40) and the
    # left bumper as the legacy grip (JOY33). The game reads and rewrites the copy in its save path; the
    # game-folder copy that d3_frame_binding.py writes is shadowed by it.
    {"name": "Doom 3 BFG VR",
     "files": [f"{HOME}/.doom3bfgvr/Fully Possessed/vr_openvr.cfg"],
     "trigger": ('bind "JOY40"', 'bind "JOY40" "{}"'),
     "bumper": ('bind "JOY33"', 'bind "JOY33" "{}"'),
     "jump": "_moveup", "crouch": "_movedown", "process": "Doom3BFGVR"},
]

# binding games: action set, jump action, crouch action, analog = actions the trigger carries as "pull"
BINDING_GAMES = [
    {"name": "Red Faction VR", "file": f"{HOME}/PCVR/RedFactionVR/rf_frame_binding.json",
     "set": "/actions/gameplay", "jump": "jump", "crouch": "crouch", "analog": set()},
    {"name": "Quake (Team Beef PCVR)", "file": f"{HOME}/PCVR/QuakePCVR-game/q1pc_frame_binding.json",
     "set": "/actions/gameplay", "jump": "akey", "crouch": "trigger", "analog": {"trigger"},
     "note": "no crouch in Quake: the crouch slot is run"},
    {"name": "Quake II VR", "file": f"{HOME}/PCVR/Quake2VR-game/q2vr_frame_binding.json",
     "set": "/actions/gameplay", "jump": "b_click", "crouch": "squeeze", "analog": {"squeeze"}},
    {"name": "Quake III VR", "file": f"{HOME}/PCVR/Q3VR-game/q3vr_frame_binding.json",
     "set": "/actions/running_action_set", "jump": "frame_bumper_left", "crouch": "index_left", "analog": set()},
    {"name": "Jedi Academy VR", "file": f"{HOME}/PCVR/JKXR/jka/jkxr_frame_binding.json",
     "set": "/actions/jkxr_gameplay", "jump": "frame_bumper", "crouch": "trigger", "analog": {"trigger"}},
    {"name": "Jedi Outcast VR", "file": f"{HOME}/PCVR/JKXR/jko/jkxr_frame_binding.json",
     "set": "/actions/jkxr_gameplay", "jump": "frame_bumper", "crouch": "trigger", "analog": {"trigger"}},
    {"name": "Unreal Revived VR", "file": f"{HOME}/PCVR/UnrealRevivedVR/ur_frame_binding.json",
     "set": "/actions/revived_motion", "jump": "squeeze_click", "crouch": "trigger", "analog": {"trigger"}},
]


def backup(path, dry):
    b = path + ".bak-jumpcrouch"
    if not dry and not os.path.exists(b):
        shutil.copy2(path, b)


def running(proc):
    return os.system(f"pgrep -x '{proc[:15]}' >/dev/null 2>&1") == 0


# ----------------------------------------------------------------------------------------------- cfg games
def cfg_state(g, path):
    text = open(path, newline="").read()
    have = {}
    for side in ("trigger", "bumper"):
        m = re.search(r"^" + re.escape(g[side][0]) + r'\s+"?([^"\s]+)"?', text, re.M)
        have[side] = m.group(1) if m else None
    j, c = g["jump"].lower(), g["crouch"].lower()
    t, b = (have["trigger"] or "").lower(), (have["bumper"] or "").lower()
    if (t, b) == (c, j):
        return "bumper", text
    if (t, b) == (j, c):
        return "trigger", text
    return f"other (trigger {have['trigger']}, bumper {have['bumper']})", text


def cfg_apply(g, want, dry):
    out = []
    for path in g["files"]:
        if not os.path.exists(path):
            out.append(f"    {path}: missing, skipped")
            continue
        state, text = cfg_state(g, path)
        if state == want:
            out.append(f"    {path}: already jump on {want}")
            continue
        if not state in ("bumper", "trigger"):
            out.append(f"    {path}: {state}; not a jump/crouch pair, left alone")
            continue
        vals = {"trigger": g["jump"] if want == "trigger" else g["crouch"],
                "bumper": g["crouch"] if want == "trigger" else g["jump"]}
        for side in ("trigger", "bumper"):
            # [^\r\n]* keeps a CRLF line's \r (Doom 3 writes its cfg with CRLF)
            text = re.sub(r"^" + re.escape(g[side][0]) + r"(?=\s)[^\r\n]*", g[side][1].format(vals[side]), text, count=1, flags=re.M)
        backup(path, dry)
        if not dry:
            open(path, "w", newline="").write(text)
            if cfg_state(g, path)[0] != want:
                sys.exit(f"{path}: rewrite did not take; restore {path}.bak-jumpcrouch")
        out.append(f"    {path}: jump on {state} -> {want}")
    return out


# ----------------------------------------------------------------------------------------------- binding games
def left_sources(d, aset):
    srcs = d["bindings"][aset]["sources"]
    return [s for s in srcs if s.get("path") == L_TRIG], [s for s in srcs if s.get("path") == L_BUMP]


def outputs(s):
    return {k: v.get("output", "").rsplit("/", 1)[-1] for k, v in s.get("inputs", {}).items()}


def binding_state(g, d):
    trig, bump = left_sources(d, g["set"])
    t = {a for s in trig for a in outputs(s).values()}
    b = {a for s in bump for a in outputs(s).values()}
    if g["crouch"] in t and g["jump"] in b:
        return "bumper"
    if g["jump"] in t and g["crouch"] in b:
        return "trigger"
    return f"other (trigger {sorted(t)}, bumper {sorted(b)})"


def binding_apply(g, want, dry):
    path = g["file"]
    if not os.path.exists(path):
        return [f"    {path}: missing, skipped"]
    d = json.load(open(path))
    state = binding_state(g, d)
    if state == want:
        return [f"    {path}: already jump on {want}"]
    if state not in ("bumper", "trigger"):
        return [f"    {path}: {state}; left alone"]
    on_trigger = g["jump"] if want == "trigger" else g["crouch"]
    on_bumper = g["crouch"] if want == "trigger" else g["jump"]
    prefix = g["set"] + "/in/"
    trig, bump = left_sources(d, g["set"])
    # the trigger source that carries jump/crouch: analog actions ride on "pull" (mode trigger), others on "click"
    for s in trig:
        ins = s.get("inputs", {})
        keys = [k for k, v in ins.items() if v.get("output", "").rsplit("/", 1)[-1] in (g["jump"], g["crouch"])]
        if not keys:
            continue
        for k in keys:
            del ins[k]
        ins["pull" if on_trigger in g["analog"] else "click"] = {"output": prefix + on_trigger}
        s["mode"] = "trigger" if on_trigger in g["analog"] or s.get("mode") == "trigger" else "button"
    for s in bump:
        ins = s.get("inputs", {})
        keys = [k for k, v in ins.items() if v.get("output", "").rsplit("/", 1)[-1] in (g["jump"], g["crouch"])]
        if not keys:
            continue
        for k in keys:
            del ins[k]
        ins["click"] = {"output": prefix + on_bumper}
        s["mode"] = "button"
    tag = " [jump on the left trigger]"
    desc = d.get("description", "").replace(tag, "")
    d["description"] = desc + (tag if want == "trigger" else "")
    backup(path, dry)
    if not dry:
        json.dump(d, open(path, "w"), indent=2)
    note = " (click->analog: check in the headset)" if on_bumper in g["analog"] else ""
    return [f"    {path}: jump on {state} -> {want}{note}"]


# ----------------------------------------------------------------------------------------------- main
def read_conf():
    try:
        for line in open(CONF):
            m = re.match(r"\s*jump\s*=\s*(bumper|trigger)\s*$", line)
            if m:
                return m.group(1)
    except FileNotFoundError:
        pass
    return "bumper"


def status():
    print(f"setting: jump={read_conf()}  ({CONF})")
    for g in CFG_GAMES:
        for p in g["files"]:
            st = cfg_state(g, p)[0] if os.path.exists(p) else "missing"
            print(f"  {g['name']:<46} cfg      {st:<8} {p.replace(HOME, '~')}")
    for g in BINDING_GAMES:
        p = g["file"]
        st = binding_state(g, json.load(open(p))) if os.path.exists(p) else "missing"
        print(f"  {g['name']:<46} binding  {st:<8} {p.replace(HOME, '~')}")


def main():
    args = [a for a in sys.argv[1:] if a != "--dry-run"]
    dry = "--dry-run" in sys.argv
    if not args:
        status()
        return
    want = read_conf() if args[0] == "apply" else args[0]
    if want not in ("bumper", "trigger"):
        sys.exit(__doc__)
    busy = [g["name"] for g in CFG_GAMES if running(g["process"])]
    if busy:
        sys.exit("close these first (they rewrite or hold their config): " + ", ".join(busy))
    if not dry:
        open(CONF, "w").write(f"# Steam Frame: which left-hand button jumps (bumper = standard, trigger = swapped).\n"
                              f"# Written by frame_jumpcrouch.py; run 'frame_jumpcrouch.py apply' after any binding script.\n"
                              f"jump={want}\n")
    print(("[dry run] " if dry else "") + f"jump on the left {want}, crouch on the left {'bumper' if want == 'trigger' else 'trigger'}")
    for g in CFG_GAMES:
        print(" ", g["name"])
        print("\n".join(cfg_apply(g, want, dry)))
    for g in BINDING_GAMES:
        print(" ", g["name"])
        print("\n".join(binding_apply(g, want, dry)))
    print("Bindings load at each game's next start; if one keeps the old buttons: "
          "systemctl --user restart gamescope-session.target")


if __name__ == "__main__":
    main()
