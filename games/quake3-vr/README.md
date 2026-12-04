# Quake III VR

**Status:** Working at 144 Hz. Native ARM64 build of q3vr; the lightest of the Quake ports.

| | |
|---|---|
| Upstream | q3vr by RippeR37, https://github.com/RippeR37/q3vr, commit b55e8d7 (v1.0). PC fork of Quake3Quest, ioquake3, OpenXR, OpenGL |
| Game data | Retail `pak0`–`pak8` hard-linked from Steam's Quake III Arena, plus the port's `pakQ3VR` and `pak8a` |
| Route | Native ARM64 build (OpenXR, OpenGL via zink) |
| Steam entry | "Quake III VR" 3668573126, native shortcut, no compat tool, VR flag |
| Set up | 2026-10-21; HUD, online and Frame-controls patches 2026-11-28/29 |

## What it is

RippeR37's PC fork of Quake3Quest, compiled on the headset. It needed a double-buffered window and a shim around its vcpkg dependency, and nothing else.

## What broke on the Frame

- **Proton/FEX and wineopenxr.** Like the other Quake ports, OpenGL plus OpenXR cannot be bridged by wineopenxr (`wine_xrCreateSession Unhandled graphics binding type: 1000023000`).
- **Build system.** The project wants OpenXR from vcpkg. The system `libopenxr_loader.a` is LTO-only and unusable, and the bundled SDL binary is x86.
- **OpenGL/zink: single-buffered window.** zink/GLX under gamescope offers no single-buffered fbconfig, so the window request failed with `GLXBadFBConfig`.
- **OpenGL/zink: context version.** q3vr creates a GL 4.6 core context. Steam's game session sets `MESA_GL_VERSION_OVERRIDE=4.3`, which makes core-context creation fail with `GLXBadFBConfig`.
- **Toolchain (GCC 15).** Needs `-std=gnu17`.
- **No HUD, no reticle, invisible postgame menu (found 2026-11-28).** Health, armor and ammo never appeared in any HUD mode, and the single-player Next/Replay buttons after a match were invisible (only their hover sounds played). Every renderergl2 shader is multiview (`layout(num_views=2)`), and Mesa rejects drawing one into a single-view framebuffer: `MESA_DEBUG=1` shows `GL_INVALID_OPERATION in glDrawElements` for each HUD element. The floating HUD buffer and the screen-overlay quad layer are both single-view, so everything drawn into them was discarded. Desktop NVIDIA and AMD drivers tolerate this, which is why it works on PC.
- **Online: stuck at "Awaiting gamestate" after a map download (found 2026-11-29).** Joining a server and downloading its map works. But when the server rotates to a map you lack, the client downloads it and then never loads it. Stock ioquake3 behaviour: the server's `map_restart` at the end of warmup lands mid-download, and from then on the server ignores the client's `donedl` as outdated (`ignoring pre map_restart / outdated client message`). The VR servers' large custom maps (`focal_p132.pk3`, 8 MB) outlast the warmup. A manual reconnect always worked.
- **Touch-only controls.** q3vr knows only Touch-shaped controllers, so the Frame's bumpers, d-pad, View button and right-hand X/Y did nothing. Stock `+zoom` only changes `cg_fov`, which the VR projection ignores.
- **Truncated `pakQ3VR.pk3`.** The first install copied the archive while the build's `pakQ3VR` target was still writing it (225 KB of 1 MB, no zip directory). The engine skips it without a warning, which loses the HUD shader, the off-hand model and the menu art.

## The fix

- `q3_build.sh` skips vcpkg with an empty toolchain file and a hand-written `cmake-shim/OpenXR/OpenXRConfig.cmake` that points `OpenXR::openxr_loader` at `/opt/steamvr/bin/linuxarm64/libopenxr_loader.so` and `OpenXR::headers` at `/usr/include`. System SDL2 (`-DUSE_INTERNAL_SDL=OFF`), `-std=gnu17 -Wno-error`.
- `q3_fixgl.sh` changes `code/sdl/sdl_glimp.c` to request a double-buffered window (`SDL_GL_DOUBLEBUFFER 1`). VR frames go to OpenXR swapchains; the window is only a mirror. It also adds `+set r_ext_multisample 0` to the run script.
- `q3vr-run.sh` sets `SDL_VIDEODRIVER=x11` and unsets `MESA_GL_VERSION_OVERRIDE` and `MESA_GLSL_VERSION_OVERRIDE` so zink's 4.6 context is available.
- `q3_patch.sh` applies every patch in `scripts/quake3-vr/patches/` in order, rebuilds, installs `q3vr`, and copies `pakQ3VR.pk3` only after `unzip -tq` passes:
  - [0001](../../scripts/quake3-vr/patches/0001-frame-multiview-hud-overlay.patch): the HUD and the screen overlay render into 2-layer array textures attached as 2 views. The HUD sprite samples a texture view of layer 0, and the overlay's layer 0 is copied into the OpenXR quad swapchain image before release. Verified with frame dumps (both HUD modes show health, ammo and score) and in the headset.
  - [0002](../../scripts/quake3-vr/patches/0002-reconnect-after-download-map-restart.patch): if no gamestate arrives 5 s after a finished download, the client reconnects; the map is already on disk, so it goes straight in. Reproduced and verified against a local stock-ioq3 dedicated server (map change to `focal_p132`, `map_restart` mid-download). A normal mid-session download still goes straight in with no reconnect.
  - [0003](../../scripts/quake3-vr/patches/0003-frame-controller-inputs-and-zoom.patch): OpenXR actions for both bumpers, the four d-pad directions, View, and the right-hand X/Y, each on its own `vr_button_map_<slot>` cvar (`LBUMPER`, `RBUMPER`, `DPAD_UP`, `DPAD_DOWN`, `DPAD_LEFT`, `DPAD_RIGHT`, `VIEW`, `FRAME_X`, `FRAME_Y`). `+zoom` holds the port's VR scope view (up to 2.5x) for any weapon.
- `q3_controls.py` writes the `frame_controller` binding to `~/PCVR/Q3VR-game/q3vr_frame_binding.json` and selects it for the app with `vrcmd --set-settings-string` (`frame_controller_CurrentURL_openxr` and the `_250820_` key). SteamVR loads it at the next start ("attempting to load current setting config from file"), with no VR restart. It also sets the button slots in `q3config.cfg` (backup `q3config.cfg.bak-frame-controls`). SteamVR has to see the new actions once first: start the game once after installing the patched engine, then run the script. (Until 2026-12 the script locked a binding over SteamVR's generated default; the SteamOS 20261201 SteamVR stopped loading that, and the controls went dead. See KNOWN-ISSUES.)

## Exact commands

The scripts live in this repo under `scripts/quake3-vr/` and are copied to `~/PCVR/Q3VR/` on the headset (the run script to `~/PCVR/Q3VR-game/`).

```bash
ssh frame "mkdir -p ~/PCVR/Q3VR && git clone --depth 1 https://github.com/RippeR37/q3vr.git ~/PCVR/Q3VR/src"
ssh frame "bash ~/PCVR/Q3VR/q3_build.sh"      # cmake/ninja, vcpkg shimmed, system SDL2, gnu17
ssh frame "bash ~/PCVR/Q3VR/q3_fixgl.sh"      # double-buffered window, rebuild, copy q3vr into the game folder
ssh frame "bash ~/PCVR/Q3VR/q3_patch.sh"      # patches 0001-0003 (copy patches/ alongside), rebuild, install
# controls: let SteamVR learn the new actions, then write the Frame binding and button slots (game closed)
ssh frame 'F=~/.config/openvr/config/openxr/steam.app.3668573126_oculus_touch_0_binding.json; [ -f $F ] && mv $F $F.orig'
#   ...start Quake III VR once from the library, quit...
ssh frame "python3 ~/PCVR/Q3VR/q3_controls.py"
```

`~/PCVR/Q3VR-game` holds `q3vr`, the game `.so` files, the port's `pakQ3VR` and `pak8a`, and the retail `pak0`–`pak8` hard-linked from Steam's Quake 3 Arena (the bundled demo `pak0` was set aside).

```bash
ssh frame 'python3 ~/PCVR/bin/steam_shortcuts.py add "Quake III VR" /home/steamos/PCVR/Q3VR-game/q3vr-run.sh /home/steamos/PCVR/Q3VR-game'
```

The wrapper runs `./q3vr +set fs_basepath "$PWD" +set fs_homepath "$PWD/home" +set r_ext_multisample 0`, log `~/PCVR/Q3VR-game/q3vr-last.log`. A working launch reaches an OpenXR session at 1728x1728 per eye.

**144 Hz.** The wrapper also preloads [`no_trace_marker.so`](../../scripts/common/no_trace_marker.c), which stops SteamOS's development Mesa from writing a trace marker around every GL draw. SteamVR runs an app without a per-app `preferredRefreshRate` at 72 Hz, so Quake III gets its own:

```bash
ssh frame "/opt/steamvr/bin/linuxarm64/vrcmd --set-settings-float steam.app.3668573126.preferredRefreshRate 144"
```

Measured on q3dm17 with SteamVR's per-app stats:

| | CPU | GPU | Reprojected |
|---|---|---|---|
| 72 Hz | 5.7 ms | 6.2 ms | 2% |
| 72 Hz + trace-marker fix | 3.8 ms | 5.3 ms | 2% |
| 120 Hz + fix | 3.4 ms | 5.4 ms | 2% |
| 144 Hz + fix | 3.3 ms | 5.4 ms | 4-6%, mostly during load |

The 144 Hz budget is 6.9 ms. The first run right after switching from 72 Hz once measured 8.8 / 9.2 ms (GPU still ramping); two repeats were clean.

## Controls

Every Frame input is used (user's layout, 2026-11-29). Change any of them with `seta vr_button_map_<slot> "<command>"` in `home/baseq3/q3config.cfg` while the game is closed.

| Frame input | Slot | Action |
|---|---|---|
| Right trigger | `PRIMARYTRIGGER` | Fire (`+attack`) |
| Right bumper | `RBUMPER` | Zoom, hold (`+zoom`: VR scope view, any weapon) |
| Right A | `A` | Jump (duplicate) |
| Right X / B | `FRAME_X` / `B` | Previous / next weapon (thumb stays on the move stick) |
| Right Y | `FRAME_Y` | Gauntlet (`weapon 1`) |
| Right stick | `RTHUMB*` | Snap turn left/right, flick back = U-turn |
| Right grip | `PRIMARYGRIP` | Weapon wheel (q3vr) |
| Menu | | Pause menu |
| Left trigger | `SECONDARYTRIGGER` | Crouch (`+movedown`) |
| Left bumper | `LBUMPER` | Jump (`+moveup`) |
| Left d-pad left / right | `DPAD_LEFT` / `DPAD_RIGHT` | Previous / next weapon (duplicates of X / B) |
| Left d-pad down / up | `DPAD_DOWN` / `DPAD_UP` | Use item (`+button2`) / gesture (`+button3`) |
| View | `VIEW` | Scoreboard, hold (`+scores`) |
| Left stick | | Move |
| Left grip | `SECONDARYGRIP` | Two-hand stabilise (q3vr; also needed for the railgun scope) |

Grips use q3vr's own 50% threshold rather than the standard's 80%, because they carry q3vr's hold actions (wheel, stabilise). The d-pad is used for tap actions only: the Frame reports a held d-pad click as pulses.

## Status and known issues

- Working in VR at 1728x1728 per eye, 144 Hz (confirmed in the headset 2026-11-29).
- HUD and postgame menu fixed by patch 0001 (HUD confirmed in the headset).
- Online map rotation fixed by patch 0002 (verified on a local test server; not yet on the live servers).
- Frame controls by patch 0003 and `q3_controls.py`, confirmed in the headset 2026-11-29 (user moved the weapon keys to right X/B/Y so the thumb stays on the move stick).
- Still rejected by Mesa for the same multiview reason, and left alone because they are graphics settings: the four sun-shadow cascade passes (`r_sunShadows`) and one post-process pass. There is also a per-frame `glBlitFramebuffer(depth attachment format mismatch)`.

## Undo

```bash
ssh frame "python3 ~/PCVR/bin/steam_shortcuts.py remove 3668573126; rm -rf ~/PCVR/Q3VR ~/PCVR/Q3VR-game"
```

## Files in this repo

- [q3_build.sh](../../scripts/quake3-vr/q3_build.sh): cmake/ninja build with the vcpkg shim pointing at SteamVR's loader.
- [q3_fixgl.sh](../../scripts/quake3-vr/q3_fixgl.sh): the double-buffered window change, rebuild and install into the game folder.
- [q3_patch.sh](../../scripts/quake3-vr/q3_patch.sh) and [patches/](../../scripts/quake3-vr/patches/): the HUD/overlay, online-reconnect and Frame-controls engine patches.
- [q3_controls.py](../../scripts/quake3-vr/q3_controls.py): the Frame binding and the button layout.
- [q3vr-run.sh](../../scripts/quake3-vr/q3vr-run.sh): the Steam launch wrapper.
- [steam_shortcuts.py](../../scripts/common/steam_shortcuts.py): shared shortcut helper.

## Credits

- q3vr by RippeR37; Quake3Quest by Team Beef; ioquake3.
- Valve for OpenVR, SteamVR and the OpenXR runtime on the Frame.
- This repo holds only patches and scripts. No game data or binaries.
