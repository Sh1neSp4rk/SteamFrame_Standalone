# Max Payne 2 VR

**Status:** Working in first-person VR, on mod version 1.0.3 with the 16 November menu hotfix. Needs the mod's installer run headless, four libraries put in place, and a small compatibility shim so the mod's hooks install.

| | |
|---|---|
| Steam app | Max Payne 2: The Fall of Max Payne, 12150 |
| Mod | [evilSheep/max-payne-2-vr](https://github.com/evilSheep/max-payne-2-vr) 1.0.3 + menu hotfix (first set up on 0.1.0-rc.67) |
| Engine / VR API | MaxFX 2 (Direct3D 8, 32-bit); the mod bridges to D3D9 and OpenVR |
| Route | Proton 11.0 (ARM64) + FEX, Proton's 32-bit vrclient bridge |
| Fix | headless installer, DLL overrides, 32-bit `openvr_api.dll`, Microsoft D3DX9, `mp2vrcmp.dll` shim + one import rename in the plugin, launch wrapper |
| Date | working 2026-10-17; updated to 1.0.3 on 2027-01-01 |

## What it is

A first-person VR conversion of Max Payne 2 with tracked hands, manual reloads, holsters, gore and a VR Settings menu. The mod's `dinput.dll` loads `maxpayne2vr.asi`, its `d3d8.dll` converts Direct3D 8, and the plugin submits frames through OpenVR.

## What you see without the fixes

- **The mod's Setup program** is a Windows GUI; its Linux helper wants Wine, Winetricks and a desktop session, none of which the headset has.
- **Installed, nothing else done:** the game starts flat or in SteamVR's theater view. The VR Settings menu is there but you never get first person.
- **With the libraries in place but no shim:** a crash with `CreateVertexShader (software): D3DXERR_INVALIDDATA`, or rendering in both VR and theater at once with no first-person view.

## What broke on the Frame

- **The installer.** Its backend is a Python script (`setup-files/tools/release_install.py`) run by a Python bundled in the package, and it runs fine under Proton without the GUI. It builds the VR assets from your own game files, which takes about 20 minutes under FEX. The package gives each step 900 seconds; the weapon-outline step needs about 16 minutes on the Frame, so the wrapper raises that limit without touching the package (its integrity check refuses modified or extra files, including a stray `__pycache__`).
- **Proton loads its own `d3d8` and `dinput`.** The mod's copies beside the exe lose to Wine's builtins until `WINEDLLOVERRIDES` says otherwise.
- **No 32-bit `openvr_api.dll`.** The plugin reports "SteamVR's 32-bit openvr_api.dll was not found". Proton's own build, `files/lib/wine/dxvk/i386-windows/openvr_api_dxvk.dll`, copied to the prefix as `drive_c/vrclient/bin/win32/openvr_api.dll`, fixes it.
- **Wine's D3DX9 cannot assemble the skinned-character shaders.** Microsoft's June 2010 `d3dx9_43.dll` and `d3dcompiler_43.dll` are needed; both cabinets are already on the headset in `steamapps/common/Steamworks Shared/_CommonRedist/DirectX/Jun2010`.
- **The mod skips its own hooks.** Under Proton on FEX, `VirtualQuery` reports some of the engine's code pages as read-only or copy-on-write without the execute bit. The mod decides they are not code and leaves the menu and render hooks out. The "Steam Frame support" pull request in the mod's repository carries the answer: a small 32-bit DLL, `mp2vrcmp.dll`, that forwards everything to `KERNEL32` except `VirtualQuery` and `VirtualProtect`, which it corrects from the PE headers; and a patcher that renames the plugin's `KERNEL32.dll` import to `mp2vrcmp.dll` (same length, nothing else moves).
- **Frame rate.** The game is bound by one emulated thread. The wrapper from the same pull request turns off FEX's memory-ordering emulation and keeps the main thread alone on the fastest core: the same scene went from 32.9 ms to about 14 ms a frame.

Version 1.0.3 has neither of the two plugin bugs that [Max Payne VR](../max-payne-vr/) needed patches for.

## The fix

1. **Run the installer headless.** Extract the release zip on the headset and run [mp2vr_install.sh](../../scripts/max-payne-2-vr/mp2vr_install.sh), which archives any existing mod files, runs the package's installer through [run_install.py](../../scripts/max-payne-2-vr/run_install.py) in a throwaway Proton prefix, optionally drops in a hotfix plugin, and applies the import rename with [mp2vr_patch_asi.py](../../scripts/max-payne-2-vr/mp2vr_patch_asi.py). The same script updates an existing install; the installer keeps saves, settings and calibration.
2. **Libraries:** `openvr_api.dll` into the prefix as above; Microsoft's 32-bit `d3dx9_43.dll` and `d3dcompiler_43.dll` into the prefix's `windows/syswow64` (the pull request's `install_shader_libraries.py` extracts them and checks their hashes).
3. **The shim.** Build `mp2vrcmp.dll` from the pull request's `steam-frame/compat/` sources (a 32-bit Windows DLL; Zig cross-compiles it from any PC) and put it beside `maxpayne2.exe`. No binary is included here. A shim built for rc.67 still fits 1.0.3: the plugin imports the same 144 functions it exports. `mp2vr_patch_asi.py --imports <plugin>` lists them for checking a later release.
4. **Launch wrapper** [mp2vr-launch.sh](../../scripts/max-payne-2-vr/mp2vr-launch.sh) (from the pull request, MIT) in `~/.local/share/mp2vr/`.

## Exact commands

```bash
mkdir -p ~/.local/share/mp2vr/pkg && cd ~/.local/share/mp2vr
unzip -q max-payne-2-vr-v1.0.3.zip -d pkg
unzip -q max-payne-2-vr-v1.0.3-menu-hotfix.zip -d hotfix
setsid nohup sh mp2vr_install.sh pkg hotfix/maxpayne2vr.asi > install.out 2>&1 &
```

Wait for `Done.` in `install.out` (about 20 minutes), then set the game's launch options:

```
"/home/steamos/.local/share/mp2vr/mp2vr-launch.sh" %command%
```

In the game's startup window choose **MP2VR_FirstPerson** and Acceleration **D3D Hardware T&L**, then Play. `RenderResolution=1800` in `maxpayne2vr_settings.ini` renders 1800x1800 per eye.

The update to 1.0.3 was done with these steps run by hand; the script is the same steps collected and has not been run end to end as one piece.

## Controls

From 1.0.3 the scheme is the same as Max Payne VR, with Stick Actions on by default: right stick up jumps, down crouches, A is bullet time or (with the left stick pushed) shoot-dodge, triggers fire, grips grab. Turning it off in VR Settings > Turning gives the older scheme: stick clicks for shoot-dodge and bullet time, A to jump, no crouch button.

The mod sees the Frame controllers as Quest 2 Touch. SteamVR's default legacy binding folds right B, X and Y into one button and three d-pad directions into another. The mod ships an optional "Fix Frame Controls" script that separates right B and d-pad left for its weapon wheel by editing SteamVR's driver files; it is a Windows script and was not applied here.

## Check it worked

```bash
ssh steamos@frame.local "grep -a -c 'hook installed' '.local/share/Steam/steamapps/common/Max Payne 2 The Fall of Max Payne/maxpayne2vr.log'"
```

Ten or more lines means the hooks are in (14 on 1.0.3). `VR_STICK_ACTIONS first action this session` appears the first time you jump, crouch or use A.

## Caveats

- Every mod update replaces the plugin: run the import rename again (`mp2vr_install.sh` does).
- The installer "preserves" the previous patched plugin under `MP2VR-Install/preserved-user-files` because it differs from its receipt. Harmless.
- `Stereo hot-path cache could not intercept all safety/key queries` appears in some sessions on both rc.67 and 1.0.3; the game runs either way.
- In-headset at 1800 per eye on rc.67: about 15 ms a frame, 21 ms in large firefights. 1.0.3 was not measured.
- Resetting the game's Proton files removes the copied libraries; a major Proton update may need the `openvr_api.dll` copy refreshed.

## Undo

Run the mod's own uninstall through the same wrapper (`release_install.py uninstall`), or restore the archive `mp2vr_install.sh` made in `~/.local/share/mp2vr/backup/`. Then delete `mp2vrcmp.dll` from the game folder, the three copied libraries from the prefix, and clear the launch options.
