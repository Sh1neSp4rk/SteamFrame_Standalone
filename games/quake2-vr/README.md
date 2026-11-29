# Quake II VR

**Status:** Working. Native ARM64 build of Quake-II-PCVR with a GLX OpenXR binding, both expansions, 90 Hz (MSAA and model shadows off), standard Frame layout.

| | |
|---|---|
| Upstream | Quake-II-PCVR by GameOrDie007, https://github.com/GameOrDie007/Quake-II-PCVR, commit bd161d3. Team Beef's Quake2Quest on Yamagi Quake II, OpenXR, OpenGL |
| Game data | Retail paks, both expansions (xatrix, rogue), soundtrack and Team Beef's HD texture packs from the prepared Windows release folder, hard-linked |
| Route | Native ARM64 build (OpenXR, OpenGL via zink) |
| Steam entry | "Quake II VR" 3173477041, native shortcut, no compat tool, VR flag |
| Set up | 2026-10-22 |

## What it is

Team Beef's Quake2Quest brought to PC VR by GameOrDie007, compiled on the Frame. Both expansions, the soundtrack and the HD texture packs, running at 72 Hz. The earlier sideloaded Windows shortcut ("Quake II VR" pointing at `~/PCVR/Quake2VR/x/quake2-vr-pc`) could not reach VR and was removed; the native build replaced it.

## What broke on the Frame

- **Proton/FEX and wineopenxr.** The Windows build renders with OpenGL and talks OpenXR. wineopenxr only supports D3D11, D3D12 and Vulkan bindings: `wine_xrCreateSession Unhandled graphics binding type: 1000023000` (OpenGL Win32).
- **The port itself (Windows-only seam).** `src/vr/vr_surface.c` creates the session with the Win32 binding and loads GL entry points through `wglGetProcAddress`.
- **The port itself (Unix main loop).** Team Beef's `Qcommon_Init` no longer runs the main loop; only `backends/windows/main.c` had the VR bring-up and frame loop. The engine returned from `main` right after init.
- **ELF symbol interposition.** The `quake2` executable exports `R_SetMode` and friends, and `ref_gl1.so` bound to those instead of its own copies, spinning forever in `R_SetMode`. Windows DLLs never see the executable's symbols; ELF does.
- **OpenGL/zink: black screen on launch.** The shipped `baseq2/config.cfg` asks for `vr_supersampling 2` with `vr_msaa 8`, a 3456x3456 8x multisampled framebuffer the Adreno cannot allocate: `VR: incomplete multisample framebuffer`.
- **OpenGL/zink: right eye unsteady.** SteamVR read the right eye image before zink had finished drawing it. Only the left eye was implicitly flushed by the desktop mirror's swap.
- **Right eye smearing again, and low frame rate (found 2026-11-29).** Two separate causes:
  - **Foveation layer.** A SteamOS update (2026-10-22 18:16, after this port was validated that morning) added Valve's FDM foveated-rendering layer (`deckard-vulkan-layers`). It reaches GL games through zink, and with this port's separate per-eye swapchains it made the right eye smear and lag. Disabling it fixed the eye (confirmed in the headset).
  - **Mesa trace markers.** SteamOS ships a development Mesa (26.3.0-devel) with `util_gpuvis` CPU trace markers. For every GL draw it formats begin/end strings and `write()`s them to tracefs `trace_marker`; the writes fail (EBADF) but still cost the work. The GL1 renderer makes thousands of small draws per frame, about 6500 failed writes per frame, so the game took 25 ms CPU / 18 ms GPU per frame against 13.9 ms at 72 Hz, and SteamVR reprojected about 60% of frames. Found with `perf` (driver threads in `printf`/`write`) and a `write()`-sampling preload. Quake III VR barely notices: it batches its draws.
  - A per-eye `glFinish()` added one more CPU stall per frame.
- **Toolchain.** `teambeef/mathlib.c` uses `sincosf` (needs `_GNU_SOURCE`); old duplicate globals need `-fcommon`.
- **Missing tool.** The release's setup generates weapon-wheel icons with Python Pillow, which the Frame does not have.

## The fix

- `q2_port.py` gives `vr_surface.c` an `XR_USE_PLATFORM_XLIB` path: `XrGraphicsBindingOpenGLXlibKHR` from SDL's X11 display and the current GLX context and drawable, GL entry points through `glXGetProcAddressARB`, and the CMake Linux target linked to OpenXR, GL and dl. The Unix `main.c` gets the same VR bring-up and frame loop tail as the Windows one. Idempotent.
- `q2_build.sh` builds with cmake/ninja, `-fcommon -D_GNU_SOURCE`, SteamVR's ARM64 `libopenxr_loader.so` by full path, and `-Wl,-Bsymbolic` on the shared and module linker flags so the `.so` modules bind to their own symbols.
- The on-headset helper `q2_cfgfix.sh` (not in this repo) sets `vr_supersampling 1.0` and `vr_msaa 2` in `baseq2/config.cfg`.
- A `glFinish()` before `xrReleaseSwapchainImage` for the right eye. `glFlush()` is not enough. Since 2026-11-29 only the last eye of a frame gets `glFinish()` and earlier eyes a `glFlush()`: GL runs in order and the compositor reads both images only after `xrEndFrame` (`q2_port.py`).
- `q2vr-run.sh` exports `DISABLE_VULKAN_FDM_INJECTION_LAYER=1` (keeps Valve's foveation layer out of this game) and preloads [`no_trace_marker.so`](../../scripts/common/no_trace_marker.c), which fails the open of tracefs `trace_marker` so Mesa's `util_gpuvis` disables itself (the log shows `util_gpuvis: Failed to initialize tracing`). Build it on the headset: `cc -O2 -shared -fPIC -o ~/PCVR/bin/no_trace_marker.so no_trace_marker.c -ldl`.
- Measured on `base1` (SteamVR's per-app stats): before, 25.5 ms CPU / 17.6 ms GPU; with the trace markers blocked, 14.3 / 12.1; adding the single `glFinish`, 13.8 / 9.3, with reprojection down from about half the frames to 5% (mostly the load screen). MSAA, stencil shadows and the desktop mirror each cost under 1 ms and stay as they were.
- Weapon-wheel icons stay blank.

## Exact commands

The scripts live in this repo under `scripts/quake2-vr/` and are copied to `~/PCVR/Quake2VR/` on the headset (the run script to `~/PCVR/Quake2VR-game/`). Shared helpers are in `scripts/common/` and live in `~/PCVR/bin/`.

```bash
ssh frame "mkdir -p ~/PCVR/Quake2VR && git clone --depth 1 https://github.com/GameOrDie007/Quake-II-PCVR.git ~/PCVR/Quake2VR/src"
ssh frame "bash ~/PCVR/Quake2VR/q2_build.sh"
# cmake/ninja, -fcommon -D_GNU_SOURCE (sincosf), SteamVR's ARM64 libopenxr_loader.so, -Wl,-Bsymbolic on the .so modules
```

`~/PCVR/Quake2VR-game` is a hard-link copy of the prepared Windows release folder's data plus the native `quake2`, `ref_gl1.so`, `ref_soft.so` and `{baseq2,rogue,xatrix}/game.so`. The shortcut runs `q2vr-run.sh` (SDL x11, Mesa override unset, `-portable`), log `q2vr-last.log` (line-buffered through `stdbuf`).

```bash
ssh frame 'python3 ~/PCVR/bin/steam_shortcuts.py add "Quake II VR" /home/steamos/PCVR/Quake2VR-game/q2vr-run.sh /home/steamos/PCVR/Quake2VR-game'
```

Expansions: launch options `+set game xatrix` or `+set game rogue`. A successful VR session logs ` VR: ready`.

## Controls

`q2_binding.py` writes `q2vr_frame_binding.json`, a SteamVR OpenXR binding that maps Frame inputs onto the port's Oculus Touch profile (`/actions/gameplay/in/trigger`, `squeeze`, `a_click`, `b_click`, `x_click`, `y_click`, `menu_click`, `thumbstick`). `vrsettings_bind.py` selects it for `steam.app.3173477041`, and the SteamVR session has to be restarted for a new binding to apply (`systemctl --user restart gamescope-session.target`, never `pkill -9 vrserver`). `vrcmd --set-settings-string` looks like it selects a binding but neither persists nor applies it on the Frame.

```bash
ssh frame "python3 ~/PCVR/Quake2VR/q2_binding.py && python3 ~/PCVR/bin/vrsettings_bind.py steam.app.3173477041 openxr ~/PCVR/Quake2VR-game/q2vr_frame_binding.json"
```

- Left hand: stick move, grip (80%) run, trigger crouch, bumper jump, d-pad left/right help computer / inventory, view menu.
- Right hand: trigger fire, A crouch, B jump, stick turn and weapons, grip weapon wheel, menu.

In the port's code the off-hand squeeze is crouch and the off-hand B is jump, which is why the left trigger drives `squeeze` and the left bumper drives `b_click`.

Deviations from the [standard layout](../../FRAME-LAYOUT.md): left trigger = crouch (Quake II has one; the mod puts it on the off-hand squeeze), left grip = run, d-pad left/right = help computer / inventory, view = menu. The weapon wheel stays on the right grip.

Checking a binding took:

```bash
ssh frame "grep -A3 'steam.app.3173477041' ~/.local/share/Steam/config/steamvr.vrsettings"
ssh frame "grep -E 'interaction_profiles|controller keys' ~/PCVR/Quake2VR-game/q2vr-last.log | head"
```

## Status and known issues

- Working at 90 Hz with the standard layout (verified headless; not yet felt in the headset at 90). Right eye fixed (confirmed in the headset 2026-11-29); frame times inside the 72 Hz budget since the trace-marker and `glFinish` changes; smooth in the headset (confirmed 2026-11-29).
- **90 Hz since 2026-11-29 (user's choice).** SteamVR per-app rate: `vrcmd --set-settings-float steam.app.3173477041.preferredRefreshRate 90` (SteamVR runs apps without one at 72). In `baseq2/config.cfg`: `vr_msaa 0`, `gl_shadows 0`, `gl1_stencilshadow 0`; dynamic lights and 16x anisotropic filtering stay (backup `config.cfg.bak-72hz-msaa`; undo: restore it and set the rate back to 72).
- Why those two: no thread is busy (main thread ~20% of a core, Mesa's driver thread ~30%); the frame is serialized (draws, then the GPU finishes both eyes, then the next frame), and the GPU part was ~10.8 ms of the 11.1 ms budget. Measured at 90 Hz on `base1`, SteamVR per-app stats:

  | Settings | CPU | GPU | Reprojected |
  |---|---|---|---|
  | MSAA 2, shadows on (the 72 Hz setup) | 12.5 ms | 10.8 ms | 62% |
  | MSAA 0, aniso 4 | 11.1 ms | 8.5 ms | 22% |
  | MSAA 2, aniso 4, dynamic lights and shadows off | 13.0 ms | 11.4 ms | 40% |
  | MSAA 0, aniso 4, shadows off | 10.9 ms | 7.3 ms | 6% |
  | **MSAA 0, aniso 16, shadows off (chosen)** | 11.0 ms | 7.4 ms | 8% |
  | MSAA 0, aniso 4, dynamic lights and shadows off | 10.9 ms | 8.1 ms | 4% |

  Mesa's `mesa_glthread=false` / `GALLIUM_THREAD=0` changed nothing. At 72 Hz the CPU figure stretches to the frame time, so benchmark at the target rate. 144 Hz would need the renderer reworked (the GL3 renderer is "incomplete in the VR tree", or frames pipelined instead of serialized).
- Weapon-wheel icons are blank (no Pillow on the Frame).
- A black screen on launch means VR setup failed; check `q2vr-last.log` for `VR: incomplete multisample framebuffer` and the supersampling/MSAA values in `baseq2/config.cfg`.

## Undo

```bash
ssh frame "python3 ~/PCVR/bin/steam_shortcuts.py remove 3173477041; rm -rf ~/PCVR/Quake2VR ~/PCVR/Quake2VR-game"
```

## Files in this repo

- [q2_port.py](../../scripts/quake2-vr/q2_port.py): idempotent patch for the Xlib/GLX OpenXR surface, GL entry points and the Unix main loop.
- [q2_build.sh](../../scripts/quake2-vr/q2_build.sh): cmake/ninja build with SteamVR's loader and `-Wl,-Bsymbolic`.
- [q2vr-run.sh](../../scripts/quake2-vr/q2vr-run.sh): the Steam launch wrapper.
- [q2_binding.py](../../scripts/quake2-vr/q2_binding.py): writes the SteamVR OpenXR binding for the Frame layout.
- [q2vr_frame_binding.json](../../scripts/quake2-vr/q2vr_frame_binding.json): the resulting binding file.
- [vrsettings_bind.py](../../scripts/common/vrsettings_bind.py), [steam_shortcuts.py](../../scripts/common/steam_shortcuts.py): shared helpers.

## Credits

- Quake-II-PCVR by GameOrDie007; Quake2Quest by Team Beef; Yamagi Quake II.
- Valve for OpenVR, SteamVR and the OpenXR runtime on the Frame.
- This repo holds only patches and scripts. No game data or binaries.
