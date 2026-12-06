# Counter-Strike VR (Team Beef CSVR)

**Status:** Working. Team Beef's Quest and Pico port built natively for the Frame's ARM64 Linux, talking to SteamVR's OpenXR runtime directly. Controls and the menu cursor confirmed in the headset on 2026-10-23. A memory leak that slowed long sessions was fixed on 2026-11-04. SteamOS 20261201 made every in-game menu crash the game; fixed on 2026-12-04 (menus now show over black instead of over the map).

| | |
|---|---|
| Upstream | [Team-Beef-Studios/CSVR](https://github.com/Team-Beef-Studios/CSVR) (main 2eab9ff), a cs16-client fork with submodules: Team Beef's xash3d-fwgs (the engine, with `engine/vr` for OpenXR on Android GLES), mainui_cpp, ReGameDLL_CS (android branch), YaPB bots, MiniUTL, SDL. GPL-3.0 |
| Game data | Counter-Strike (Steam app 10): `Half-Life/cstrike` and `valve`, hard-linked into the game folder, so it takes no extra space and survives a Steam uninstall |
| Route | Native ARM64 build, OpenXR, desktop OpenGL through zink with a GLX binding; no Proton, no FEX |
| Steam entry | Non-Steam shortcut "Counter-Strike VR" 3307658986, native, red "COUNTER-STRIKE VR" art |
| Set up | 2026-10-23 |

## What it is

Counter-Strike 1.6 on the open-source Xash3D FWGS engine with OpenXR, motion-controlled weapons and offline YaPB bots. Team Beef releases it only for Quest and Pico, but the source is public and its VR layer is the same design that ported cleanly for [Quake](../quake-team-beef/).

## What broke on the Frame

- **Android assumptions in the engine's VR code.** The OpenXR session was set up for OpenGL ES through EGL, the instance was created from an Android start-up hook, and VR forced the mobile `gles3compat` renderer (a failed renderer load opens a blocking warning box).
- **SteamVR has no `XR_KHR_composition_layer_cylinder`.** The menus are drawn on a curved cylinder layer.
- **A latent engine crash.** `CL_FindModelIndex` read `cl.models` one entry past the end of its table. On Android the next value happened to be zero; here it was 2, and the client crashed on load.
- **Toolchain.** GCC 15 needs `-std=gnu17`; the client needed its C++ headers ahead of `cl_util.h`'s `min` and `max` macros; the weapon calibration file lived under `/sdcard`; `gitlab.xiph.org` answered 502 for the libogg, opusfile and vorbis submodules.
- **The Frame has inputs the Touch profile lacks.** The game's OpenXR actions follow the Touch controller, which has no bumpers, view button or d-pad. And SteamVR drops a whole custom binding file that names an action missing from the app's suggested bindings: `Loading 0 bindings`, no input, no menu pointer.
- **A leak inside SteamVR, set off by the engine's stale GL errors.** The renderer leaves `GL_INVALID_OPERATION` in the GL error queue every frame under zink. SteamVR's GL path takes it for its own failure and abandons part of its set-up (`SXR_GL_CHECK: error:0x502 ... glGenTextures` in `xrclient_xash3d.txt`). From then on it leaks Vulkan command buffers in every `xrBeginFrame` and `xrEndFrame`, about 11 MB/s. A 15-minute session reached 11 GB counting swap, and performance fell steadily.
- **No text keyboard inside OpenXR on the Frame.** The multiplayer menu's player-name prompt could not be answered (the Quest build uses Android's keyboard).
- **SteamOS 20261201 (Mesa 27.0.0-devel git-4e819fcaa2, glibc 2.43).** Opening any in-game menu (team select, buy) segfaulted inside zink (`libgallium`, a null read at 0x10) within about ten frames; it looks like a freeze with the last sound looping. A cursor menu switches the engine to its flat menu canvas (`VR_MODE_MONO_SCREEN`) and keeps drawing the world onto it, and that world draw is what crashes: `GL_Bind` from `R_RenderBrushPoly` under `Host_VRClientFrame`. No Mesa setting avoids it (`GALLIUM_THREAD=0`, `mesa_glthread=false`, `ZINK_DEBUG` flushsync, noreorder, nobgc, norp, nopc, noshobj, optimal_keys and gpl, `ZINK_DESCRIPTORS=lazy`, shader cache off). glibc 2.43 also broke the build: its `rsqrt` clashes with Xash's.

## The fix

`cs_port.py` patches the engine idempotently (each patch is skipped when its replacement, or every line of it marked "Steam Frame", is already present):

- **OpenXR:** `XR_KHR_opengl_enable` with `XrGraphicsBindingOpenGLXlibKHR` (GLX display, drawable and context from SDL's X11 window), `apiVersion` 1.0 (SteamVR's version), `xrGetOpenGLGraphicsRequirementsKHR` before the session, the instance created lazily on first use, GL swapchain images; links GL and X11 plus SteamVR's `/opt/steamvr/bin/linuxarm64/libopenxr_loader.so`.
- **Renderer:** VR loads the desktop `gl` renderer (zink). It swaps the window once per eye, so `SDL_GL_SwapWindow` is skipped (`CSVR_DESKTOP_SWAP=1` brings it back). The Android haptics service is stubbed; controller rumble still works.
- **Menu panel:** one flat quad of the arc's width at the arc's distance, shown to both eyes.
- **The crash:** the `CL_FindModelIndex` loop bound.
- **In-game menus (SteamOS 20261201):** while the flat menu canvas is up in a game (`vr_gamemode` 0), `V_RenderView` clears the canvas to black and skips the world. The HUD still draws the menu and the laser pointer still works. Xash's `rsqrt` is renamed `xash_rsqrt` so it no longer clashes with glibc 2.43's.
- **The leak:** `VR_ClearGLErrors()` empties the GL error queue before `xrBeginFrame`, `xrEndFrame` and each swapchain acquire and release. Memory now holds at about 100 MB.
- **Frame inputs:** new boolean actions `bumper_left`, `bumper_right`, `view_button` and `dpad_up/down/left/right` on spare `ovrButton` bits, with `vr_button_bumper_left/right`, `vr_button_view` and `vr_button_dpad_*` console variables; grips press at 80%. Every new action also gets a Touch suggestion, because SteamVR only learns actions from the game's suggestions.

`cs_port_client.py` fixes the client's header order and moves the calibration file to `cstrike/models/vr_weapons.cfg`. `cs_xiph.sh`, `cs_subfix.sh` and `cs_sub2.sh` fetch the pinned submodule commits, the Xiph ones from the `github.com/xiph` mirrors.

Controls: `cs_controls.py` writes a `frame_controller` binding to `game/csvr_frame_binding.json` and selects it per app with `vrcmd --set-settings-string ... frame_controller_CurrentURL_openxr` (SteamVR loads it at the next start, no VR restart). (Until 2026-12 it was written over SteamVR's generated Touch default and locked read-only; the SteamOS 20261201 SteamVR stopped loading that, and the controls went dead. See KNOWN-ISSUES.) It also writes `cstrike/frame_controls.cfg`, which the launcher execs every start. The player name: `cs_name.py` writes `cstrike/frame_name.cfg` at every launch from `cstrike/frame_name.txt` if present, else the Steam persona name, else "Player", so the prompt never appears.

## Exact commands

The scripts live in this repo under `scripts/counter-strike-vr/` and are copied to `~/PCVR/CSVR/` on the headset; the source clone goes to `~/PCVR/CSVR/src` and the playable folder is `~/PCVR/CSVR/game`. The shared helpers are in `~/PCVR/bin/`.

```bash
# shallow clone with submodules (about 380 MB), then the pinned nested submodules and the Xiph mirrors
ssh frame "git clone --depth 1 --recurse-submodules --shallow-submodules https://github.com/Team-Beef-Studios/CSVR.git ~/PCVR/CSVR/src"
ssh frame "bash ~/PCVR/CSVR/cs_subfix.sh; bash ~/PCVR/CSVR/cs_sub2.sh; bash ~/PCVR/CSVR/cs_xiph.sh"

# engine (waf, -std=gnu17, no software renderer, no VGUI) and the client, menu, ReGameDLL and YaPB (CMake/Ninja); about 5 minutes
ssh frame "bash ~/PCVR/CSVR/cs_build_engine.sh && bash ~/PCVR/CSVR/cs_build_game.sh"

# hard-link Steam's Counter-Strike into game/, copy CSVR's VR models and bot configs over the links, add the shortcut
ssh frame "bash ~/PCVR/CSVR/cs_setup.sh"

# Frame binding selected per app (vrcmd), and frame_controls.cfg
ssh frame "python3 ~/PCVR/CSVR/cs_controls.py"

# launch through Steam and summarise the logs; after engine changes that add actions, use cs_rebind.sh instead
ssh frame "bash ~/PCVR/CSVR/cs_launch.sh 40 keep"
ssh frame "bash ~/PCVR/CSVR/cs_rebind.sh"
# controls dead with no engine change (vrserver.txt: "Loading 0 bindings"): the same two passes without the build
ssh frame "bash ~/PCVR/CSVR/cs_rebind.sh nobuild"
```

The shortcut runs `game/csvr-run.sh` (written by the setup, not in this repo): `SDL_VIDEODRIVER=x11`, the Mesa GL caps unset, the loader on `LD_LIBRARY_PATH`, then `./xash3d -game cstrike -ref gl -dll dlls/yapb_arm64.so +exec frame_controls.cfg +exec frame_name.cfg`. YaPB loads as the game DLL and loads `cs_arm64.so`. Log: `game/csvr-last.log`. The launch helper kills the game with `-9` because the engine's warning box ignores SIGTERM; that is the game, never vrserver.

## Controls

On the [standard layout](../../FRAME-LAYOUT.md), using every Frame input.

| Hand | Input | Action |
|---|---|---|
| Right | Trigger | Fire (and menu click) |
| Right | Bumper | Secondary fire |
| Right | A | Use |
| Right | B | Reload |
| Right | X | Buy menu |
| Right | Y | Drop |
| Right | Grip (80%) | Last weapon |
| Right | Stick | Left/right snap turn; up/down weapons |
| Right | Stick click | Flashlight |
| Right | Menu | Menu |
| Left | Trigger | Crouch |
| Left | Bumper | Jump |
| Left | Grip (80%) | Walk (hold) |
| Left | Stick | Move |
| Left | Stick click | Night vision |
| Left | View | Scoreboard |
| Left | D-pad up / down | Autobuy / rebuy (see Buying below) |
| Left | D-pad left / right | Spray / team menu |

Tap the d-pad: the Frame repeats a held d-pad (see [KNOWN-ISSUES.md](../../KNOWN-ISSUES.md)).

**Buying (2026-12-05).** The buy menu (X) works with the pointer, but picking through it each round is slow, so the d-pad does it in one tap: up runs `autobuy`, which buys down the list in `cstrike/autobuy.txt` (as shipped: M4A1 / AK-47 / FAMAS / Galil / P90 / MP5, primary and secondary ammo, defuser, Kevlar and helmet; edit the file to taste, for example add `hegren` and `flash` at the end), and down runs `rebuy`, which buys what you had last round (order in `rebuy.txt`). Both only work in a buy zone during buy time. They replaced the separate primary and secondary ammo buttons; autobuy and rebuy buy ammo, and the buy menu still sells it. Not yet tried in play.

**Crosshair (2026-12-06).** The VR crosshair is the client's custom one (`xhair_*`). Stock it starts with a gap of 4 and spreads when you move, jump or fire. `frame_controls.cfg` now sets `xhair_dynamic_scale 0` and `xhair_dynamic_move 0` (no spread) and `xhair_gap -2` (gap 2). Undo: set them back to 1, 1 and 0, or delete the three lines. Smaller still: `xhair_gap -3`; shorter arms: `xhair_size` (stock 4).

## Status and known issues

- Working with bots offline; controls and the menu cursor confirmed.
- After adding OpenXR actions to the engine, launch once so SteamVR learns them, then select the Frame binding again; `cs_rebind.sh` does the two passes.
- On 2026-11-03 the controls went dead with nothing changed on our side (`Loading 0 bindings`); `cs_rebind.sh nobuild` restored them.
- The player name comes from a file or the Steam persona name; there is no in-headset keyboard.
- 2026-12-04: the in-game menu crash fix was tested headless (team menu held 25 s on de_dust2 and de_piranesi; team picked, buy menu opened, closed and the round played on, 144 Hz, no crash). Not yet checked in the headset. Previous engine: `~/PCVR/CSVR/backup-2026-12-04/libxash.so` (the rebuild also refreshed `xash3d`, `libref_gl.so`, `libmenu.so` and `filesystem_stdio.so` from the same source).

## Undo

```bash
ssh frame "python3 ~/PCVR/bin/steam_shortcuts.py remove 3307658986; rm -rf ~/PCVR/CSVR"
# then remove steam.app.3307658986_* from ~/.config/openvr/config/openxr (chmod 644 first)
```

## Files in this repo

- [cs_port.py](../../scripts/counter-strike-vr/cs_port.py): the engine patches (GPL-3.0 like the engine).
- [cs_port_client.py](../../scripts/counter-strike-vr/cs_port_client.py): the client fixes (GPL-3.0).
- [cs_build_engine.sh](../../scripts/counter-strike-vr/cs_build_engine.sh), [cs_build_game.sh](../../scripts/counter-strike-vr/cs_build_game.sh): the two builds.
- [cs_subfix.sh](../../scripts/counter-strike-vr/cs_subfix.sh), [cs_sub2.sh](../../scripts/counter-strike-vr/cs_sub2.sh), [cs_xiph.sh](../../scripts/counter-strike-vr/cs_xiph.sh): submodule fetching at the pinned commits.
- [cs_setup.sh](../../scripts/counter-strike-vr/cs_setup.sh): the game folder and the shortcut.
- [cs_controls.py](../../scripts/counter-strike-vr/cs_controls.py), [cs_name.py](../../scripts/counter-strike-vr/cs_name.py): the binding, `frame_controls.cfg` and the player name.
- [cs_rebind.sh](../../scripts/counter-strike-vr/cs_rebind.sh), [cs_launch.sh](../../scripts/counter-strike-vr/cs_launch.sh), [cs_state.sh](../../scripts/counter-strike-vr/cs_state.sh): rebind, launch and status helpers.

## Credits

- Team Beef for CSVR; the Xash3D FWGS project, mainui_cpp, ReGameDLL_CS and YaPB it builds on (all GPL-3.0). The patches in the two port scripts modify that code and keep its license.
- Valve for Counter-Strike (game data from Steam, not included), OpenXR through SteamVR, and the Steam Frame.
- This repo holds only patches and scripts. No game data, no source clone, no built binaries.
