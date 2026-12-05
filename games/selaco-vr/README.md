# Selaco VR

**Status:** Removed. The native ARM64 OpenVR build worked (confirmed in the headset 2026-10-22), and on 2026-11-29 it got 3D weapons, a usable HUD and the missing actions. But the same evening Selaco itself aborted three times and hard-crashed once, so it was judged not worth keeping and removed from the headset on 2026-11-29. Everything below is kept so it can be picked back up; [Picking it back up](#picking-it-back-up) has the state it was in.

| | |
|---|---|
| Upstream | SelacoVR by emawind84, https://github.com/emawind84/SelacoVR (commit 6e8f7e0, "selacovr2.0"), GZDoom/QuestZDoom-based, OpenVR + OpenGL, GPL-3. Plus ZMusic 1.1.12 and the OpenVR SDK |
| Game data | Selaco (Steam 1592280) on its `v0.89-bf` beta branch. `Selaco.ipk3` is hard-linked into the game folder. The mod is built for that version; the public branch is newer |
| Route | Native ARM64 build (OpenVR, OpenGL via zink). No container, FEX or Proton |
| Steam entry | Non-Steam shortcut "Selaco VR" 3063768737, native (no compat tool), VR flag, red "SELACO VR" art. Runs `~/PCVR/SelacoVR/game/selacovr-run.sh`. Removed 2026-11-29 |
| Set up | 2026-10-22 |

## What it is

SelacoVR is emawind84's VR port of Selaco, built on the QuestZDoom lineage of GZDoom. It talks to SteamVR through OpenVR and renders with OpenGL. Upstream ships it as a Windows 64-bit zip. On the Frame it is compiled from source on the headset itself and runs as a native OpenVR scene application against SteamVR's ARM64 `libopenvr_api.so`.

It is the one Doom-engine VR game on the test headset that runs as a native OpenVR app rather than through Proton. Getting there took five port fixes and a legacy-input binding before the Frame controllers worked.

## What broke on the Frame

- **Proton/FEX: the Windows build dies before it draws a frame.** Under Proton Experimental (ARM64) the engine starts, finds the ipk3 and the mods, opens OpenAL, and about four seconds in throws a C++ exception that ends in `STATUS_NONCONTINUABLE_EXCEPTION`. It happens with `+vr_mode 0` just as much as in VR, so it is the engine under FEX, not the headset. There is no crash dialog and `-stdout` prints nothing through Wine; `WINEDEBUG=+seh,+process` in a Proton log was the only way to see it. The Windows build is parked in `game/windows-build/`.
- **Toolchain (GCC 15, C23 default):** ZWidget uses `uint32_t` without `<cstdint>`; `thirdparty/math/sqrt.c` calls `sqrt()` without `<math.h>`; the lemon and re2c build tools are K&R-era C that C23 rejects.
- **The game/mod itself, input device on POSIX:** the OpenVR joystick lives in `win32/i_openVR.cpp` and plugs into the Win32 `JoyDevices[]` table, so the SDL build had no VR controller input at all.
- **OpenVR C API struct packing:** the port uses OpenVR's C API, and `openvr_capi.h` leaves `VRControllerState_t` at default packing while the Linux runtime fills it 4-byte packed. Every button and axis decoded as zero until the header packed it like the C++ header does.
- **Two VR_Init calls per process:** `SetupOverlay()` called `VR_Init` a second time as an Overlay app. The Linux runtime logged "called VR_Init 2 times", shut the client down, and the next call segfaulted inside `vrclient.so`.
- **SteamVR input, Frame driver quirks:** the Frame driver reports no `Prop_AxisNType`, so the port never found a joystick axis. Poses and controllers were not polled on the title map (Selaco's main menu is a TITLEMAP), so menus were dead until a game started. The menu overlay alternated between eyes, and the 3D scene behind the PDA made it judder.
- **SteamVR input, legacy ids:** SteamVR's simulated Oculus Touch profile (which the stock legacy binding uses) silently drops the axis3/axis4 press ids. The stock legacy layout also folds B, X, Y into one id and both bumpers into the trigger id, which is why the mod's default controls felt half-connected.
- **The mod's VR defaults never applied:** the mod's VR defaults live in a `CVARINFO.vrdefaults` lump this engine build never reads, so Selaco's screen-space effects (dash, dirt, steam, armor overlays, vignette, film grain, momentum HUD) stayed on and painted a translucent box on the HUD plane.

## The fix

`selaco_port.py` is an idempotent patch set, re-applied by `selaco_build.sh` (it restores the files it rewrites from git first):

- **GCC 15 / C23:** `<cstdint>` in ZWidget, `<math.h>` in `thirdparty/math/sqrt.c`, and `-std=gnu89` for the lemon and re2c build tools.
- **CMake:** `win32/i_openVR.cpp` is built on the SDL side and removed from the Win32 list (otherwise `OTHER_SYSTEM_SOURCES` marks it `HEADER_FILE_ONLY`). The SDK's `linuxarm64` directory is picked for aarch64.
- **Input device on POSIX:** `i_openVR.cpp` gets a small `FJoystickCollection` shim, and `posix/sdl/i_joystick.cpp` polls it through `I_OpenVRGetDevices` / `I_OpenVRAddAxes`.
- **Struct packing:** `openvr_capi.h` packs `VRControllerState_t` at 4 bytes on Linux and macOS.
- **One VR_Init per process:** the second `VR_Init(Overlay)` in `SetupOverlay()` is removed. The overlay interface is reachable from the Scene init.
- **Frame quirks in `gl_openvr.cpp`:** the stick (axis 0) is assumed when no joystick axis type is reported; poses and controllers are polled on the title map too; the menu overlay takes the left eye's image only; spare legacy ids (axis2/3/4 press) become `Joy11` to `Joy16` in `joy_mode 1`; a `vr_recenter` console command replaces a TODO; a `vr_debug_buttons` cvar prints the raw button masks when they change.

The build links system SDL2 and OpenAL, a locally built ZMusic 1.1.12 (`zmusic_build.sh`), and OpenVR dynamically (`-DENABLE_OPENVR=ON -DDYN_OPENVR=ON`), with `HAVE_VULKAN` left on.

`frame.cfg` (written by `selaco_binding.py`, exec'd by the launcher on every start) does more work than usual:

- applies the mod's `CVARINFO.vrdefaults` values by hand (the overlays, vignette, film grain, momentum HUD, bloom and lens effects off);
- `use_mode 2` (use by hand aim or view; the mod's hands-only default makes doors miss when the hand is off the panel);
- `vr_overlayscreen 2` (menus and title on a head-locked SteamVR overlay; the default 1 parks it in raw tracking space out of view on the Frame, 0 draws menus in-world);
- pins Selaco's Steam Deck "Quality" preset (`GFXPresetDeckHigh`). `r_thingLOD 1400` keeps the voxel characters; the first-run "Performance" prompt would set 700 and turn them into sprites;
- `vr_joy_mode 1`, `vr_secondary_button_mappings false`, `vr_snapTurn 45`, `vr_two_handed_weapons true`, and all the key binds.

## Exact commands

The scripts live in this repo under `scripts/selaco-vr/` and are copied to `~/PCVR/SelacoVR/` on the headset. The source clone is `~/PCVR/SelacoVR/src`, ZMusic in `~/PCVR/SelacoVR/zmusic`, the OpenVR SDK in `~/PCVR/SelacoVR/openvr`, and the game folder is `~/PCVR/SelacoVR/game`.

```bash
# ZMusic 1.1.12 for ARM64 (system libsndfile/mpg123, dynamic fluidsynth)
ssh frame "bash ~/PCVR/SelacoVR/zmusic_build.sh"

# patch (selaco_port.py) + CMake/Ninja build
ssh frame "bash ~/PCVR/SelacoVR/selaco_build.sh"

# assemble game/: parks the Windows build, copies Selaco, the pk3s, soundfonts, libzmusic.so,
# SteamVR's /opt/steamvr/bin/linuxarm64/libopenvr_api.so, and writes selacovr-run.sh
ssh frame "bash ~/PCVR/SelacoVR/selaco_native_setup.sh"

# write the legacy binding and frame.cfg, then select the binding for the shortcut's app key
ssh frame "python3 ~/PCVR/SelacoVR/selaco_binding.py"
ssh frame "python3 ~/PCVR/bin/vrsettings_bind.py steam.app.3063768737 legacy ~/PCVR/SelacoVR/game/selaco_frame_binding.json"
# then restart the VR session once (drops whoever is in the headset); later edits to the file reload each launch
ssh frame "systemctl --user restart gamescope-session.target"

# patch, build, copy the binary into game/, relaunch through Steam
ssh frame "bash ~/PCVR/SelacoVR/selaco_cycle.sh"
```

`selacovr-run.sh`, the launcher the shortcut runs, sets `LD_LIBRARY_PATH` to the game folder, `SDL_VIDEODRIVER=x11`, unsets `MESA_GL_VERSION_OVERRIDE` / `MESA_GLSL_VERSION_OVERRIDE`, sources `../env.test` if present, and runs:

```bash
./Selaco +logfile selaco.log +vid_preferbackend 0 +vid_vsync false +vr_mode 10 +vid_fullscreen 0 +vid_defwidth 1400 +vid_defheight 1400 "$@"
```

The OpenGL backend, `vr_mode 10` (OpenVR), a 1400x1400 mirror window, and `+exec frame.cfg`. The game folder holds the `Selaco` binary, `qzdoom.pk3`, `lights.pk3`, `brightmaps.pk3`, soundfonts, `fm_banks`, `libzmusic.so`, `libopenvr_api.so` (the port dlopens `$PROGDIR/libopenvr_api.so`), `Selaco.ipk3` (hard link of the `v0.89-bf` ipk3), and `mods/` with `selaco-vr.pk3` and the laser sight. **Nothing in `mods/` autoloads**: the log on 2026-11-29 showed only `qzdoom.pk3` and `Selaco.ipk3`, so those two had never been loaded. Anything in `mods/` needs `-file` on the command line. Config is `~/.config/selaco-ea/selaco-ea.ini`.

Check it worked:

```bash
ssh frame "grep -a 'Successfully loaded binding' ~/.local/share/Steam/logs/vrserver.txt | tail -1"
ssh frame "grep -a -i 'selaco' ~/.local/share/Steam/logs/vrserver.txt | tail -3"   # VRMsg_Connect from .../game/Selaco (VRApplication_Scene)
ssh frame "touch ~/PCVR/SelacoVR/dev.test"   # next launch logs VRBTN L=... R=... masks to game/selaco.log on every press (stick click = screenshot)
ssh frame "touch ~/PCVR/SelacoVR/gdb.test"   # next launch runs under gdb, batch output in selaco-gdb.log
```

## Controls

Selaco VR uses legacy OpenVR input. The chain is: a legacy binding JSON (`game/selaco_frame_binding.json`) maps each Frame input to one of the eight legacy button ids per hand, the port's `joy_mode 1` code turns ids into gamepad keys (patched so axis2/3/4 press are distinct keys), and `frame.cfg` binds the keys. The binding uses **no** `simulated_controller_type`, because SteamVR's Oculus Touch simulation drops the axis3/axis4 press ids, which is where the menu button, both bumpers and d-pad down had to go. Grips use `click_activate_threshold 0.8` / `click_deactivate_threshold 0.7`.

The layout follows the [standard Frame layout](../../FRAME-LAYOUT.md), confirmed in the headset on 2026-10-22:

| Frame input | Legacy id | Key | Action |
|---|---|---|---|
| Right trigger | right_axis1 | RTrigger | `+attack` (primary fire) |
| Right bumper | right_axis4 | Joy13 | `+altattack` (secondary fire) |
| Right A | right_a | Pad_A | `+use` |
| Right B | right_appmenu | Pad_B | `+reload` |
| Right X | right_axis2 | Joy11 | `Toggle_Flashlight` |
| Right menu | right_axis3 | Joy12 | `menu_main` (pause) |
| Right stick click | right_axis0 | Enter | `vr_recenter` |
| Right stick up/down | (code, 70%) | MWheel | `weapprev` / `weapnext` |
| Right stick left/right | (code) | | snap turn 45° |
| Right grip (80%) | right_grip | LTrigger | `+usereload` (use-or-reload) |
| Right Y | | | unbound (no spare legacy id) |
| Left trigger | left_axis1 | Shift | `+crouch` |
| Left bumper | left_axis4 | Joy16 | `+jump` |
| Left stick click | left_axis0 | Space | `+speed` (sprint) |
| Left grip (80%) | left_grip | | two-handed weapon hold |
| Left d-pad up | left_axis2 | Joy14 | `useGadget` |
| Left d-pad down | left_axis3 | Joy15 | `switchGadget` |
| Left d-pad left | left_a | Pad_X | `useMeds` |
| Left view | left_appmenu | Pad_Y | `codex` (PDA) |
| Left d-pad right | | | unbound |

Deviations from the standard:

- Right bumper is secondary fire and A is use (the user's preference: both fires on the firing hand, primary on the trigger and secondary on the bumper above it).
- Left trigger is crouch, as in the Quake games.
- Right grip (80%) is use-or-reload (`+usereload`), also the user's preference.
- Quick save and quick load were dropped from the controls (they got in the way; the menu has them). Left d-pad up/down are use gadget and switch gadget instead.
- Right Y and left d-pad right are unbound: legacy input has eight ids per hand and the Frame has nine inputs.
- Menus work from the right stick plus A and B in VR. Selaco's UI is mouse-styled, so theater mode also works with the pointer.

## Picking it back up

This is the state on 2026-11-29, just before removal. The whole working setup was archived off the headset before deletion. That covers the built binary, `selacovr-run.sh`, `frame.cfg`, the binding, the pk3s, the ini with its saves, the library art, the SteamVR per-app block and the crash logs. It does not include `Selaco.ipk3`, the source, the build tree or the OpenVR SDK, which come back from Steam and the build scripts above.

### Refresh rate and performance

Measured with `fps_measure.sh` in SE_01b:

| Setting | CPU / GPU frame | Reprojected |
|---|---|---|
| 144 Hz (its old per-app rate) | 22.9 / 24.9 ms | ~84% (about 40 fps) |
| 144 Hz with the GL-flush shim | 22.0 / 23.6 ms | |
| 72 Hz | 23.2 / 17.9 ms | 43% (about 41 fps) |
| 72 Hz, every detail cvar at its lowest | 23.2 / 17.8 ms | 43% |

The game is CPU-bound. Lowering detail changed nothing and was not kept. The detail settings tried were `g_GameDetail 0`, `lightingquality 0`, particles, smoke and water off, sprite shadows off, `r_trashLOD 400`, `r_maxparticles 1000` and `cl_maxdecals 100`. The per-app rate was set to 72 Hz (`preferredRefreshRate` under `steam.app.3063768737`), and Mike found it fine.

### 3D weapons

SelacoVR draws Selaco's 2D weapon sprites. 3D models come from **RS_ModelSwapper**, published on ModDB as "Universal VR Weapons". ModDB lists it as out of date, and its GitHub repo is gone. The file is `RS_ModelSwapper.zip`, 57,118,594 bytes, MD5 `a49516000e915454391374e6901c2921`. Load two of its pk3s, in this order:

- `ModelSwapper-QUEST.pk3` (30,450,859 bytes, MD5 `344d54b51cf9f85e9046802c97c246c7`)
- `ModelSwapper-Selaco-Patch.pk3` (175,679 bytes, MD5 `2961b9170d64a8527f2209dcb0388827`)

By default the mod picks a model for each weapon class by hashing across all its models, so a Warhammer 40k bolter turned up. The Selaco models are pick 0 in each family. Pin them in the `[Selaco.LocalServerInfo.Mod]` section of `selaco-ea.ini`:

```ini
rs_fm_picks=RoaringCricket:pistol:0:0;Rifle:rifle:0:0;Shot_Gun:shotgun:0:0;SMG:smg:0:0;DMR:sniper:0:0;NAILGUN:chaingun:0:0;Rail_Gun:railgun:0:0;PLASMARIFLE:plasma:0:0;GrenadeLauncher:launcher:0:0;
```

The mod's in-game menu is under Options > Mod Options > "Weapon Model Swap Program". The mod draws no HUD of its own.

### HUD

The box floating in front of you is Selaco's own HUD, drawn on SelacoVR's HUD panel. The stock values (`vr_hud_scale 0.25`, `vr_hud_distance 1`, `vr_hud_rotate 10`, `vr_hud_fixed_pitch true`) give a small frame pinned to the horizon. Mike settled on:

```
+vr_hud_scale 0.52 +vr_hud_rotate 6 +vr_hud_fixed_pitch false
```

With these settings the panel also follows the head up and down. Health and ammo sit in its bottom corners. 0.52 is the largest scale that keeps both corners readable through the Frame's lenses; 1.0, 0.8, 0.75 and 0.6 all hid them. With `fixed_pitch false`, a **positive** `vr_hud_rotate` raises the panel and a negative one lowers it. There is no vertical-only scale. The "EARLY ACCESS BUILD" text at the top edge doesn't come from any script, so it was left alone.

### Right grip as a shift key

`vr_secondary_button_mappings true` turns the dominant (right) grip into a shift key. In `joy_mode 1` the keys sent while it is held are fixed in `gl_openvr.cpp`:

- Right hand: grip+A sends `LThumb`, grip+B `Backspace`, grip+stick click `Tab`, grip+trigger `LTrigger`.
- Left hand: grip+d-pad left sends `PgDn`, grip+view `PgUp`, grip+stick click `Home`, grip+trigger `LAlt`.

Bound in `frame.cfg`:

| Hold right grip + | Key | Action |
|---|---|---|
| Right trigger (hold) | LTrigger | `weaponWheel` (pick with the right stick, release to select) |
| A | LThumb | `meleeButton` |
| B | Backspace | `+DashMode` (dash) |
| Right stick click | Tab | `togglemap` (Selaco's own default) |

The wheel went on the trigger because A and the right stick both need the right thumb. This layout has two costs:

- The right grip on its own no longer sends anything. It used to be `+usereload`, but A and B still do use and reload.
- While the grip is held, the engine also blocks the left-hand keys (sprint, crouch, meds, codex) and the right-stick weapon scroll.

Dash was confirmed: the game log shows it firing. Melee, the map on grip+stick click and the wheel on the trigger were not confirmed. Still unassigned: objectives, next/previous ability, last weapon and place marker. The free left-hand shifted keys above can take them.

### Selaco's own script errors, and the fix pk3

Selaco is Early Access, and its ZScript aborted the VM three times in VR:

1. **Death:** `SelacoEnemy.isTargetVisible` (`ACTORS/AI/AI_Controllers/TargetTracker.zsc`) calls `checkSight(target)` without checking for null. After the player died, a soldier still in its Missile state had no target.
2. **Weapon wheel:** `HUD.Tick` (`zscripts/UI/hud/hud.zs`) casts `readyWeapon` to `SelacoWeapon` and reads `Ammo1` from the result. Partway through a wheel switch, that result was null: either no weapon was held, or it wasn't a SelacoWeapon. The log never said which.
3. **Death again:** "Targeted PATH NODE! None" from `BattleSquad.playerSeen`. That check only runs when `developer` is above 1, and the ini had `developer=3` left over from an old debugging session. Above 1, Selaco turns internal checks into fatal aborts, so `frame.cfg` must set `developer 0`.

[selaco_fix_pk3.py](../../scripts/selaco-vr/selaco_fix_pk3.py) builds `SelacoFix-TargetNull.pk3` from `Selaco.ipk3`. The pk3 holds Selaco's copies of the two scripts above, each with a null check added. When the HUD check skips a weapon, it writes `Steam Frame fix: HUD skipped readyWeapon <class>` to `selaco.log`. Because the pk3 loads after the ipk3, its copies replace the originals. The death fix was confirmed in the headset. The HUD fix compiled but was not re-tested before removal. Rebuild the pk3 whenever Selaco updates, or the old copies hide the new scripts.

There was also one hard crash (signal 11; the binary is stripped, so there are no symbols). It happened on the first tick after loading a quicksave made with the weapons mod. The same save loaded fine on the next launch.

### The launch line it ended with

```bash
exec ./Selaco +logfile selaco.log +vid_preferbackend 0 +vid_vsync false +vr_mode 10 +vid_fullscreen 0 \
  +vid_defwidth 1400 +vid_defheight 1400 +exec frame.cfg \
  -file mods/ModelSwapper-QUEST.pk3 mods/ModelSwapper-Selaco-Patch.pk3 mods/SelacoFix-TargetNull.pk3 \
  +vr_hud_scale 0.52 +vr_hud_rotate 6 +vr_hud_fixed_pitch false "$@"
```

`frame.cfg` changes from what `selaco_binding.py` writes:

- added `developer 0`
- `vr_secondary_button_mappings` set to true
- `bind LTrigger "+usereload"` replaced by `bind LTrigger "weaponWheel"`, `bind LThumb "meleeButton"` and `bind Backspace "+DashMode"`

### What to try next time

- Test the weapon wheel on grip+trigger. If it still aborts, the HUD check's log line names the weapon class.
- Watch for the quicksave crash. If it repeats, load the same save without the weapons mod to see whether the mod causes it.
- A newer Selaco or SelacoVR build may have fixed the script errors. The mod is built for `v0.89-bf`.

## Status and known issues

- Removed from the headset on 2026-11-29 (see [Picking it back up](#picking-it-back-up)). Worked in the headset with the layout above.
- The ipk3 is pinned to `v0.89-bf`. Steam's public Selaco was switched back to its default branch afterwards, so the hard link is what keeps the old data.
- Right Y and left d-pad right cannot be bound through legacy input.
- Graphics are pinned to the Deck "Quality" preset by `frame.cfg`; the first-run "Performance" prompt would otherwise turn voxel characters into sprites.
- Markers in `~/PCVR/SelacoVR/`: `dev.test` (button-mask log, stick click = screenshot), `gdb.test` (next launch under gdb), `env.test` (sourced by the launcher).

## Undo (done on 2026-11-29)

```bash
ssh frame "python3 ~/PCVR/bin/steam_shortcuts.py remove 3063768737; rm -rf ~/PCVR/SelacoVR ~/.config/selaco-ea"
# Stop the session (systemctl --user stop gamescope-session.target steamvr.service) and wait until no SteamVR
# process is left, then remove the steam.app.3063768737 section from ~/.config/openvr/config/steamvr.vrsettings.
# SteamVR rewrites the file on shutdown, so an edit made while any part of it is still running comes back.
# The removal also deleted Selaco itself (steamapps/common/Selaco, appmanifest_1592280.acf), the shortcut's
# compatdata/shadercache and grid art, ~/PCVR/art/selaco and ~/.local/share/applications/Selaco.desktop.
```

## Files in this repo

- [selaco_port.py](../../scripts/selaco-vr/selaco_port.py): idempotent Linux/ARM64 patches for the SelacoVR source and the OpenVR C API header.
- [selaco_build.sh](../../scripts/selaco-vr/selaco_build.sh): runs the port script, then CMake/Ninja with OpenVR dynamic, system SDL2/OpenAL and the local ZMusic.
- [zmusic_build.sh](../../scripts/selaco-vr/zmusic_build.sh): builds ZMusic 1.1.12 for ARM64 into `~/PCVR/SelacoVR/zmusic/install`.
- [selaco_native_setup.sh](../../scripts/selaco-vr/selaco_native_setup.sh): assembles the game folder from the build and writes `selacovr-run.sh`.
- [selaco_binding.py](../../scripts/selaco-vr/selaco_binding.py): writes the legacy-input binding `selaco_frame_binding.json` and `frame.cfg`.
- [selaco_fix_pk3.py](../../scripts/selaco-vr/selaco_fix_pk3.py): builds `SelacoFix-TargetNull.pk3`, the two null guards for Selaco's own ZScript.

## Credits

- SelacoVR by emawind84 (QuestZDoom and GZDoom lineage), GPL-3. The patches in `selaco_port.py` modify that code and keep its upstream license.
- Selaco itself (game data from Steam app 1592280, not included).
- ZMusic (the GZDoom music library) and the OpenVR SDK.
- RS_ModelSwapper ("Universal VR Weapons") for the 3D weapon models (not included).
- Valve for OpenVR, SteamVR and the Steam Frame.

This repo holds only patches, scripts and configuration. It contains no game data, no mod binaries and no game binaries. Patched upstream code keeps its upstream license (GPL-3 for SelacoVR).
