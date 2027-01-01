# Controls by game: what each mod ships, and what was changed to reach the standard

The standard is in [FRAME-LAYOUT.md](FRAME-LAYOUT.md) (v3: right trigger fire, right bumper secondary, **left trigger crouch, left bumper jump**, A use, B reload, right stick turn and weapons, right stick click recenter, menu pause, view info). This page goes game by game: what the mod ships with, what was changed and where, and what still differs. Each game's own page under [games/](games/) has the full button table.

"Swap" says whether [frame_jumpcrouch.py](scripts/frame-layout/frame_jumpcrouch.py) can move jump and crouch for that game (see FRAME-LAYOUT.md).

## Summary

| Game | On the standard? | Swap | Where the layout lives |
|---|---|---|---|
| Quake (Team Beef PCVR) | Yes (left trigger = run: no crouch in Quake) | Yes* | OpenXR binding `q1pc_frame_binding.json` + `id1/autoexec.cfg` |
| Quake II VR | Yes | Yes* | OpenXR binding `q2vr_frame_binding.json` + source patches |
| Quake III VR | Yes | Yes | OpenXR binding `q3vr_frame_binding.json` + source patch 0003 |
| Doom 3 BFG VR | Yes, since 2026-12-05 | Yes | Legacy binding `d3bfgvr_frame_binding.json` + `vr_openvr.cfg` in the save path |
| GZDoomVR (Doom, Brutal Doom, Heretic, Hexen, Deathkings) | Yes, since 2026-12-05 | Yes | Legacy binding `gzdoomvr_frame_v2_binding.json` + `frame-*.cfg` |
| Counter-Strike VR | Yes | Yes | OpenXR binding `csvr_frame_binding.json` + `cstrike/frame_controls.cfg` |
| Red Faction VR | Yes | Yes | OpenXR binding `rf_frame_binding.json` + patched mod |
| Jedi Academy VR / Jedi Outcast VR | Yes | Yes* | OpenXR binding `jkxr_frame_binding.json` |
| Unreal Revived VR | Yes | Yes* | OpenXR binding `ur_frame_binding.json` + `User.ini` |
| Far Cry VR | Mostly (right bumper = use, not alt-fire) | No | Custom OpenVR binding |
| DUSK HD VR | No, still v1 | No | Action binding + `mappings/default.ini` + plugin |
| Left 4 Dead 2 VR | No, still v1 | No | Action-manifest binding `bindings_frame_controller.json` |
| Portal 2 VR | No, still v1 (shares L4D2's binding) | No | Action-manifest binding |
| F.E.A.R. VR | No: SteamVR's automatic layout | No | none written |
| Aliens versus Predator VR | No: mod defaults | No | none written |
| Return to Castle Wolfenstein VR | No: Team Beef defaults | No | none written |
| Quake VR Unleashed | No: mod's Touch defaults | No | none written |
| Bendy VR | No: mod defaults | No | none written |
| Hollow Knight VR, Circuit Superstars VR, Halo MCC VR, Monster Hunter Rise VR, RE4 VR, DOOM (2016) VR | Flat Xbox layout 1:1 (by rule) | No | per game |
| Titanfall 2 VR (streamed) | The mod's own bindings | No | none written |

\* The trigger action is analog in these games; swapped, it reaches the game from the bumper as a click. Needs a headset check.

## Quake (Team Beef PCVR)

- **Ships with:** Team Beef's Oculus Touch layout (OpenXR, Touch profile, so no bumpers, d-pad or view button): off-hand trigger run, off-hand grip two-hand weapon hold, A jump, B menu back, right grip weapon wheel, right stick snap turn.
- **Changed:** a SteamVR binding (`q1pc_binding.py`) maps the Frame onto the Touch actions: left bumper drives A (jump), the left d-pad up/down quick save/load, view the menu, menu pause. Game side, `id1/autoexec.cfg`: snap turn 45°, quick save on, weapon wheel on, previous/next weapon binds, always run.
- **Still differs:** left trigger is run (Quake has no crouch); right stick click is the laser-sight cycle (the port has no recenter); right bumper and X are unbound (no use key); movement follows the controller, not the head; the right grip keeps the weapon wheel.

## Quake II VR

- **Ships with:** Team Beef's Touch layout. In the port's code the off-hand squeeze is crouch and the off-hand B (Touch Y) is jump; right A crouch, right B jump; the right stick pulled down opened the item wheel.
- **Changed:** binding `q2_binding.py`: left trigger drives the squeeze action (crouch), left bumper drives B (jump), left grip run, d-pad left/right help computer / inventory, view menu. Source patches (`q2_frame_fixes.py`): right stick up/down switches weapons (the item wheel's stick-down branch disabled; items stay on the d-pad).
- **Still differs:** left grip = run, d-pad left/right = help computer / inventory, view = menu, the weapon wheel stays on the right grip.

## Quake III VR

- **Ships with:** the q3vr port's Touch layout, with no bumper, view or d-pad actions.
- **Changed:** source patch 0003 adds Frame actions (bumpers, d-pad, view, X) and zoom; a Frame binding selects them: left trigger crouch, left bumper jump, right trigger fire, right bumper zoom, X / B / Y previous weapon / next weapon / gauntlet, A jump, view scoreboard, d-pad left/right weapons, down use item, up gesture.
- **Still differs:** weapons are on X and B as well as the d-pad (kept: the owner likes them there); right bumper is zoom (Quake III has no alt-fire).

## Doom 3 BFG VR

- **Ships with:** Fully Possessed's OpenVR defaults (`vr_openvr_default.cfg`, legacy input): left trigger jump, left grip crouch, left stick click flashlight, right grip reload, right B main menu, right stick click teleport, right stick snap turn and weapons.
- **Changed:** a legacy binding (`d3_frame_binding.py`) moves the grip actions to the bumpers (grips unused) and puts the legacy left menu button on the left d-pad down. On 2026-12-05 jump and crouch were swapped in the save-path `vr_openvr.cfg` (left trigger `JOY40` = crouch, left bumper `JOY33` = jump), which brought it to the standard.
- **Note:** the game reads and rewrites `~/.doom3bfgvr/Fully Possessed/vr_openvr.cfg`; the button cfg `d3_frame_binding.py` writes in the game folder is shadowed by it (found 2026-12-05), so apart from jump and crouch the buttons are the mod's defaults. Close the game before editing.
- **Still differs:** right bumper reload (legacy grip), right B main menu, left d-pad down PDA, right stick click teleport, left stick click flashlight; X and Y unbound. Not re-checked button by button in play since the shadowing was found.

## GZDoomVR (Doom, Brutal Doom, Heretic, Hexen, Deathkings)

- **Ships with:** the engine's legacy OpenVR input, which sees a simulated Oculus Touch controller. The right grip is a shift key (`vr_alternate_mappings`): the right stick switches weapons only while it is held, and A/B become their `_ALT` keys.
- **Changed:** `gz_frame_v2.py` writes a legacy binding (grips unbound; right stick up/down presses the simulated grip so the engine's own weapon switch works) and `frame-gz.cfg` plus a per-game cfg: right trigger fire, left trigger crouch, left bumper jump, right bumper alt-fire (Heretic/Hexen: use artifact), A use, B use / reload (Brutal Doom) / next artifact (Heretic/Hexen), menu main menu, view automap, left stick click run. Jump and crouch moved from v2 (trigger jump) to v3 on 2026-12-05.
- **Still differs:** right stick click unbound (no recenter command); X, Y and the d-pad unbound (the simulated controller runs out of inputs).

## Counter-Strike VR

- **Ships with:** Team Beef's Quest layout for their CS 1.6 port; the engine had no bumper, view or d-pad actions.
- **Changed:** the engine port adds those actions; `cs_controls.py` writes the binding and `frame_controls.cfg` (exec'd every launch): right trigger fire, right bumper secondary fire, A use, B reload, X buy menu, Y drop, right grip last weapon, right stick turn and weapons, right stick click flashlight, left trigger crouch, left bumper jump, left grip walk, left stick click night vision, view scoreboard, d-pad left spray, right team menu. **Buying (2026-12-05):** d-pad up = `autobuy` (buys down the list in `cstrike/autobuy.txt`: a rifle, ammo, defuser, armour), d-pad down = `rebuy` (last round's gear, `rebuy.txt`). Both only work in a buy zone during buy time. The separate primary/secondary ammo buttons were dropped: autobuy and rebuy buy ammo, and the buy menu (X) still sells it.
- **Still differs:** right stick click is the flashlight (CS has no recenter need).

## Red Faction VR

- **Ships with:** Index and Touch bindings whose actions were scoped to one hand each, so they could not move to other buttons.
- **Changed:** a patched, rebuilt mod with hand-free actions plus a `recenter` and menu action, and a Frame binding: right trigger fire, right bumper alt-fire, A laser sight, B reload, X flashlight, menu pause, right stick snap turn and weapons, right stick click recenter, right grip the mod's alt-fire modifier, left trigger crouch, left bumper jump, left grip use / two-hand grab, left stick click holster.
- **Still differs:** A is the laser sight (use is on the left grip); Y, view and the d-pad are free.

## Jedi Academy VR / Jedi Outcast VR (JKXR)

- **Ships with:** Team Beef's JKXR Touch layout, Force on the left trigger.
- **Changed:** a Frame binding: Force moved to the left grip (with the hand gestures) so the left trigger can crouch; left bumper jump, right bumper alt-fire / saber on-off, A use, B Force wheel, X saber style, Y console / back, right grip weapon wheel, right stick click next item, left stick click use item, view datapad, d-pad up/down quick save/load, left/right Force power.
- **Still differs:** right stick click is next item (JKXR recenters itself).

## Unreal Revived VR

- **Ships with:** Unreal's own pad scheme: the game's per-hand actions become Xbox pad bits, `Joy1`–`Joy12`, then `User.ini` binds.
- **Changed:** a Frame binding and `User.ini`: right trigger fire, right bumper alt-fire, A use item, B next item, X translator, menu pause, right stick turn, right stick click recenter, left trigger crouch, left bumper jump, left stick click / d-pad left previous item, d-pad up/down weapons, view translator.
- **Still differs:** weapons on the d-pad rather than the right stick; right Y, d-pad right and grips unbound (the game has twelve pad buttons).

## Far Cry VR

- **Ships with:** Touch and Index bindings only; SteamVR's Touch-to-Frame remap passes the right-stick zones but none of the buttons.
- **Changed:** a custom binding: right trigger fire, right bumper use, left trigger crouch, left bumper jump, A grenades, B reload, X binoculars, menu pause, left stick click sprint, right stick turn, up next weapon / zoom in, down zoom out, grips (80%) two-hand hold. Vehicles: left trigger leave, A reload, B change seat, X lights.
- **Still differs:** right bumper is use, not alt-fire. Not covered by the swap tool yet (its binding has no separate jump/crouch actions the tool knows).

## DUSK HD VR, Left 4 Dead 2 VR, Portal 2 VR (still v1)

- **DUSK ships with** a virtual Xbox pad fed by the mod's own SteamVR actions. **Changed:** `dusk_frame_controls.py` writes the binding and `mappings/default.ini`; a plugin adds head-oriented movement, pause and view. Current: left trigger alt-fire, left bumper jump, right bumper use, A crouch, B quick melee, X flashlight, Y jump, d-pad quick load/save and weapons.
- **L4D2 VR ships with** Touch and Index action bindings. **Changed:** `l4d2vr_install.py` writes a Frame binding on `/actions/main`: left trigger shove, left bumper jump, right bumper use, A crouch, B reload, X flashlight, Y jump. Portal 2 VR shares it (triggers = blue/orange portals).
- **To reach v3:** left trigger crouch, A use, right bumper the secondary (shove, orange portal, alt-fire). Not done yet.

## F.E.A.R. VR, AvP VR, RTCW VR, Quake VR Unleashed, Bendy VR (not converted)

- **F.E.A.R. VR:** SteamVR's automatic layout; the mod's actions (`fearvr_gameplay`) are per-button, so a Frame binding is a straight mapping job.
- **Max Payne VR and Max Payne 2 VR (1.0.3):** the mods' own scheme, identical in both, read through SteamVR's legacy binding as Quest 2 Touch: right stick up jump and down crouch, A bullet time or shoot-dodge, triggers fire, grips grab. The default legacy binding folds right B/X/Y into one button and d-pad left/up/right into another, and puts the mods' "X" (painkiller, menu, quick save) on d-pad down; a per-app legacy binding could separate them. Not done.
- **Aliens versus Predator VR:** the mod's defaults (native OpenXR build).
- **RTCW VR:** Team Beef's RTCWQuest defaults (right grip weapon wheel); same action-set family as the Quake ports, so the same kind of binding converts it.
- **Quake VR Unleashed:** the mod's Touch defaults: left trigger off-hand attack, bumpers grab, A jump, B/Y weapon cycling.
- **Bendy VR:** the mod's defaults.

## Flat Xbox layout, 1:1 (by rule)

These keep the game's own Xbox layout on the matching Frame buttons, so the game's prompts stay right (A is A, the triggers are LT/RT, the bumpers LB/RB, menu is Start, view is Back):

- **Hollow Knight VR:** through the mod's virtual pad and the FrameVR_HK plugin (A jump, X attack, B cast, Y dream nail, RT dash, LT super dash, RB quick cast, LB quick map, d-pad move/menus).
- **Circuit Superstars VR:** through the FrameVR_CS virtual pad (top-down racer).
- **Halo MCC VR:** each title's own MCC layout; view and d-pad through the frame_quadfix layer.
- **Monster Hunter Rise VR** (streamed): the Frame is a plain Xbox pad through the mhrise_framepad plugin.
- **Resident Evil 4 (2023) VR** (streamed): control type A-1 on top of RE4VR's motion controls.
- **DOOM (2016) VR: KHARVOX** (streamed): flat DOOM's Xbox layout on top of KHARVOX's motion controls.
- **Titanfall 2 VR** (streamed): the mod's own bindings, unchanged.
