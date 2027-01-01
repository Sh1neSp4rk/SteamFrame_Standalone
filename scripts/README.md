# Scripts

Everything here ran on the test headset as the `steamos` user. The shared helpers live in `~/PCVR/bin/` there; each port keeps its scripts beside its source in `~/PCVR/<Port>/` and its launch wrapper in the playable folder `~/PCVR/<Port>-game/`. Paths inside the scripts follow that convention. Copy a folder to the headset with `scp -r scripts/<slug> frame:PCVR/<Port>` and read the game's README under [games/](../games/) first.

Every script starts with a comment or docstring saying what it does. Python scripts that only read untrusted files are run with `python3 -I`. Scripts marked **GPL** or **MPL-2.0** patch or embed fragments of a project under that license and are offered under it; the rest are MIT like the repository.

## common/ (`~/PCVR/bin/`)

| Script | What it does |
|---|---|
| [steam_shortcuts.py](common/steam_shortcuts.py) | Adds, lists, removes and stops non-Steam shortcuts through the Steam client's CEF debug port (127.0.0.1:8080 on the headset), with the VR flag and a "VR Mods" collection; `gameid` converts an appid to the id `steam://rungameid/` wants. Adapted from Frame Control (MIT). |
| [steam_eval.py](common/steam_eval.py) | Runs one JavaScript expression in the Steam client (launch options, compat tools, beta branches, artwork, starting and stopping games). |
| [vr_sweep.sh](common/vr_sweep.sh) | Launches each given VR shortcut headless, waits for it to connect to SteamVR, records which binding loaded and any input errors, then stops it. Run it after a SteamOS, SteamVR or Proton update. |
| [kill_app.sh](common/kill_app.sh) | Stops every process of one Steam app id (matched by `SteamAppId` in the environment, so it never kills the calling shell). |
| [vrsettings_bind.py](common/vrsettings_bind.py) | Selects a SteamVR controller binding for an app by writing `steamvr.vrsettings` (legacy, OpenXR or SteamVR Input). `vrcmd --set-settings-string` does not persist on the Frame. Restart the VR session afterwards. |
| [vrsettings_bind.ps1](common/vrsettings_bind.ps1) | Windows (streaming PC): the same, writing Steam's own `config\steamvr.vrsettings` with SteamVR closed (`-StopSteamVR` closes it). |
| [apply_art.py](common/apply_art.py) | Applies `<id>p.png`, `<id>.png`, `<id>_hero.png`, `<id>_logo.png` as a game's library art without restarting Steam. |
| [art_inventory.py](common/art_inventory.py) | Lists shortcuts and Steam apps with launch options, and which library art is cached for each. |
| [make_vrart.ps1](common/make_vrart.ps1) | Windows PowerShell: builds red-labelled "GAME VR" library art (capsule, header, hero, logo) from Steam's cached art, for the VR entries. |
| [make_portrait.ps1](common/make_portrait.ps1) | Windows PowerShell: composes a 600x900 portrait from Steam's cached hero and header for games whose cache has no portrait capsule. |
| [flatvr-launch.sh](common/flatvr-launch.sh) | Launch-option wrapper that runs a modded Steam game flat unless `-frame-vr` is on the command line, so one install gets a flat library entry and a "Game VR" shortcut. Per-game cases set the mod's overrides; the `farcry` case also starts hudbridge. |
| [flatvr_setup.sh](common/flatvr_setup.sh) | Applies that split to DUSK, Left 4 Dead 2, Portal 2 and Bendy. |
| [vr_audit2.py](common/vr_audit2.py) | Audits every VR shortcut for how it depends on a Steam game install: path reference, symlink, hard link, or the game's Proton prefix (which Steam deletes on uninstall). |

## frame-layout/ (`~/PCVR/bin/`)

| Script | What it does |
|---|---|
| [frame_jumpcrouch.py](frame-layout/frame_jumpcrouch.py) | One switch for jump and crouch on the left hand across every covered game ([FRAME-LAYOUT.md](../FRAME-LAYOUT.md#swapping-jump-and-crouch)): `bumper` (standard), `trigger` (swapped), `apply` (re-apply after a binding script), no argument for each game's state. Edits game cfgs or OpenXR bindings in place, idempotent, keeps `.bak-jumpcrouch`. |

The OpenXR API layer for Proton games (per-eye quad layers, single interaction profile) lives in [tools/frame-quadfix](../tools/frame-quadfix/); the proxy `openvr_api.dll` and native overlay helper for 32-bit OpenVR games in [tools/far-cry-ovrshim](../tools/far-cry-ovrshim/).

## Per game

### gzdoom-vr ([games/gzdoom-vr](../games/gzdoom-vr/))

| Script | What it does |
|---|---|
| [gz_frame_v2.py](gzdoom-vr/gz_frame_v2.py) | Layout v2 for every GZDoom entry: the legacy binding (grips unbound, right stick up/down presses the simulated grip so the engine switches weapons) and the per-game `frame-*.cfg` binds exec'd from the launch options. |
| [gz_grip.sh](gzdoom-vr/gz_grip.sh) | Writes a copy of SteamVR's stock Frame legacy binding with the grip press raised to 80% (release below 70%) and selects it for the Heretic and Hexen shortcuts. |
| [gzdoomvr_frame_binding.json](gzdoom-vr/gzdoomvr_frame_binding.json) | The resulting legacy binding. |
| [hh_setup.sh](gzdoom-vr/hh_setup.sh) | Copies the DOS WADs from the "Heretic + Hexen" rerelease into the GZDoomVR folder and adds the three shortcuts. |
| [hexw_install.sh](gzdoom-vr/hexw_install.sh) | Adds Ermac's Hexen VR weapons pk3 to both Hexen entries. |
| [hereticw_install.sh](gzdoom-vr/hereticw_install.sh) | Adds KollegeMostrich's Heretic VR weapons pk3 (downloaded by hand from ModDB) to the Heretic VR entry. |
| [make_vrweapons_myhouse.py](gzdoom-vr/make_vrweapons_myhouse.py) | Generates a MODELDEF overlay so MyHouse's renamed weapon classes get the WeaponsForVR 3D models. |

### quake-team-beef ([games/quake-team-beef](../games/quake-team-beef/))

| Script | What it does |
|---|---|
| [q1pc_port.py](quake-team-beef/q1pc_port.py) | **GPL.** Idempotent Linux patches for Quake-PCVR: the Xlib/GLX OpenXR binding in place of Win32, haptic timing in double, the left-hand A action. |
| [q1pc_build.sh](quake-team-beef/q1pc_build.sh) | Builds DarkPlaces in-tree for ARM64 with SDL2 and SteamVR's OpenXR loader linked by path. |
| [q1pc_setup.sh](quake-team-beef/q1pc_setup.sh) | Assembles the game folder: hard-links Steam's Quake paks, then runs the port's own setup.py. |
| [q1pc_binding.py](quake-team-beef/q1pc_binding.py) | Writes the standard Frame layout as a SteamVR OpenXR binding on the port's action names. |
| [q1pc_frame_binding.json](quake-team-beef/q1pc_frame_binding.json) | The resulting binding. |
| [q1pc-run.sh](quake-team-beef/q1pc-run.sh) | Launch wrapper (X11, Mesa override unset, log). |

### quake2-vr ([games/quake2-vr](../games/quake2-vr/))

| Script | What it does |
|---|---|
| [q2_port.py](quake2-vr/q2_port.py) | **GPL.** Idempotent Linux patches for Quake-II-PCVR: Xlib/GLX OpenXR binding, VR bring-up and frame loop in the Unix main, glFinish before swapchain release. |
| [q2_frame_fixes.py](quake2-vr/q2_frame_fixes.py) | **GPL.** Idempotent Frame fixes after q2_port.py: double-wide swapchain, per-eye vertical HUD alignment, MSAA clamp, stick weapon switching, rsqrt rename. |
| [q2_build.sh](quake2-vr/q2_build.sh) | cmake/ninja build with `-Wl,-Bsymbolic` on the modules and SteamVR's loader; runs both patch scripts and finds OpenXR headers. |
| [q2_binding.py](quake2-vr/q2_binding.py) | Writes and selects the Frame layout as a SteamVR OpenXR binding. |
| [q2vr_frame_binding.json](quake2-vr/q2vr_frame_binding.json) | The resulting binding. |
| [q2vr-run.sh](quake2-vr/q2vr-run.sh) | Launch wrapper. |

### quake3-vr ([games/quake3-vr](../games/quake3-vr/))

| Script | What it does |
|---|---|
| [q3_build.sh](quake3-vr/q3_build.sh) | Builds q3vr with cmake/ninja, shimming its vcpkg OpenXR dependency to SteamVR's loader. |
| [q3_fixgl.sh](quake3-vr/q3_fixgl.sh) | **GPL.** Switches the mirror window to double buffering (zink under gamescope has no single-buffered fbconfig) and rebuilds. |
| [q3vr-run.sh](quake3-vr/q3vr-run.sh) | Launch wrapper. |

### quakevr-unleashed ([games/quakevr-unleashed](../games/quakevr-unleashed/))

| Script | What it does |
|---|---|
| [q1_port.py](quakevr-unleashed/q1_port.py) | **GPL.** Routes the SSE/AVX intrinsics through SIMDe on ARM and keeps the AVX target attribute x86-only. |
| [q1_build.sh](quakevr-unleashed/q1_build.sh) | clang build with a pkg-config shim to SteamVR's loader and the repo's OpenXR 1.1.63 headers. |
| [quakevr-run.sh](quakevr-unleashed/quakevr-run.sh) | Launch wrapper setting `QVR_GLSAFE_OFF=2` (no bindless textures) and `QVR_XR_SYNC=2` (glFinish per eye). |

### rtcw-vr ([games/rtcw-vr](../games/rtcw-vr/))

| Script | What it does |
|---|---|
| [rtcw_port.py](rtcw-vr/rtcw_port.py) | **GPL.** Adds Team Beef's Windows-only VR layer to the Makefile client, swaps the Win32 binding for Xlib/GLX, fixes the `inline` game-module symbol. |
| [rtcw_build.sh](rtcw-vr/rtcw_build.sh) | make with system SDL2, bundled codecs, no curl. |
| [rtcw_setup.sh](rtcw-vr/rtcw_setup.sh) | Assembles the game folder from RealRTCW (branch `realrtcw5.0`) and RTCW paks, zips the VR assets pk3. |
| [rtcwxr-run.sh](rtcw-vr/rtcwxr-run.sh) | Launch wrapper with `env.test` and `gdb.test` markers. |

### doom3-bfg-vr ([games/doom3-bfg-vr](../games/doom3-bfg-vr/))

| Script | What it does |
|---|---|
| [d3_patch_arm.py](doom3-bfg-vr/d3_patch_arm.py) | **GPL.** Idempotent ARM64 patches for DOOM-3-BFG-VR: SSE x86-only, `SetSkyboxOverride` skipped, signed char, submit bounds, VR buttons into the polled key list. |
| [d3_build.sh](doom3-bfg-vr/d3_build.sh) | cmake/ninja build against native OpenVR. |
| [d3_setup.sh](doom3-bfg-vr/d3_setup.sh) | Assembles the game folder with links to Steam's base files and the mod's assets. |
| [d3_frame_binding.py](doom3-bfg-vr/d3_frame_binding.py) | Writes the SteamVR legacy binding and the mod's `vr_openvr.cfg`, and selects the binding. |
| [d3bfgvr_frame_binding.json](doom3-bfg-vr/d3bfgvr_frame_binding.json) | The resulting binding. |
| [d3bfgvr-run.sh](doom3-bfg-vr/d3bfgvr-run.sh) | Launch wrapper. |

### selaco-vr ([games/selaco-vr](../games/selaco-vr/))

| Script | What it does |
|---|---|
| [selaco_port.py](selaco-vr/selaco_port.py) | **GPL.** Idempotent Linux/ARM64 patches for SelacoVR: GCC 15 fixes, OpenVR joystick on POSIX, `openvr_capi.h` packing, single `VR_Init`, Frame input quirks, `vr_recenter`. |
| [selaco_build.sh](selaco-vr/selaco_build.sh) | Applies the patches and builds with cmake/ninja (OpenVR dynamic, system SDL2 and OpenAL). |
| [zmusic_build.sh](selaco-vr/zmusic_build.sh) | Builds ZMusic for ARM64. |
| [selaco_native_setup.sh](selaco-vr/selaco_native_setup.sh) | Assembles the game folder and writes the run script. |
| [selaco_binding.py](selaco-vr/selaco_binding.py) | Writes the legacy-input binding and the `frame.cfg` the launcher execs (layout table in its docstring). |

### counter-strike-vr ([games/counter-strike-vr](../games/counter-strike-vr/))

| Script | What it does |
|---|---|
| [cs_port.py](counter-strike-vr/cs_port.py) | **GPL.** Idempotent engine patches for Team Beef's xash3d-fwgs fork: GLX OpenXR binding, desktop GL renderer, menu quad instead of a cylinder, the model-lookup crash, bumper/view/d-pad actions with Touch suggestions. |
| [cs_port_client.py](counter-strike-vr/cs_port_client.py) | **GPL.** Client fixes: header order, calibration file path. |
| [cs_build_engine.sh](counter-strike-vr/cs_build_engine.sh), [cs_build_game.sh](counter-strike-vr/cs_build_game.sh) | waf build of the engine; CMake/Ninja build of the client, menu, ReGameDLL and YaPB. |
| [cs_subfix.sh](counter-strike-vr/cs_subfix.sh), [cs_sub2.sh](counter-strike-vr/cs_sub2.sh), [cs_xiph.sh](counter-strike-vr/cs_xiph.sh) | Fetch the nested submodules at their pinned commits; the Xiph libraries from the GitHub mirrors. |
| [cs_setup.sh](counter-strike-vr/cs_setup.sh) | Hard-links Steam's Counter-Strike into the game folder, copies CSVR's VR assets over the links, adds the shortcut. |
| [cs_controls.py](counter-strike-vr/cs_controls.py), [cs_name.py](counter-strike-vr/cs_name.py) | The Frame binding, selected per app with `vrcmd`, plus `frame_controls.cfg`; the player name file. |
| [cs_rebind.sh](counter-strike-vr/cs_rebind.sh), [cs_launch.sh](counter-strike-vr/cs_launch.sh), [cs_state.sh](counter-strike-vr/cs_state.sh) | Regenerate the default and select the binding after engine changes; launch with a log summary; status. |

### jedi-knight-vr ([games/jedi-knight-vr](../games/jedi-knight-vr/))

| Script | What it does |
|---|---|
| [jk_port.py](jedi-knight-vr/jk_port.py) | **GPL.** Idempotent patches for JKXRL: SteamVR's loader, opaque menu quad, multi-draw indirect off, resolution scale, the Frame actions and the client's layout translation. |
| [jk_clone.sh](jedi-knight-vr/jk_clone.sh), [jk_sdl3.sh](jedi-knight-vr/jk_sdl3.sh), [jk_build.sh](jedi-knight-vr/jk_build.sh) | Shallow clones, SDL 3 into a private prefix, the CMake/Ninja build of both games. |
| [jk_setup.sh](jedi-knight-vr/jk_setup.sh) | The two game folders with hard-linked Steam pk3s, `run.sh` with the per-game tiling default, both shortcuts. |
| [jk_controls.py](jedi-knight-vr/jk_controls.py), [jk_rebind.sh](jedi-knight-vr/jk_rebind.sh) | The Frame bindings for both apps, selected per app with `vrcmd`; regenerate and select after engine changes. |
| [jk_launch.sh](jedi-knight-vr/jk_launch.sh), [jk_trial.sh](jedi-knight-vr/jk_trial.sh), [jk_sweep.sh](jedi-knight-vr/jk_sweep.sh), [jk_bisect.sh](jedi-knight-vr/jk_bisect.sh), [jk_heavy.sh](jedi-knight-vr/jk_heavy.sh), [jk_heavy2.sh](jedi-knight-vr/jk_heavy2.sh), [jk_heavy3.sh](jedi-knight-vr/jk_heavy3.sh) | Launch with a log summary; timed runs, resolution sweep, feature bisect and heavy-scene comparisons from the renderer's GPU timing (headset worn). |

### avp-vr ([games/avp-vr](../games/avp-vr/))

| Script | What it does |
|---|---|
| [avp_build.sh](avp-vr/avp_build.sh) | cmake/ninja build with GCC 15 flags and SteamVR's loader. |
| [avp_lowercase.sh](avp-vr/avp_lowercase.sh) | Lowercase symlinks into the untouched Steam install. |
| [AVPVR-frame-keyboard.patch](avp-vr/AVPVR-frame-keyboard.patch) | **GPL.** Falls back to the controller keyboard when SteamVR closes its own at once. |
| [avpvr-run.sh](avp-vr/avpvr-run.sh) | Launch wrapper. |

### dusk-hd-vr ([games/dusk-hd-vr](../games/dusk-hd-vr/))

| Script | What it does |
|---|---|
| [install.sh](dusk-hd-vr/install.sh) | Installs Dusk_HD_VR into `DLC/DUSK HD` with the framepad stand-ins and the launch wrapper. |
| [duskhdvr-launch.sh](dusk-hd-vr/duskhdvr-launch.sh) | Launch wrapper: HD exe, BepInEx and xinput overrides, uinput pad. |
| [dusk_frame_controls.py](dusk-hd-vr/dusk_frame_controls.py) | Writes the SteamVR binding, the mod's mapping file and the camera scale (control chain documented in its docstring). |
| [FrameVR_DuskHD.cs](dusk-hd-vr/FrameVR_DuskHD.cs) | BepInEx plugin source: head-oriented left stick, real menu buttons, scene probe log. Build with the .NET 4 C# compiler. |

The framepad DLL pair, the uinput pad and the Mono.Cecil stripping tool are described in the game README but their source is not in this repository yet.

### hollow-knight-vr ([games/hollow-knight-vr](../games/hollow-knight-vr/))

| Script | What it does |
|---|---|
| [hk_install.sh](hollow-knight-vr/hk_install.sh) | Copies the mod into the game folder without overwriting, writes the shortcut wrapper, adds the shortcut, launches once. |
| [hkvr-shortcut.sh](hollow-knight-vr/hkvr-shortcut.sh) | Shortcut wrapper: Hollow Knight's prefix, BepInEx and xinput overrides, uinput pad, debug marker. |
| [hk_frame_controls.py](hollow-knight-vr/hk_frame_controls.py) | Writes the SteamVR binding (the game's Xbox layout 1:1, d-pad touch on a spare action) and selects it. |
| [FrameVR_HK.cs](hollow-knight-vr/FrameVR_HK.cs) | BepInEx plugin source: Start/Back on the real buttons, d-pad re-assert and pulse latch, hotkey gesture removed. Build with the .NET Framework C# compiler. |
| [hk_plugin_install.sh](hollow-knight-vr/hk_plugin_install.sh) | Installs the built plugin into `BepInEx/plugins` and relaunches. |
| [hk_launch.sh](hollow-knight-vr/hk_launch.sh) | Launch through Steam with a BepInEx, Player.log and vrserver summary. |

### circuit-superstars-vr ([games/circuit-superstars-vr](../games/circuit-superstars-vr/))

| Script | What it does |
|---|---|
| [csvr-shortcut.sh](circuit-superstars-vr/csvr-shortcut.sh) | Shortcut wrapper: the game's prefix, BepInEx and every-XInput-name overrides, uinput pad, debug marker. |
| [cs_pad.sh](circuit-superstars-vr/cs_pad.sh) | Installs the ViGEm client, the framepad stand-in, the xinput shim, FrameVR_CS.dll and the binding, then relaunches. |
| [cs_xinput14.sh](circuit-superstars-vr/cs_xinput14.sh) | Serves the shim under every XInput name so the game sees one pad in slot 0. |
| [cs_frame_controls.py](circuit-superstars-vr/cs_frame_controls.py) | Writes the SteamVR binding (the game's Xbox layout 1:1) and selects it for both app keys. |
| [FrameVR_CS.cs](circuit-superstars-vr/FrameVR_CS.cs) | BepInEx plugin source: copies the mod's SteamVR actions onto a virtual Xbox pad every frame. Build with the .NET Framework C# compiler. |
| [cs_launch.sh](circuit-superstars-vr/cs_launch.sh) | Launch through Steam with a log summary. |

### far-cry-vr ([games/far-cry-vr](../games/far-cry-vr/))

| Script | What it does |
|---|---|
| [fc_frame_controls.py](far-cry-vr/fc_frame_controls.py) | Writes the Frame binding into the mod's `steamvr` folder, adds the `frame_controller` default to `actions.json`, selects it in `steamvr.vrsettings` (layout in its docstring). |
| [fc_bridgetest.sh](far-cry-vr/fc_bridgetest.sh) | Launches the VR shortcut with a free-memory watchdog and reports the shim and hudbridge. |
| [mod-files.txt](far-cry-vr/mod-files.txt) | The files the mod installer adds to the game folder, for the undo step. |

The proxy `openvr_api.dll` and the hudbridge helper are in [tools/far-cry-ovrshim](../tools/far-cry-ovrshim/).

### unreal-revived-vr ([games/unreal-revived-vr](../games/unreal-revived-vr/))

| Script | What it does |
|---|---|
| [ur_setup.sh](unreal-revived-vr/ur_setup.sh) | Downloads and verifies the installer, adds the shortcut with its own Proton prefix, mirrors Steam's Unreal Gold at `C:\Unreal` for the installer. |
| [urvr-shortcut.sh](unreal-revived-vr/urvr-shortcut.sh) | Shortcut wrapper: own prefix, `d3dcompiler_47` override, deletes `Running.ini`, `mode` hooks for running other commands in the prefix. |
| [ur_launch.sh](unreal-revived-vr/ur_launch.sh) | First run points the shortcut at the exe and copies the x86-64 VC++ runtime; launches with a game, xrclient, vrserver and Proton log summary. |
| [ur_controls.py](unreal-revived-vr/ur_controls.py), [ur_frame_binding.json](unreal-revived-vr/ur_frame_binding.json) | The Frame binding, selected per app with `vrcmd`, the `User.ini` binds and `VRAimMode=1`. |

### red-faction-vr ([games/red-faction-vr](../games/red-faction-vr/))

| Script | What it does |
|---|---|
| [rf_setup.sh](red-faction-vr/rf_setup.sh) | Runs the mod's Inno installer silently inside Red Faction's prefix through the wrapper's `mode=run` hook. |
| [rfvr-shortcut.sh](red-faction-vr/rfvr-shortcut.sh) | Shortcut wrapper: Red Faction's prefix, debug marker, `mode` hooks for running other commands in the prefix. |
| [rf_patch.py](red-faction-vr/rf_patch.py) | **MPL-2.0.** Idempotent patch: the six hand-scoped actions accept both hands, the menu action pauses under SteamVR, a `recenter` action. |
| [container/Containerfile](red-faction-vr/container/Containerfile), [rf_build2.sh](red-faction-vr/rf_build2.sh) | The MinGW GCC 14 podman image and the full cross-build. |
| [rf_rebuild.sh](red-faction-vr/rf_rebuild.sh), [rf_install_dll.sh](red-faction-vr/rf_install_dll.sh) | Incremental rebuild, DLL install (original kept as `.orig`), rebind, relaunch. |
| [rf_binding.py](red-faction-vr/rf_binding.py), [rf_frame_binding.json](red-faction-vr/rf_frame_binding.json) | The Frame layout as a SteamVR OpenXR binding typed `frame_controller`. |
| [rf_launch.sh](red-faction-vr/rf_launch.sh) | Launch through Steam, keeping the app's Index default unwritable so the custom binding loads. |

### max-payne-vr ([games/max-payne-vr](../games/max-payne-vr/))

| Script | What it does |
|---|---|
| [mp1vr-install.sh](max-payne-vr/mp1vr-install.sh) | The mod's Install.ps1 steps by hand, add-only: mod files, VR Settings page, Microsoft D3DX9, 32-bit `openvr_api.dll`; records every file added. |
| [mp1vr_menu.py](max-payne-vr/mp1vr_menu.py) | Reads the game's `x_data.ras` and writes the menu with the mod's VR Settings page as loose files. |
| [mp1vr_patch_asi.py](max-payne-vr/mp1vr_patch_asi.py) | The two plugin patches for v1.0.2 (load profiler off, frame-timing query skipped); checks bytes, idempotent. |
| [mp1vr-launch.sh](max-payne-vr/mp1vr-launch.sh) | Launch wrapper: DLL overrides, main thread pinned to the fastest core, optional FEX TSO off. |
| [mp1vr-uninstall.sh](max-payne-vr/mp1vr-uninstall.sh) | Removes exactly what the install added and clears the launch options. |

### max-payne-2-vr ([games/max-payne-2-vr](../games/max-payne-2-vr/))

| Script | What it does |
|---|---|
| [mp2vr_install.sh](max-payne-2-vr/mp2vr_install.sh) | Installs or updates the mod headless: archives the old files, runs the package's installer under Proton in a throwaway prefix, applies the import rename. |
| [run_install.py](max-payne-2-vr/run_install.py) | Runs the package's `release_install.py` with logging and a longer per-step time limit, without modifying the package. |
| [mp2vr_patch_asi.py](max-payne-2-vr/mp2vr_patch_asi.py) | Renames the plugin's `KERNEL32.dll` import to `mp2vrcmp.dll` through the PE import table; `--imports` lists what the shim must export. |
| [mp2vr-launch.sh](max-payne-2-vr/mp2vr-launch.sh) | **MIT**, from the mod's Steam Frame pull request. DLL overrides, FEX TSO off, main thread pinned to the fastest core. |

### fear-vr, l4d2-vr, portal2-vr, bendy-vr, deus-ex-hr-vr

| Script | What it does |
|---|---|
| [fear-vr/fear_setup.sh](fear-vr/fear_setup.sh) | Points F.E.A.R. at Proton Experimental and the wrapper, runs the mod's Setup once. |
| [fear-vr/fearvr-launch.sh](fear-vr/fearvr-launch.sh) | Launch wrapper; swaps Proton's `waitforexitandrun` for `run` on the launcher's handoff relaunch. |
| [l4d2-vr/l4d2vr_install.py](l4d2-vr/l4d2vr_install.py) | Installs l4d2vr with the Frame binding in its action manifest. |
| [l4d2-vr/l4d2_patch.py](l4d2-vr/l4d2_patch.py) | Binary-patches the mod's `d3d9.dll` to wait for `client.dll` and skip the loading-screen overlay in game. |
| [l4d2-vr/l4d2_setup.sh](l4d2-vr/l4d2_setup.sh) | Checks the Windows build, runs the installer, sets the launch options. |
| [portal2-vr/p2_install.sh](portal2-vr/p2_install.sh) | Installs portal2vr-roomscale with backups of every overwritten file. |
| [portal2-vr/p2_binding.sh](portal2-vr/p2_binding.sh) | Reuses the L4D2 Frame binding (same action set). |
| [bendy-vr/install.sh](bendy-vr/install.sh) | Installs BendyVR by hand once the `release-1.5` branch is in place. |
| [bendy-vr/launch.sh](bendy-vr/launch.sh) | Launches and reports the BepInEx and Unity logs. |
| [deus-ex-hr-vr/install.sh](deus-ex-hr-vr/install.sh) | Installs DeusExHRVR with the x86-64 runtime DLLs and registry settings, with backups (mod since removed; kept for a retry). |
| [deus-ex-hr-vr/launch.sh](deus-ex-hr-vr/launch.sh) | Launches with optional Proton/DXVK logging. |
| [deus-ex-hr-vr/dx_mode.py](deus-ex-hr-vr/dx_mode.py), [dx_flatvr.py](deus-ex-hr-vr/dx_flatvr.py) | The four graphics registry values per mode (the game rewrites them), and the flat/VR split. |
| [deus-ex-hr-vr/dx_controls.py](deus-ex-hr-vr/dx_controls.py), [dx_scale.sh](deus-ex-hr-vr/dx_scale.sh) | Frame binding with the simple profile locked plus ini button maps; `WorldUnitsPerMetre`. |

### contractors, doom-2016-kharvox, halo-mcc, mhrise-vr, re4-remake-vr, snapshot-vr

| Script | What it does |
|---|---|
| [contractors/contractors](contractors/contractors) | Launch-option wrapper that skips Unreal's prerequisite bootstrapper. |
| [halo-mcc/repair-mcc-prefix.sh](halo-mcc/repair-mcc-prefix.sh) | Restores Proton's ARM64 runtime DLLs after the EAC installer overwrote them. |
| [halo-mcc/mcc](halo-mcc/mcc) | Launch-option wrapper: flat without EAC from the normal entry, the VR mod from the "Anti-Cheat Disabled" entry; sets the layer mode, keeps Proton's log off, passes the tuning files. |
| [halo-mcc/patches/](halo-mcc/patches/) | MCCVR source patch: Halo 3 shared eye cover (cross-eyed/zoomed fix), weapon-flicker fix, `FRAME_WORLD_SCALE`/`FRAME_STEREO_SCALE`, eye dump and flicker diagnostics. |
| [halo-mcc/install_build.sh](halo-mcc/install_build.sh) | Installs a Windows-built `HaloMCCVR.dll` and the frame_quadfix layer on the Frame (keeps the 0.5.1 launcher). |
| [halo-mcc/mcc_controls.sh](halo-mcc/mcc_controls.sh) | Builds and registers the layer in MCC's prefix, writes the Frame binding over SteamVR's generated defaults, sets the essential config. |
| [halo-mcc/mcc_binding.py](halo-mcc/mcc_binding.py), [mcc_frame_binding.json](halo-mcc/mcc_frame_binding.json) | Frame controller layout, 1:1 with the flat Xbox layout (View and D-pad through the layer's pad bridge). |
| [halo-mcc/watchbind.sh](halo-mcc/watchbind.sh) | Waits for SteamVR to write Halo's new binding file, then replaces it with the Frame layout and locks it. |
| [halo-mcc/windows/install-pc.ps1](halo-mcc/windows/install-pc.ps1) | Windows (streaming PC or laptop): installs the built mod, launcher and layer into MCC, writes the layer's `.reg` files for that machine. |
| [halo-mcc/windows/apply-frame-binding.ps1](halo-mcc/windows/apply-frame-binding.ps1) | Windows: selects the Frame layout for Halo in `steamvr.vrsettings` (SteamVR on Windows rewrites its generated binding file every launch, so locking it kills input) and unlocks a file an older version locked. |
| [doom-2016-kharvox/doompad.c](doom-2016-kharvox/doompad.c), [build.sh](doom-2016-kharvox/build.sh), [frame_doompad.json](doom-2016-kharvox/frame_doompad.json) | frame_doompad: an x86-64 Windows OpenXR API layer for KHARVOX (DOOM 2016 VR) that adds the Xbox buttons KHARVOX has no actions for and ORs them into DOOM's XInput; built with clang + lld-link on Linux, no Windows SDK. |
| [doom-2016-kharvox/kharvox_binding.py](doom-2016-kharvox/kharvox_binding.py), [kharvox_frame_binding.json](doom-2016-kharvox/kharvox_frame_binding.json) | The Frame binding: KHARVOX's motion actions plus the layer's `framepad` set, 1:1 with flat DOOM's gamepad. |
| [doom-2016-kharvox/register-frame-doompad.reg](doom-2016-kharvox/register-frame-doompad.reg), [unregister-frame-doompad.reg](doom-2016-kharvox/unregister-frame-doompad.reg) | Per-user layer registration for `C:\KHARVOX\frame-doompad`. |
| [doom-2016-kharvox/windows/Start-Kharvox.ps1](doom-2016-kharvox/windows/Start-Kharvox.ps1), [Add-KharvoxSteamShortcut.ps1](doom-2016-kharvox/windows/Add-KharvoxSteamShortcut.ps1) | Starts the KHARVOX launcher with DOOM's path fixed up from any drive, and adds a "DOOM (KHARVOX VR)" VR library entry by editing `shortcuts.vdf` with Steam closed. |
| [mhrise-vr/mhrise_framepad.c](mhrise-vr/mhrise_framepad.c) | REFramework plugin for Monster Hunter Rise VR: hooks XInput and reports the Frame controllers (REFramework's OpenVR actions) as an Xbox pad. MinGW gcc + MinHook. |
| [mhrise-vr/mhrise_frame_binding.json](mhrise-vr/mhrise_frame_binding.json) | Its Frame binding (bumpers, X/Y, Menu/View on spare REFramework actions). |
| [mhrise-vr/Launch-MHRiseVR.ps1](mhrise-vr/Launch-MHRiseVR.ps1) | Puts `openvr_api.dll` beside the exe for one launch and removes it after, so only the VR entry starts VR. |
| [re4-remake-vr/re4_frame_xbox.lua](re4-remake-vr/re4_frame_xbox.lua) | REFramework autorun script for RE4VR (Resident Evil 4, 2023): writes the Frame's bumpers, B, right stick click and View into the game's `via.hid.GamePad` as the flat Xbox buttons. Windows PC (streaming). |
| [re4-remake-vr/windows/install-pc.ps1](re4-remake-vr/windows/install-pc.ps1) | Windows: installs that script, builds the Frame binding from RE4VR's own plus the extra buttons, selects it for `steam.app.2050650` in `steamvr.vrsettings`. |
| [snapshot-vr/install-snapshotvr-fovfix.sh](snapshot-vr/install-snapshotvr-fovfix.sh) | Builds and installs an implicit OpenXR API layer that adds `XR_FB_swapchain_update_state` when a game enables `XR_FB_foveation` without it. |
