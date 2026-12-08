# Steam Frame standard controller layout (v3, 2026-12-05)

The base layout for every PC VR mod on the Frame. Each game maps its own actions onto these slots, and a game only deviates where it has to. What every game ships with, and what was changed to reach this layout, is in [CONTROLS-BY-GAME.md](CONTROLS-BY-GAME.md).

v3 is the layout the Quake ports (Quake, Quake II, Quake III) were tuned to in play: **crouch on the left trigger, jump on the left bumper**. The Doom games (GZDoomVR and Doom 3 BFG VR) were moved to it on 2026-12-05. If you would rather jump on the trigger, one command swaps jump and crouch in every covered game: see [Swapping jump and crouch](#swapping-jump-and-crouch).

## The Frame controllers

The Frame has every input an Xbox pad has, split across two hands. Names below are the Frame's own; nothing here assumes Quest or Index controllers.

- **Right hand:** trigger, bumper, grip, thumbstick (with click), A, B, X, Y, menu button.
- **Left hand:** trigger, bumper, grip, thumbstick (with click), d-pad (up, down, left, right), view button.

## Core slots (the same in every game)

| Input | Slot | What goes there | Why |
|---|---|---|---|
| Right trigger | Primary | Fire, attack, swing; select in menus | The dominant finger on the dominant hand |
| Right bumper | Secondary | Alt-fire, aim down sights, zoom, shove, the second portal | Fire and alt-fire on the same hand |
| Left trigger | Crouch | Crouch (hold); run in games with no crouch (Quake) | Held for seconds at a time, so it goes on the trigger, which is comfortable to hold |
| Left bumper | Jump | Jump | A quick tap, which a bumper does well |
| Right A | Interact | Use, open, pick up, defuse; select in menus | The thumb's resting button |
| Right B | Reload | Reload; back in menus. Games with no reload put their next most-used action here | |
| Right X | Utility | Flashlight, grenade, quick melee, binoculars, buy menu | |
| Right Y | Flex | One game-specific action (drop, console, gauntlet) | |
| Left stick | Move | Moves where your head points wherever the mod allows it | |
| Left stick click | Sprint | Sprint or walk toggle | |
| Right stick left / right | Turn | Snap turn (30–45°, with hysteresis so it doesn't fire twice), or smooth turn if the mod only does smooth | |
| Right stick up / down (pushed past 75%) | Weapons | Previous / next weapon | Past 75% so turning doesn't switch weapons |
| Right stick click | Recenter | Recenter the view | |
| Menu (right) | Pause | Pause, main menu (Escape) | |
| View (left) | Info | Map, scoreboard, inventory, datapad | |

## Flex slots (game-specific)

| Input | Use for |
|---|---|
| Left d-pad up / down | Quick save / quick load, or two tap actions (Counter-Strike: autobuy / rebuy) |
| Left d-pad left / right | Inventory or item cycling, help computer, team menu, spray |
| Left grip (80% squeeze) | A hold action: walk, run, use Force, two-hand weapon hold |
| Right grip (80% squeeze) | Weapon wheel, last weapon, or a physical grab where the game has one |
| Right Y | A fifth game-specific action |

## Rules

- **Grips never carry core actions.** Holding the controller presses them. Where a game uses a grip it needs an 80% squeeze to press and lets go below 70% (SteamVR's stock Frame layout uses 10%).
- **Stick deadzones:** 10% for move and turn, 75% when a stick direction acts as a button.
- **Menus:** the right trigger or A selects, B goes back, the left stick or d-pad navigates.
- **Pause is always the menu button.** No hidden gestures; patch the mod or add a plugin if it lacks one.
- **Recenter is always the right stick click.** If a mod insists on a combo (both sticks), the combo keeps working too.
- **Head-oriented movement** wherever we control it.
- **The left d-pad is for taps only.** The Frame driver reports a held d-pad click as ~150 ms pulses that stop after about a second, and its touch sensor is shared by all four directions. A held action there needs a plugin that latches on the touch (Hollow Knight VR).
- **Games with a flat Xbox layout** (Halo MCC, Hollow Knight, Circuit Superstars, Monster Hunter Rise, the streamed RE4 and DOOM 2016) keep that layout 1:1 on the Frame's buttons instead of this one: the Frame has every Xbox input, so the game's own button prompts stay right.

## Swapping jump and crouch

One setting decides which left-hand button jumps. The tool knows where each game keeps its jump and crouch and puts each on the side the setting asks for.

```bash
ssh frame "python3 ~/PCVR/bin/frame_jumpcrouch.py"            # show the setting and every game's state
ssh frame "python3 ~/PCVR/bin/frame_jumpcrouch.py trigger"    # jump on the left trigger, crouch on the left bumper
ssh frame "python3 ~/PCVR/bin/frame_jumpcrouch.py bumper"     # back to the standard
ssh frame "python3 ~/PCVR/bin/frame_jumpcrouch.py apply"      # re-apply the saved setting after a per-game binding script
```

Script: [scripts/frame-layout/frame_jumpcrouch.py](scripts/frame-layout/frame_jumpcrouch.py). The setting is stored in `~/PCVR/frame-layout.conf` (`jump=bumper` or `jump=trigger`). Every run is idempotent, and before its first write to a file the tool keeps `<file>.bak-jumpcrouch`. Close the games first: Doom 3 rewrites its config on exit, and the tool refuses to run while Counter-Strike, GZDoom or Doom 3 is open. A changed binding is read when the game next starts; if one keeps the old buttons, restart the VR session (`systemctl --user restart gamescope-session.target`).

| Game | Where the swap happens |
|---|---|
| Counter-Strike VR | `cstrike/frame_controls.cfg` (`vr_button_trigger_left`, `vr_button_bumper_left`) |
| GZDoomVR: Doom, Brutal Doom, Heretic, Hexen, Deathkings | `frame-gz.cfg` (`bind LTrigger`, `bind LShoulder`) |
| Doom 3 BFG VR | `~/.doom3bfgvr/Fully Possessed/vr_openvr.cfg` (`JOY40` left trigger, `JOY33` left bumper) |
| Red Faction VR | the OpenXR binding (`jump`, `crouch` actions) |
| Quake (Team Beef PCVR) | the OpenXR binding (`akey` jump, `trigger` run) |
| Quake II VR | the OpenXR binding (`b_click` jump, `squeeze` crouch) |
| Quake III VR | the OpenXR binding (`frame_bumper_left` jump, `index_left` crouch) |
| Jedi Academy VR, Jedi Outcast VR | the OpenXR binding (`frame_bumper` jump, `trigger` crouch) |
| Unreal Revived VR | the OpenXR binding (`squeeze_click` jump, `trigger` crouch) |

The swap was tested as a file round trip (swap, swap back, files identical in meaning), not yet in play. One part needs a headset check before relying on it: Quake, Quake II, Jedi and Unreal read the trigger as an analog value, so swapped, that action reaches the game from the bumper as a plain click, which SteamVR has to accept.

Not covered: games not yet on this layout (DUSK HD VR, Left 4 Dead 2 VR, Portal 2 VR, Far Cry VR, and the ones still on the mod's defaults), and the flat-Xbox games, which keep their own layout. [CONTROLS-BY-GAME.md](CONTROLS-BY-GAME.md) lists each.

## History

- **v3 (2026-12-05):** crouch back on the left trigger and jump on the left bumper, the Quake ports' layout, which the owner preferred over v2 after playing both. Doom 3 BFG VR and GZDoomVR moved to it; the jump/crouch swap tool added.
- **v2 (2026-12-05, same day):** jump on the left trigger and crouch on the left bumper, modelled on Doom 3 BFG VR; alt-fire moved from the left trigger to the right bumper, use from the right bumper to A. Only GZDoomVR was moved to it.
- **v1 (2026-10-21):** left trigger alt-fire, left bumper jump, right bumper use, A crouch. DUSK, Left 4 Dead 2 and Portal 2 are still on it.
