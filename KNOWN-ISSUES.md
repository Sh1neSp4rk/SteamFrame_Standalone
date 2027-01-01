# Known issues on the Steam Frame, for platform and mod developers

Findings from running PC VR games and mods standalone on a Steam Frame (SteamOS 0.4.5, SteamVR 2.18.2, Proton 11.0 (ARM64) and Proton Experimental (ARM64), Adreno 750 with the Turnip Vulkan driver and zink for OpenGL). Each entry says what was observed, how it was established, and who could fix it. The per-game folders under [games/](games/) have the full context and log excerpts.

## SteamVR on the Frame

### Legacy input: the simulated Oculus Touch profile drops the axis3 and axis4 ids

- **Observed:** a legacy OpenVR app (SelacoVR) using a legacy binding with `simulated_controller_type` set to Oculus Touch never received presses mapped to the axis3 and axis4 button ids. With no simulated controller type, all eight legacy ids per hand arrive.
- **Impact:** SteamVR's stock Frame legacy layout uses the simulation, so a legacy-input mod sees B, X and Y folded into one id and both bumpers folded into the trigger id. Mods feel "half connected".
- **Workaround:** write a legacy binding without `simulated_controller_type` and select it through `frame_controller_CurrentURL_legacy` ([vrsettings_bind.py](scripts/common/vrsettings_bind.py), [selaco_binding.py](scripts/selaco-vr/selaco_binding.py)).
- **Who:** Valve (SteamVR legacy input simulation).

### Legacy input has eight button ids per hand; the Frame has nine inputs

- **Observed:** legacy OpenVR input exposes `a`, `applicationmenu`, `grip` and the `axis0` to `axis4` presses per hand. The Frame controller has trigger, bumper, grip, stick click, A, B, X, Y and menu on the right, so one input is always unbound (Selaco VR leaves Y and d-pad right unbound).
- **Who:** inherent to legacy input; mods should move to the action manifest API.

### The Frame driver reports no `Prop_Axis<N>Type`

- **Observed:** `ETrackedDeviceProperty Prop_Axis0Type` to `Prop_Axis4Type` come back unset for the Frame controllers. Code that locates the thumbstick by scanning axis types (the OpenVR joystick code in GZDoom-based ports) finds no joystick axis and ignores the stick.
- **Workaround:** fall back to axis 0 when no axis type matches ([selaco_port.py](scripts/selaco-vr/selaco_port.py)).
- **Who:** Valve (frame_controller driver).

### A second `VR_Init` as an Overlay application segfaults inside vrclient.so

- **Observed:** SelacoVR calls `VR_Init` a second time, as `VRApplication_Overlay`, to set up its menu overlay. The Linux runtime logs "called VR_Init 2 times", shuts the client down, and the next interface call segfaults inside `vrclient.so`. The Windows runtime tolerates it.
- **Workaround:** one `VR_Init` per process; the overlay interface is reachable from the scene init.
- **Who:** mod authors porting from Windows; Valve could return an error instead of tearing down.

### `openvr_capi.h` struct packing on Linux

- **Observed:** code using OpenVR's C API with `openvr_capi.h` read every button and axis of `VRControllerState_t` as zero. The C++ header packs the struct 4-byte on Linux; the C header leaves default packing, so the layouts differ and the fields are read from the wrong offsets.
- **Workaround:** pack the C declaration to match (`#pragma pack(push, 4)` around `VRControllerState_t` on Linux).
- **Who:** Valve (openvr_capi.h); anyone using the C API on Linux.

### The left d-pad's click arrives as pulses, and its touch is one shared sensor

- **Observed:** traced from a mod's SteamVR action events (Hollow Knight VR): a held left d-pad click reaches the app as pulses of about 150 ms every 250 ms that stop after about one second even while the button stays down. The d-pad's touch input is a single capacitive sensor, so a resting thumb fires up, left and right together. The digital click never reaches an app as a plain press and release. The driver is read-only with no settings.
- **Impact:** any hold action on the d-pad (walking in a 2D game, held menu scrolling) breaks after a second.
- **Workaround:** bind the d-pad to tap actions only. Where a hold is needed, bind the d-pad touch to a spare action and latch the last pulsed direction while the touch lasts ([FrameVR_HK.cs](scripts/hollow-knight-vr/FrameVR_HK.cs)).
- **Who:** Valve (frame_controller driver).

### Custom OpenXR bindings for Proton apps: single profile, no Touch typing, no stray haptics

- **Observed (Red Faction VR):** SteamVR builds a Proton OpenXR app's input context from auto-generated defaults in `~/.config/openvr/config/openxr/steam.app.<id>_<type>_N_binding.json`, rewritten every launch, and only honours a user-selected custom binding when that context holds a single interaction profile. An app that suggests both Touch and Index bindings keeps its defaults. Making the Index default unwritable (a read-only `{}`) produces `SetXrInputConfig failed. Unable to write` and `Loading 1 bindings`, after which the custom file applies.
- A custom file typed `controller_type: oculus_touch` is treated as Touch paths and pushed through the Frame remap, which drives each hand's trigger and bumper from the one Touch trigger; type it `frame_controller` instead.
- A file carrying a haptic entry for an action the app does not define (`Unknown action ... when loading binding file`) is dropped whole; keep `"haptics": []`.
- **Hand-agnostic actions:** a mod whose OpenXR actions are not tied to a hand (DeusExHRVR) can be rebound to the Frame directly; its second suggested profile (the simple controller) has to be locked to an empty `{}` first.
- **Without a VR restart:** an API layer that forwards only the game's Touch suggestion from `xrSuggestInteractionProfileBindings` ([tools/frame-quadfix](tools/frame-quadfix/), `FRAMEXR_PROFILES`) keeps the context at one profile, and a `frame_controller`-typed binding written over the auto-generated `steam.app.<id>_oculus_touch_0_binding.json` and made read-only is loaded at the next launch (Unreal Revived VR). No `steamvr.vrsettings` edit and no session restart. **Stopped working with SteamOS 20261201** (the new SteamVR no longer loads a file it failed to write): select the binding per app with `vrcmd --set-settings-string steam.app.<id>.frame_controller_CurrentURL_openxr file://<path>` instead, which also needs no restart ("The read-only binding trick stopped working").
- **Who:** Valve (SteamVR OpenXR input for Proton apps).

### Apps started from a non-Steam shortcut may need steam_appid.txt

- **Observed:** a Steamworks game launched through a non-Steam shortcut in its own prefix fails its Steam init (`Steam failed to initialize` in Hollow Knight VR, `[Fatal] Stage 2 Boot Failure: Steamworks is not initialized` in Circuit Superstars VR) until a `steam_appid.txt` with the app id sits in the game folder. The app then connects to SteamVR as `steam.app.<real id>`, while bindings keyed on the shortcut id still apply.

### No XR_KHR_composition_layer_cylinder

- **Observed:** SteamVR's OpenXR runtime on the Frame does not offer `XR_KHR_composition_layer_cylinder`. Quest ports that draw their menus on a curved cylinder layer (Team Beef's CSVR) have to fall back to a flat `XrCompositionLayerQuad` of the arc's width at the arc's distance ([cs_port.py](scripts/counter-strike-vr/cs_port.py)).
- **Who:** Valve (SteamVR OpenXR runtime).

### A custom OpenXR binding naming an unknown action is dropped whole

- **Observed:** SteamVR learns an app's actions only from the app's own suggested bindings. A custom binding file that names an action the app never suggested (a port that adds bumper, view or d-pad actions without a Touch suggestion for them) is dropped entirely: `Loading 0 bindings`, no input at all and no menu pointer.
- **Workaround:** give every new action a suggestion in the app's own interaction profile, then regenerate SteamVR's default binding before locking the Frame binding over it ([cs_rebind.sh](scripts/counter-strike-vr/cs_rebind.sh)).

### No text keyboard inside OpenXR on the Frame

- **Observed:** a native OpenXR app has no system keyboard to call (the Quest builds use Android's); a game's name prompt cannot be answered in the headset (CSVR's multiplayer menu). SteamVR's own keyboard, reachable to OpenVR apps, closes itself when opened for a hidden overlay (see the AvP entry above).
- **Workaround:** write the value from a file or the Steam persona name at launch ([cs_name.py](scripts/counter-strike-vr/cs_name.py)).

### Overlay fallback paths: SetOverlayRaw dies, SetOverlayFromFile leaks, no cross-process textures

- **Observed (Far Cry VR):** `IVROverlay::SetOverlayRaw` stops working for good after about 460 updates (error 23). `SetOverlayFromFile` shows only the first image per path, and each new path leaks about 4.7 MB in `vrcompositor` that is never freed until SteamVR restarts. One process cannot set the texture of another process's overlay (error 12).
- **Workaround:** a native helper process that draws a mirror overlay of its own, copying the game overlay's transform, size, visibility, sort order, bounds, alpha and curvature at about 80 Hz, and feeds it with `SetOverlayTexture` from frames the game writes to a shared file ([tools/far-cry-ovrshim](tools/far-cry-ovrshim/)).
- **Who:** Valve (SteamVR overlay raw and file paths).

### One swapchain per eye ghosts the right eye under reprojection

- **Observed (Quake II VR, OpenGL on zink, SteamVR 2.19.5):** with a separate projection swapchain for each eye, the right eye wobbled and ghosted on head movement whenever frames were reprojected, more with load (Nightmare, 2x supersampling); the left eye was fine. Images read back from the game showed the right eye rendered correctly, so the fault is after submission.
- **Workaround:** submit both eyes from one double-wide swapchain (`imageRect` offsets per eye), as almost every app does. Confirmed in the headset. Who: SteamVR (OpenXR runtime or compositor).

### The two eyes have different vertical extents

- **Observed:** per-eye `XrView` fov on the Frame: left up 0.8629 / down -1.0468 rad, right up 0.8715 / down -1.0381. A 2D overlay drawn at the same pixel row in both eye buffers lands about 1.7 degrees apart vertically, which the eyes cannot fuse (Quake II's HUD needed crossed eyes).
- **Workaround:** position per-eye HUD elements by angle, not by pixel: remap each eye's 2D layer to a common vertical tangent range. Who: expected behaviour; apps that draw HUDs into eye buffers must handle it.

### Per-eye XrCompositionLayerQuad pairs are rejected

- **Observed:** a Proton OpenXR game that submits its 2D panel as two quad layers, `eyeVisibility` LEFT and RIGHT, the right one from slice 1 of an `arraySize=2` swapchain (Unreal Revived VR's menu and HUD), has every such `xrEndFrame` rejected by SteamVR on the Frame: `compositor failed EndFrame()`, `XR_ERROR_POSE_INVALID` (-39), with a unit-length quaternion. The panel shows on the monitor and in theater mode, never in the headset.
- **Workaround:** an implicit OpenXR API layer that shows the LEFT quad to both eyes and drops the RIGHT one ([tools/frame-quadfix](tools/frame-quadfix/)); zero rejected frames afterwards.
- **Who:** Valve (SteamVR's OpenXR compositor on the Frame, or wineopenxr's quad-layer translation).

### Identical full-bounds images to both eyes do not fuse on the Frame

- **Observed:** a mod that presents a 2D screen by submitting the same image to both eyes at full texture bounds (Tribes 2 VR's shell: "no eye crop available - submitting full bounds, image will double") shows doubled menus. The Frame's per-eye projections are wide and mirror-asymmetric: raw tangents left -1.65, right 1.22, top -1.73, bottom 1.17. The same pixel sits at a different angle in each eye, so a shared image can never line up.
- **Workaround for mod authors:** crop each eye from the submitted image using the `GetProjectionRaw` tangents, or render the screen quad per eye with the headset projection, or put 2D screens on an overlay. Headsets with symmetric lenses hide this bug.

### One field-of-view value for two asymmetric eyes: cross-eyed and magnified

- **Observed (Halo MCC VR, Halo 3):** the mod rendered each eye with a symmetric cover sized to that eye's lens (Frame: left 58.8° out / 60.0° down, right 59.4° / 59.5°) but published a single cover value for both eyes: the last eye rendered. The left eye then failed the mod's containment check, every frame fell back to submitting the whole slice at the cover FOV, and the left image was labelled with the right eye's angles. In the headset: cross-eyed, zoomed in, weak depth. ODST, which stores one value per eye, looked right.
- **Workaround for mod authors:** keep one projection per eye all the way to `XrCompositionLayerProjectionView.fov`, or render both eyes with one shared cover wide enough for both lenses (the Halo patch uses the widest native edge of either eye ×1.01) and crop each eye with `imageRect`. Headsets with mirror-symmetric lenses hide the bug ([games/halo-mcc](games/halo-mcc/)).

### A head-locked quad plus another quad is rejected

- **Observed (Halo MCC VR):** frames carrying the projection layer, a world-space crosshair quad and a quad in a `VIEW` reference space (the mod's menu, 1.2 m ahead) were rejected: `XR_ERROR_POSE_INVALID`. Moving the head-locked quad into the projection space alone did not help; leaving the crosshair quad out while the menu is up did. Projection plus one quad of either kind is accepted.
- **Workaround:** the Halo build of the layer ([tools/frame-quadfix/halo](tools/frame-quadfix/halo/), `FRAMEXR_QUAD=norm`) re-expresses `VIEW`-space quads in the projection space and drops the other quads while one is present.
- **Who:** Valve (SteamVR's OpenXR compositor on the Frame).

### A locked custom binding for an older action list loads nothing

- **Observed:** SteamVR matches an app's generated `steam.app.<id>_oculus_touch_N_binding.json` to the app's exact list of actions. After a mod update or an API layer adds actions, SteamVR tries to write a new default, fails on the read-only file, logs `SetXrInputConfig: Loading 0 bindings` and no controller input reaches the app at all.
- **Workaround:** move the old files aside, launch once so SteamVR writes a fresh `_0` default (that launch uses its automatic layout), overwrite that file with the Frame binding and lock it ([watchbind.sh](scripts/halo-mcc/watchbind.sh), [apply-frame-binding.ps1](scripts/halo-mcc/windows/apply-frame-binding.ps1)). Stick clicks belong inside the joystick source (`inputs: { position, click }`).
- **Also seen with nothing changed (Counter-Strike VR, 2026-11-03):** the game, its action list and the locked file were exactly as they were 11 days earlier, when the binding loaded. SteamVR again logged `Unable to write` and `Loading 0 bindings`, with no `attempting to load default config` line after them. The same two passes fixed it ([cs_rebind.sh](scripts/counter-strike-vr/cs_rebind.sh) `nobuild`). The trigger is unknown. Since SteamOS 20261201 this happens on every launch, so locked bindings are no longer used ("The read-only binding trick stopped working").

### SteamVR blanks the world below about 20 fps

- **Observed:** a scene application rendering slower than roughly 20 fps shows a black world while its own menu panels and overlays stay visible and audio keeps playing. It looks like a rendering bug and is a frame-rate problem. Quake VR: Unleashed at 1728x1728 per eye (39 ms a frame) is the reference case.
- **Workaround:** lower the eye resolution until the game holds a rate SteamVR will reproject.
- **Who:** expected compositor behaviour; worth documenting for mod authors.

### SteamVR's keyboard closes itself when opened for a hidden overlay

- **Observed:** `ShowKeyboardForOverlay` on a hidden overlay (the AvP VR port's text entry) opens the keyboard and closes it at once: `KeyboardOpened_Global` then `KeyboardClosed`, with no Done or Back event.
- **Workaround:** detect the close within 3 s and fall back to the mod's own on-screen keyboard ([AVPVR-frame-keyboard.patch](scripts/avp-vr/AVPVR-frame-keyboard.patch)).
- **Who:** Valve.

### `vrcmd --set-settings-string` neither persists nor applies

- **Observed:** selecting a binding with `vrcmd --set-settings-string steam.app.<id>/<key> ...` changes vrserver's in-memory settings only. It is not what vrserver reads when an app connects, and it is gone after a restart.
- **Workaround:** write the per-app section into `~/.config/openvr/config/steamvr.vrsettings` ([vrsettings_bind.py](scripts/common/vrsettings_bind.py)) and restart the VR session with `systemctl --user restart gamescope-session.target`. OpenXR bindings need that restart once; legacy binding files reload per launch after they are selected.
- **Who:** Valve.

### Frame-timing measurements are only valid while the headset is awake

- **Observed:** with the headset asleep SteamVR sets `shouldRender` off; native games skip the eye passes and render only their desktop mirror. Any timing taken then measures the wrong thing. On this tile-based GPU, per-scope GPU timestamp profilers are also unreliable (the first scope absorbs the whole render pass); only frame totals were trustworthy.
- **Who:** documentation; mod authors with built-in profilers.

### Never kill vrserver

- **Observed:** `pkill -9 vrserver` leaves the compositor and headset driver in a state only a full session restart clears. Stop in the Steam menu killed the launch wrapper but left Wine processes alive in the container; the old wineserver then held the prefix lock and the next launch hung in `wineserver -w`. Kill a Proton launch through its systemd scope (`systemctl --user kill --signal=KILL app-steam-app<id>-<pid>.scope`).

## OpenGL on zink and Turnip

### A stale GL error makes SteamVR leak every frame

- **Observed (Counter-Strike VR):** SteamVR's OpenGL path in `vrclient.so` calls `glGetError()` after its own GL calls, so an error the app left in the queue is blamed on SteamVR's call. `xrclient_<exe>.txt` logs `SXR_GL_CHECK: error:0x502 at .../openxr_graphics_gl_openvr.cpp:356 -> glGenTextures( 1, &unTextureId )`, and the "Created remote Vulkan image" and "Scene[...]" lines that a healthy GL session logs never appear. The game still renders, but from then on `xrBeginFrame` and `xrEndFrame` allocate Vulkan command buffers every frame and never free them: about 11 MB/s, three blocks of about 50 KB per frame. After 10 to 15 minutes the headset is several GB into swap and the game slows down. `glFinish` before release and restoring the window swap made no difference.
- **Workaround:** empty the app's GL error queue (a bounded `while (glGetError() != GL_NO_ERROR)`) before `xrBeginFrame`, `xrEndFrame`, `xrAcquireSwapchainImage` and `xrReleaseSwapchainImage` ([cs_port.py](scripts/counter-strike-vr/cs_port.py)). Check any GL port's `xrclient_<exe>.txt` for `SXR_GL_CHECK`; [tools/heap-sampler](tools/heap-sampler/) finds this kind of leak. The October Team Beef Android builds run through Lepton logged the same error, which may be part of why they stayed black.
- **Who:** Valve (SteamVR's OpenXR runtime should clear or ignore errors it did not raise); mod authors in the meantime.

### Finish before releasing a swapchain image

- **Observed:** SteamVR can read an OpenXR swapchain image before zink has finished drawing it. The view jitters, worst when turning the head; a menu panel drawn later in the frame looks fine. Quake II VR showed it on the right eye only (the left was implicitly flushed by the mirror window's swap); Quake VR: Unleashed on both eyes.
- **Workaround:** `glFinish()` immediately before `xrReleaseSwapchainImage` for each eye. `glFlush()` is not enough. The cost is pipelining, so GPU time must stay well under the 13.9 ms frame.
- **Who:** Mesa (zink) or SteamVR's OpenXR runtime; mod authors in the meantime.

### Bindless textures crash the driver

- **Observed:** `GL_ARB_bindless_texture` is advertised, and using it crashed inside `libgallium` while the world shader was compiled (Quake VR: Unleashed).
- **Workaround:** do not use bindless textures even though the extension is listed.
- **Who:** Mesa (zink/Turnip).

### Bloom paints the eyes black

- **Observed:** in Quake VR: Unleashed any bloom amount, even 0.08, turned the eye images black through zink while the game ran at 72 Hz and its menus and hand pointers drew normally. Caught with mirror screenshots with the headset awake. Not traced further.
- **Who:** unknown; the mod's bloom pass or zink.

### Vulkan on Turnip: multi-draw indirect costs about 80 ms a frame

- **Observed:** a Vulkan renderer that batches level geometry into indirect multi-draws (JKXRL, Jedi Academy's `t1_sour`) spent about 80 ms a frame on the Frame's Turnip driver, 10 to 12 fps. The same scene through the renderer's non-indirect path takes about 5 ms at full resolution. Measured with the headset worn from the renderer's own GPU timing.
- **Workaround:** use the non-indirect draw path (`JKXR_NO_MDI=1` in [jk_port.py](scripts/jedi-knight-vr/jk_port.py)).
- **Who:** Mesa (Turnip).

### Vulkan on Turnip: tiled rendering costs 40 to 50 µs per model draw

- **Observed:** in model-heavy scenes (Jedi Outcast's `kejim_post`, 300 to 1,800 model draws a frame) the GPU's normal tiled (GMEM) mode cost 40 to 50 µs per draw, 48 ms a frame. `TU_DEBUG=sysmem` (render straight to memory) brought it to 11 ms (max 98 to 22), but slows a light scene (Academy's `t1_sour`) from 5 to 12 ms.
- **Workaround:** choose the mode per game: sysmem for Outcast, tiled for Academy. Resolution, model detail, GPU skinning and effects made little difference either way.
- **Who:** Mesa (Turnip tile scheduling); renderer authors can batch fewer, larger draws.

### Quad layers honour the texture's alpha

- **Observed:** a menu quad submitted with `XR_COMPOSITION_LAYER_BLEND_TEXTURE_SOURCE_ALPHA_BIT` and menu art with partial alpha showed the world through its dark parts (JKXRL's "green screen" menus). SteamVR applies the alpha as the spec says; other runtimes the port was written against evidently did not.
- **Workaround:** submit the panel opaque.

### SteamVR 2.19.5 honours a zero alpha on quad layers

- **Observed (Red Faction VR, December 2026):** a HUD quad submitted with `XR_COMPOSITION_LAYER_BLEND_TEXTURE_SOURCE_ALPHA_BIT` whose texture alpha was zero everywhere (the engine never writes alpha) showed in October and vanished after the SteamVR 2.19.5 update. The colour was intact; only the alpha was zero.
- **Workaround:** make sure the overlay texture carries real coverage alpha (premultiplied, since no `UNPREMULTIPLIED` flag is set), or submit it opaque.

### Framebuffer limits

- **Observed:** a 3456x3456 8x multisampled framebuffer cannot be allocated (`VR: incomplete multisample framebuffer`, black screen) in Quake II VR's shipped config. 1728x1728 with 2x MSAA works. The limit is the sample count: zink on Turnip reports `GL_MAX_SAMPLES` = 4. Quake II VR now clamps `vr_msaa` to it (2026-12-05).

### SteamOS 20261201 changed the build toolchain

- **Observed:** native rebuilds failed: `/usr/include/openxr` is gone, and glibc now declares C23 math functions such as `rsqrt` under `_GNU_SOURCE` (Quake II VR: `conflicting types for 'rsqrt'`).
- **Workaround:** point builds at an OpenXR SDK include dir (any CMake-fetched OpenXR-SDK copy works); rename clashing helpers. Who: SteamOS image change; nothing to report.

### Steam's session caps Mesa at OpenGL 4.3

- **Observed:** Steam's game session exports `MESA_GL_VERSION_OVERRIDE=4.3` (and the GLSL override). A native port that asks for a 4.6 core context fails with `GLXBadFBConfig`. zink itself offers 4.6.
- **Workaround:** `unset MESA_GL_VERSION_OVERRIDE MESA_GLSL_VERSION_OVERRIDE` in the launch wrapper. Also `SDL_VIDEODRIVER=x11`, since the OpenXR OpenGL binding available is the Xlib/GLX one.

### No single-buffered GLX fbconfig under gamescope

- **Observed:** a port requesting a single-buffered window (q3vr's `SDL_GL_DOUBLEBUFFER 0`) failed with `GLXBadFBConfig`. Request double buffering; the window is only a mirror.

### SteamOS 20261201's zink crashes drawing a world onto a flat menu canvas

- **Observed (Counter-Strike VR):** after the 20261201 update (Mesa 27.0.0-devel git-4e819fcaa2, `libgallium` dated 2026-11-23), the engine crashed within about ten frames whenever a cursor menu was open in a game: a null read at 0x10 inside `libgallium`. With `GALLIUM_THREAD=0` and `mesa_glthread=false` the crash moves onto the game thread, reached from an ordinary `glBindTexture` while drawing world surfaces into the flat menu canvas. The stereo game view, and the canvas with only 2D on it, are fine. No zink or gallium setting avoided it.
- **Workaround:** don't draw 3D into the canvas: clear it and draw only the 2D menu ([cs_port.py](scripts/counter-strike-vr/cs_port.py)).
- **Who:** Mesa (zink), or Valve's SteamOS Mesa build.

### Performance envelope

- The game shares the Adreno 750 with the compositor; budget about 10 ms of GPU per frame at 72 Hz. Quake VR: Unleashed measured about 4.6 ms per megapixel plus 4.5 ms fixed, and no setting other than resolution moved it. The recommended 1728x1728 per eye is beyond heavy fragment shaders; 72 Hz held at about 650x650 per eye for that game.

## Proton and FEX

### wineopenxr has no OpenGL graphics binding

- **Observed:** an OpenGL game using OpenXR dies at `wine_xrCreateSession Unhandled graphics binding type: 1000023000` (`XR_TYPE_GRAPHICS_BINDING_OPENGL_WIN32_KHR`). Only D3D11, D3D12 and Vulkan sessions are bridged. All the Quake ports and AvP VR hit this.
- **Who:** Valve (Proton's wineopenxr). Affected games were rebuilt natively instead.

### The container imports only SteamVR's ARM64 OpenXR runtime

- **Observed:** a sideloaded x86-64 OpenXR game runs flat: `Failed to load OpenXR 1 runtime for x86_64-linux-gnu from /opt/steamvr/steamxr_linux64.json: Unable to open "/opt"`. `XR_RUNTIME_JSON` and a symlinked `active_runtime.x86_64.json` did not help.
- **Who:** Valve (pressure-vessel / SteamVR runtime import).

### A Proton update rebuilds every prefix on the next launch, which looks like a hang

- **Observed (Proton Experimental ARM64, 11.0-20261203b):** the first launch of each GZDoom VR shortcut after the update spent over 30 seconds updating its prefix under FEX before SteamVR saw the game; Heretic VR was stopped at 33 s as hung. The next launch reached SteamVR in 20 s. Half-Life 2: VR Mod took 150 s on its first launch after the SteamOS 20261201 update.
- **Workaround:** after a Proton update, launch each Proton title once and wait it out, or run `scripts/common/vr_sweep.sh` over every VR entry. Who: expected Proton behaviour; the cost is FEX.

### `SetSkyboxOverride` with OpenGL textures asserts in the ARM64 vrclient bridge

- **Observed:** `fixme:vrclient:set_skybox_override_init Conversion for type 1 is not supported.` followed by `err:msvcrt:_wassert (L"!status",L"../src-vrclient/vrcompositor_manual.c",2264)` and the game dies. Type 1 is `TextureType_OpenGL`. Proton 11.0 (ARM64) asserts; Proton Experimental (ARM64) accepts the call. Ordinary OpenGL eye submits work in both. Seen in Doom 3 BFG VR (Windows build) and Half-Life: VR Mod. The same call also crashed the native ARM64 vrclient, so Doom 3 BFG VR's native build skips it.
- **Who:** Valve (Proton 11 vrclient should return an error, as Experimental does). The two log lines plus the two games are a complete bug report.

### SelacoVR's Windows build dies in a C++ exception at startup

- **Observed:** under Proton Experimental (ARM64) the engine starts, finds its ipk3 and mods, opens OpenAL, then throws a C++ exception ending in `STATUS_NONCONTINUABLE_EXCEPTION` about four seconds in, with `+vr_mode 0` as much as in VR. No crash dialog; `-stdout` prints nothing through Wine; only `WINEDEBUG=+seh,+process` in a Proton log shows it. Not reproduced natively (the native ARM64 build works), so it is the engine under FEX.
- **Who:** FEX or Proton; the mod runs natively instead.

### Harmony patches on Unity native methods recurse forever under FEX

- **Observed:** a BepInEx mod that Harmony-patches Unity native setters (`Transform.set_*_Injected`, `GameObject.set_tag`, `Camera.ResetProjectionMatrix`) overflows the main thread's stack right after SteamVR initialises (DUSK HD VR, Hollow Knight VR, Circuit Superstars VR; all three use the UnityVR_Bepinex core).
- **Workaround:** strip those patches from the plugin when the mod's features do not need them.
- **Who:** FEX (and Harmony's native-method patching). `WINEDEBUG=+seh` alone also overflows Mono's stack under FEX.

### Windows kernel drivers are out of reach

- **Observed:** a mod that drives the game through a virtual Xbox pad via the ViGEmBus driver never produces input, because Proton cannot load the driver. Unity additionally ignores an XInput device unless a real game-controller device exists in the prefix.
- **Workaround:** a `ViGEmClient.dll` and `xinput1_3.dll` pair that share pad state in memory, plus an idle Linux uinput Xbox 360 pad so Wine reports a device ([games/dusk-hd-vr](games/dusk-hd-vr/)).

### Steam Input's virtual pad takes XInput slot 0 through Wine's xinput1_4

- **Observed:** a Rewired-based Unity game (Circuit Superstars VR) loads Wine's own `xinput1_4.dll`, where Steam Input's virtual pad for the shortcut enumerates first, so a second pad provided through an `xinput1_3.dll` shim (Unity's native layer) lands in slot 1 and the game seats the player at pad 2. Steam Input's pad also goes quiet once SteamVR takes the Frame controllers.
- **Workaround:** serve the shim under every XInput name (`xinput1_1`, `xinput1_2`, `xinput1_3`, `xinput1_4`, `xinput9_1_0`) with matching `WINEDLLOVERRIDES`, so the game sees one pad in slot 0 ([cs_xinput14.sh](scripts/circuit-superstars-vr/cs_xinput14.sh)).

### Steam hides a mod's virtual Xbox pad and shows the game its own silent one

- **Observed (Steam client, December 2026):** a launch wrapper that creates a uinput Xbox 360 pad (045e:028e) for the game to read (DUSK HD VR's `uinput_pad`) gets claimed by Steam Input as a physical controller. Steam's `SDL_GAMECONTROLLER_IGNORE_DEVICES` list, passed to the game, includes 045e:028e, so Proton shows the game only Steam Input's virtual pad (28de:11ff), which goes quiet once SteamVR has the Frame controllers. The game sees a controller and gets no input. Raw input in the prefix showed `HID#VID_045E&PID_028E&IG_00#045E&028E&00000000000011FF28DE` (Steam's pad) and not the mod's.
- **Workaround:** in the wrapper, `export SDL_GAMECONTROLLER_IGNORE_DEVICES=0x28de/0x11ff SDL_GAMECONTROLLER_ALLOW_STEAM_VIRTUAL_GAMEPAD=0` and unset `SDL_GAMECONTROLLER_IGNORE_DEVICES_EXCEPT`; the prefix then lists the mod's pad instead ([duskhdvr-launch.sh](scripts/dusk-hd-vr/duskhdvr-launch.sh)).
- **Related, Source engine:** with Steam's virtual pad present, Left 4 Dead 2 had `joystick 1` set and waited for a pad button on its first dialog; `-nojoy` on the VR launch line keeps it on mouse and keyboard menus, which the VR mod drives.

### UnityVR_Bepinex mods without a VR-to-pad bridge

- **Observed:** older UnityVR_Bepinex cores have no `vrControllersSupport`; a mod built on one (Circuit Superstars VR) is gamepad-only and gets no input from the Frame controllers once SteamVR owns them. A BepInEx plugin that copies the mod's SteamVR action set onto a ViGEm pad every frame bridges it ([FrameVR_CS.cs](scripts/circuit-superstars-vr/FrameVR_CS.cs)). The mod's `UpdateSpeedHaptics` also throws a NullReferenceException every frame without a bHaptics vest; log noise only.

### ARM64 runtime DLLs in the prefix

- **Observed:** Proton's prefix ships ARM64 builds of `vcruntime140_1.dll` and friends. An x86-64 mod DLL or helper exe that imports them fails to load (Borderlands VR, Deus Ex HR VR). Proton never ships `mfc140u.dll` at all (Metal: Hellsinger VR's Razer plugin).
- **Workaround:** an x86-64 copy beside the executable, which Wine resolves first.

### Install scripts that overwrite the prefix's runtime

- **Observed:** Halo MCC's Steam install script runs the Easy Anti-Cheat setup, whose bundled Visual C++ redistributable writes Microsoft x86-64 runtime DLLs into `system32`. Wine then cannot boot the prefix (`Loading library ucrtbase.dll ... failed (error c000007b)`), and every launch dies in three seconds. "Verify integrity" can reapply it.
- **Who:** Valve (Proton on ARM64 should protect its ARM64 system DLLs from x86-64 redistributables).

### Wine's DirectSound3D pans sources below ear level hard left

- **Observed (Red Faction, Proton Experimental ARM64):** with DirectSound3D on, enemy dialogue came only from the left ear and nothing was directional. Wine pans a 3D buffer by the angle between the listener's left vector and the source and negates that angle when the source is below the listener, which clamps the pan to full left; voices are emitted below the camera. Reasoned from Wine's pan code, not traced.
- **Workaround:** turn DS3D off so the game pans in software (Red Faction: `rf_patch.py` clears the DS3D flag after device init). Who: Wine (`dlls/dsound/sound3d.c`).

### Wine's built-in d3dcompiler_47 rejects SV_ClipDistance

- **Observed:** a game that compiles HLSL at runtime through `d3dcompiler_47` (Unreal Revived's D3D12 renderer, `Scene.vert`) gets a failed compile from Wine's built-in vkd3d-shader on `SV_ClipDistance`, then crashes dereferencing the missing shader right after the VR session begins.
- **Workaround:** Microsoft's x64 `d3dcompiler_47.dll` from a Windows installation next to the exe with `WINEDLLOVERRIDES=d3dcompiler_47=n,b`. The DLL is Microsoft's and is not redistributed here.
- **Who:** Wine / vkd3d-shader.

### Inno Setup "x64compatible" installers refuse Proton's ARM64 prefix

- **Observed:** an installer with `ArchitecturesAllowed=x64compatible` asks Windows which machine types it can run; Proton's ARM64 Wine answers "x86 and Arm64" even with the prefix set to Windows 11, so setup quits with "does not support the version of Windows" (Unreal Revived 0.9.0). Installers whose work is done in PowerShell scripts cannot run in the prefix either.
- **Workaround:** run the installer on a Windows PC with the same target paths the prefix uses, copy the result into the prefix, then remove it on the PC.
- **Who:** Wine (reporting x64 emulation capability on ARM64).

### Games that rewrite their own graphics settings turn a mod's stereo off

- **Observed:** Deus Ex: Human Revolution DC writes its graphics registry (`[Software\Eidos\Deus Ex: HRDC\Graphics]`) back to its own values whenever options are saved: `StereoMode 0`, `VSync 1`, `AA 5`. The DeusExHRVR mod then never produces its shared eye pair and its helper process quits after about 20 seconds, so VR stops working silently days after a successful install.
- **Workaround:** set the mod's values in a launch wrapper on every start ([dx_mode.py](scripts/deus-ex-hr-vr/dx_mode.py)); that wrapper is also where a flat/VR split belongs.

### Engines that leave a crash flag open a dialog nobody can see

- **Observed:** Unreal 227 leaves `System64\Running.ini` after a crash and opens a "not shut down properly" recovery dialog at the next start, invisible in VR. A launch wrapper that deletes the file first avoids it.

### Wine debug logging inside a custom DXVK build can corrupt registers

- **Observed:** fholger's DXVK fork for Far Cry VR crashed at device creation under Proton: its Wine debug-output logging (`__wine_dbg_output`) clobbers ESI in that MSVC build, so `vkGetInstanceProcAddr` became a module handle. `DXVK_LOG_LEVEL=none` avoids the logging path. Noted because the symptom looks like a Frame or FEX problem and is not one.

### Mods that patch Direct3D in memory need x86-64 DXVK

- **Observed:** a VR mod using MinHook to patch `d3d11.dll` crashes with exception `C000001D` (illegal instruction): Proton ARM64's DXVK is a native ARM64 library and the mod writes x86-64 trampolines into it (Halo MCC VR).
- **Workaround:** copy Proton's x86-64 DXVK (`dxgi.dll`, `d3d11.dll`, `d3d10core.dll`) beside the game exe.

### Proton's 32-bit vrclient asserts on Vulkan overlay textures

- **Observed:** a 32-bit OpenVR game that gives `IVROverlay::SetOverlayTexture` a Vulkan texture (Far Cry VR's CryVR, whose DXVK fork draws the HUD and menus on overlays) is aborted by Proton's i386 vrclient bridge: `vroverlay_manual.c:465 !status`. Eye textures submit fine; only the overlay path asserts.
- **Workaround:** a proxy `openvr_api.dll` that intercepts the call, reads the image back asynchronously and hands it to a native helper ([tools/far-cry-ovrshim](tools/far-cry-ovrshim/)).
- **Who:** Valve (Proton's vrclient, i386 overlay texture conversion).

### Proton's 32-bit vrclient overruns on `GetFrameTimings` with many records

- **Observed (Proton 11.0 ARM64, SteamVR 2.18.2):** a 32-bit OpenVR game calling `IVRCompositor::GetFrameTimings(buffer, 90)` disappears with no crash dialog (Max Payne VR, after each of the mod's ten-second performance reports). With `PROTON_LOG=1`: `handle_syscall_fault code=c0000005` on the game's main thread, a write just past the end of Wine's system-call stack, then `err:virtual:virtual_setup_exception nested exception on signal stack`. The faulting `memcpy` is called from SteamVR's native `/opt/steamvr/bin/linuxarm64/vrclient.so` and the registers show 90 records of 192 bytes: the bridge's converted buffer is smaller than the request.
- **Workaround:** stop the game asking (a three-byte patch in [scripts/max-payne-vr/mp1vr_patch_asi.py](scripts/max-payne-vr/mp1vr_patch_asi.py)).
- **Who:** Valve (Proton's i386 vrclient, struct conversion for `Compositor_FrameTiming` arrays).

### `SuspendThread` sampling of the game thread leaves it suspended under Wine on FEX

- **Observed:** a mod that samples its own main thread with `SuspendThread` / `GetThreadContext` / `ResumeThread` about 800 times a second (Max Payne VR's load profiler, active during every loading screen) hangs the game: the main thread stays in `readv` (syscall 65) on Wine's suspend pipe and never resumes. It survived one profiled load and froze on the next, so it is a race.
- **Workaround:** disable the sampler (same script). **Who:** Wine/FEX (suspend and resume racing at this rate), and mod authors: make profilers opt-in.

### The mod-hook check `VirtualQuery` fails on engine code pages

- **Observed:** under Proton on FEX, `VirtualQuery` reports some code pages of 32-bit game modules as read-only or copy-on-write without the execute bit. A mod that validates hook targets that way skips its hooks (Max Payne 2 VR stays in theater mode).
- **Workaround:** a forwarding `kernel32` facade that answers from the PE section headers ([games/max-payne-2-vr](games/max-payne-2-vr/)). **Who:** Wine/FEX; mod authors can check section headers instead of page protection.

### 32-bit OpenXR works through the i386 wineopenxr

- **Observed:** Proton Experimental (ARM64) ships an i386 wineopenxr, and 32-bit OpenXR games on Direct3D 11 reach SteamVR through it (F.E.A.R. VR, Red Faction VR). Red Faction VR's own README calls SteamVR unsupported because Windows SteamVR has no 32-bit OpenXR runtime; on the Frame it works.

### Easy Anti-Cheat

- **Observed:** EAC's Wine module (`easyanticheat_wine_x64.eac`) is only served for games whose publisher enabled Linux support; without it the game treats anti-cheat as missing and exits quietly (Dragon Ball FighterZ). Games with EAC integrity certificates fail their own startup check ten seconds in with a stubbed `NtRaiseHardError` (Breachers). Proton's EAC runtime does not engage under ARM64 Proton either way.
- **Who:** publishers; Epic.

### TribesNext's Ruby login helper page-faults under FEX

- **Observed:** TribesNext RC2a authenticates Tribes 2 through `rubyintersect.dll` and `msvcrt-ruby190.dll`. Under FEX the Ruby runtime page-faults, the TribesNext scripts then report an unpatched exe, and no account can log in. `-nologin` gives the offline shell only. The TribesNext 20250922 preview (native authentication, advertised Wine support) is untried.

### No readable depth under zink for depth-stereo mods

- **Observed:** a mod mode that reconstructs stereo from the depth buffer (Tribes 2 VR's `stereoMode 2`) finds no usable depth from this OpenGL 1.x-era engine under zink. Per-eye rendering modes are the only option.

### No .NET or Wine Mono in the Proton prefix

- **Observed:** a .NET Framework launcher dies at once with `err:mscoree:load_mono Could not load Mono into this process` (Breachers). UEVR needed the .NET 6 Desktop runtime installed per prefix.

### Steam strips backslashes from launch options

- **Observed:** a Windows path in Launch Options loses its backslashes, in a game's launch options and in a non-Steam shortcut's (Tribes 2 VR's launcher received `C:DynamixTribes2GameDataTribes2.exe`). Anything that needs one (`PROTON_REMOTE_DEBUG_CMD`, DLL overrides with paths, an exe path argument) has to go through a wrapper script that adds it: `/home/steamos/script %command%`.

### Steam's launch prompts do not show in the headset

- **Observed:** a game with several launch entries makes Steam wait on a "which one?" picker and then an interstitial notice (`LaunchApp waiting for user response to ShowLaunchOption`), and neither surfaces in VR, so the game sits at "Launching". `steam steam://launch/<appid>/<entry>` skips the picker and `SteamClient.Apps.ContinueGameAction(<id>)` through the client's debug port answers the notice.

### Steam downloads stall while the headset sleeps

- **Observed:** Steam downloads only in bursts while the headset is asleep (its radio naps), and `appmanifest` `BytesDownloaded` stays 0 until the download commits, so progress looks stuck. Keep the headset awake for large downloads.

### Proton's native OpenXR setup reads `XR_RUNTIME_JSON` too

- **Observed:** setting `XR_RUNTIME_JSON` for a Windows OpenXR game (to point at a mod's own runtime) also redirects Proton's wineopenxr registration and Direct3D 11 support disappears (F.E.A.R. VR). Leave it unset. Wine also looks "elevated" to the OpenXR loader, which then ignores `XR_RUNTIME_JSON` for 32-bit apps; registering the runtime under `Software\Wow6432Node\Khronos\OpenXR\1` in the prefix registry works instead (BioShock VR).

### Strict OpenXR extension dependencies

- **Observed:** SteamVR on the Frame advertises `XR_FB_foveation` and enforces its spec dependency: `xrCreateInstance error: attempted to enable XR_FB_foveation without enabling required XR_FB_swapchain_update_state`. Unity OpenXR plugin 1.14 games (Snapshot VR) request the former without the latter and fall back to a flat window. Unity fixed it in plugin 1.15.
- **Workaround:** an implicit OpenXR API layer that appends the dependency ([install-snapshotvr-fovfix.sh](scripts/snapshot-vr/install-snapshotvr-fovfix.sh)).
- **Who:** game developers (upgrade the plugin); Valve could relax the check.

## Native ARM64 builds

- `/usr/lib/libopenxr_loader.a` is a 14 KB stub, and `sdl2-config --libs` puts `-L/usr/lib` first, so `-lopenxr_loader` links the stub and every `xr*` symbol is undefined. CMake's `find_library` picks the same archive (JKXRL). Link `/opt/steamvr/bin/linuxarm64/libopenxr_loader.so` by full path with an rpath, or pass it as `OPENXR_LOADER_LIBRARY`.
- The system OpenXR headers are 1.1.40; projects needing newer extensions bring their own.
- GCC 15 defaults to C23: `true`/`false` are keywords, K&R prototypes and implicit `int` are errors. `-std=gnu99` or `-std=gnu17`, `-fcommon`, `-fpermissive` get old engines compiling.
- A plain `inline` function used from another translation unit links on MSVC and not on GNU C99 (no external definition); RealRTCW's game module loaded with an undefined symbol and the campaign died on "VM_Create on game failed". Check every module with `ldd -r x.so | grep 'undefined symbol'`.
- ELF symbol interposition: a game executable that exports symbols its plugin `.so` also defines (Quake II's `R_SetMode`) needs `-Wl,-Bsymbolic` on the modules, or the module calls the executable's copy.
- ARM's `char` is unsigned; `-fsigned-char` fixed garbled GUI text in Doom 3 BFG VR.
- `ptrace` attach is blocked for games; run the game under gdb from inside its launch wrapper instead.
- Linux truncates process names to 15 characters (`RealRTCW.aarch6`); use `pkill -f` with the full name.
- The headset has no Python Pillow, which several ports' setup scripts want for menu art and weapon-wheel icons; the games work without it.
- Quest ports assume Android: an EGL/OpenGL ES session, an Android start-up hook that creates the OpenXR instance, a mobile renderer forced in VR, haptics through an Android service, files under `/sdcard`. Each needs a desktop equivalent (CSVR's port script is the template). Out-of-bounds reads that were harmless on Android can crash here (CSVR's model lookup).
- A SteamOS update can replace a shared library with a new soname, and a native build linked against the old one stops starting: SteamOS 20261201 swapped `libFLAC.so.12` for `libFLAC.so.14` and Quake VR: Unleashed died at load. Rebuild from the same build directory. After each update, `ldd <binary> | grep 'not found'` over every native build finds these before a launch does.
- `gitlab.xiph.org` has answered 502 for days; the libogg, opusfile and vorbis submodules are available at the same commits from the `github.com/xiph` mirrors.
