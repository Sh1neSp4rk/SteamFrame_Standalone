# Max Payne VR

**Status:** Working in first-person VR with tracked hands. The mod runs under Proton once its files are placed by hand, but two small patches to its plugin are needed: without them it hangs on loading screens and then exits about ten seconds into play.

| | |
|---|---|
| Steam app | Max Payne, 12140 |
| Mod | [evilSheep/max-payne-1-vr](https://github.com/evilSheep/max-payne-1-vr) v1.0.2 |
| Engine / VR API | MaxFX (Direct3D 8, 32-bit); the mod bridges it to D3D9Ex and OpenVR |
| Route | Proton 11.0 (ARM64) + FEX, Proton's 32-bit vrclient bridge |
| Fix | files placed by hand, Microsoft D3DX9, 32-bit `openvr_api.dll`, launch wrapper, two plugin patches (4 bytes) |
| Date | working 2026-12-31 |

## What it is

A full first-person VR conversion of Max Payne by the author of [Max Payne 2 VR](../max-payne-2-vr/): tracked hands, manual reloads, physics ragdolls (Jolt), a VR Settings page in the game's menu. It is a 32-bit Direct3D 8 game; the mod's `d3d8.dll` turns that into D3D9Ex and loads `maxpaynevr.asi`, which talks to SteamVR through OpenVR.

## What you see without the fixes

- **Installed as the mod's README says:** the installer is a PowerShell script for Windows, so nothing to run on the headset.
- **Files copied by hand, no patches:** the intro and the menu work. Starting a game hangs on the loading screen, or the menu itself hangs while loading. Steam still shows the game as running.
- **With the first patch only:** levels load and you are in VR, then the game vanishes about ten seconds after play starts, with no error.

## What broke on the Frame

- **Proton loads its own Direct3D 8.** The mod's `d3d8.dll` sits beside the exe, and Wine prefers its builtin. `WINEDLLOVERRIDES` in the launch wrapper fixes that.
- **Wine's D3DX9 cannot build the shaders.** Same as Max Payne 2: Microsoft's June 2010 `d3dx9_43.dll` and `d3dcompiler_43.dll` are needed beside the exe.
- **No 32-bit `openvr_api.dll` where the plugin looks.** The plugin looks in `<SteamVR runtime>\bin\win32`, which in a Proton prefix is `C:\vrclient\bin\win32` and does not exist. Proton's own 32-bit build (`files/lib/wine/dxvk/i386-windows/openvr_api_dxvk.dll`) works when copied there as `openvr_api.dll`.
- **The mod's load profiler freezes the game (the hang).** Whenever no frame arrives for 150 ms, which is every loading screen, a helper thread calls `SuspendThread` on the game's main thread about 800 times a second to sample where it is. Under Wine on FEX the main thread ends up suspended for good: it sits in `readv` (syscall 65) on its wait pipe and the log stops at the mod's "busy" line. The profiler starts unconditionally; there is no setting for it, and `LogFrames=0` does not stop it.
- **A frame-timing query overruns Proton's bridge (the exit).** After each "Play (10 s)" performance report the mod calls `IVRCompositor::GetFrameTimings` for 90 records. Proton's 32-bit vrclient bridge hands SteamVR's native `vrclient.so` a buffer on Wine's system-call stack that is too small for 90 records of 192 bytes, and the copy runs off the end. Proton's log shows `handle_syscall_fault code=c0000005` and then `err:virtual:virtual_setup_exception nested exception on signal stack`; the process is gone without a crash dialog. Details in [KNOWN-ISSUES.md](../../KNOWN-ISSUES.md).

Unlike Max Payne 2 VR, every hook installs without a compatibility shim.

## The fix

All add-only: nothing of the game's own files is changed, and `maxpayne.exe` is left alone.

1. **Mod files** from the release zip's `mod` folder into the game folder: `d3d8.dll`, `maxpaynevr.asi`, `maxpaynevr_triggers.exe`, `maxpaynevr.ini` and the calibration defaults.
2. **VR Settings menu page.** The mod's installer builds it from the game's `x_data.ras`; [mp1vr_menu.py](../../scripts/max-payne-vr/mp1vr_menu.py) does the same and writes loose files under `data/menu`.
3. **Microsoft DirectX libraries** beside the exe. Both cabinets are in Steam's shared redistributables on the headset (`steamapps/common/Steamworks Shared/_CommonRedist/DirectX/Jun2010`); the install script takes the extracted 32-bit copies from a Max Payne 2 prefix if you have one.
4. **`openvr_api.dll`** into the prefix at `drive_c/vrclient/bin/win32/`.
5. **Launch wrapper** [mp1vr-launch.sh](../../scripts/max-payne-vr/mp1vr-launch.sh): DLL overrides and main-thread pinning to the fastest core.
6. **Two plugin patches**, [mp1vr_patch_asi.py](../../scripts/max-payne-vr/mp1vr_patch_asi.py), for v1.0.2 only (it checks the bytes first):

| File offset | Bytes | Effect |
|---|---|---|
| `0xF7630` | `B0` to `C3` | the function that starts the load-profiler thread returns at once |
| `0x1312E0` | `55 8B EC` to `32 C0 C3` | the frame-timing reader returns "not read"; the mod logs `SteamVR's frame timing not read` and carries on |

Skipped on purpose: the optional 4 GB exe patch (it rewrites `maxpayne.exe` with Steamless) and the 4K texture pack (3.7 GB). `HdTextures=0` in `maxpaynevr.ini` says so to the mod.

## Exact commands

On the headset, with the release zip extracted to `~/.local/share/mp1vr/MaxPayneVR-v1.0.2` and the scripts from [scripts/max-payne-vr](../../scripts/max-payne-vr/) beside it in `~/.local/share/mp1vr`:

```bash
cd ~/.local/share/mp1vr
sh mp1vr-install.sh
cp "$HOME/.local/share/Steam/steamapps/common/Max Payne/maxpaynevr.asi" maxpaynevr.asi.v1.0.2-original
python3 mp1vr_patch_asi.py "$HOME/.local/share/Steam/steamapps/common/Max Payne/maxpaynevr.asi"
```

Then set Max Payne's launch options in Steam to:

```
"/home/steamos/.local/share/mp1vr/mp1vr-launch.sh" %command%
```

Each start shows the game's small "Max Payne v1.05" launcher window first; press Play there.

## Controls

The mod sees the Frame controllers as Quest 2 Touch (SteamVR's legacy binding for the Frame simulates `oculus_touch`). Defaults, with Stick Actions on:

| Input | Action |
|---|---|
| Left stick / right stick left-right | Move / turn |
| Right stick up / down | Jump / crouch (stays crouched until you walk or push up) |
| A | Bullet time; with the left stick pushed, shoot-dodge |
| Triggers / grips | Fire that hand's gun / grab, hold, interact |
| B, X or Y (right) | Eject magazine, right gun |
| D-pad left, up or right | Eject magazine, left gun |
| D-pad down | Painkiller; double-tap menu; hold one second to quick save |

SteamVR's default legacy binding sends right B, X and Y to one button and three d-pad directions to another, and both bumpers duplicate the triggers, so the mod's "X" is on d-pad down, not on the Frame's X. Turning is smooth by default; `SnapTurning=1` and `SnapTurnDegrees=30` in `maxpaynevr.ini` (or VR Settings > Turning) give snap turns. Max Payne 2 VR 1.0.3 uses the same scheme.

## Check it worked

```bash
ssh steamos@frame.local "grep -a -c 'frame timing not read' '.local/share/Steam/steamapps/common/Max Payne/maxpaynevr.log'; grep -a -c LOAD_PROFILE '.local/share/Steam/steamapps/common/Max Payne/maxpaynevr.log'"
```

After a minute of play the first number grows by one every ten seconds and the second is `0`. Measured in the first level at 2036x2062 per eye: about 14 ms a frame in quiet scenes (72 fps on a 72 Hz headset), 20 to 27 ms in firefights.

## Caveats

- A mod update replaces the plugin; the patch offsets are for v1.0.2 and must be found again for a new build. The script refuses to patch bytes it does not recognise.
- The only things lost to the patches are the `LOAD_PROFILE` lines and one line of SteamVR timing statistics in the mod's log.
- FEX memory-ordering emulation is left on, because the mod runs physics on worker threads. `MP1VR_TSO=0` before the wrapper in the launch options turns it off; untested.
- Two log lines appear and have had no visible effect: "the GPU fence failed" during the intro movie, and a first-chance access violation inside the plugin that it handles.
- Both bugs are worth reporting to the mod's author (a switch for the profiler; a smaller or optional frame-timing query) and the second one to Valve.

## Undo

```bash
ssh steamos@frame.local sh .local/share/mp1vr/mp1vr-uninstall.sh
```

Removes every file the install added and clears the launch options.
