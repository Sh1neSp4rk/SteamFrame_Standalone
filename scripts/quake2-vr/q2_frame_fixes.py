# License note: the replacement source fragments in this file derive from GameOrDie007/Quake-II-PCVR (Yamagi Quake II,
# Team Beef Quake2Quest), GPL-2.0, and are offered under that same license. The rest of this repository is MIT.
"""Steam Frame fixes for Quake II VR, applied after q2_port.py (2026-12-05). Idempotent.
Usage: python3 -I q2_frame_fixes.py <repo dir>
- teambeef rsqrt renamed tb_rsqrt (glibc 2.42 declares a C23 rsqrt)
- vr_msaa clamped to GL_MAX_SAMPLES (zink/Turnip: 4; 8 left the eye framebuffer incomplete, no VR session)
- right stick up/down switches weapons even with the grip weapon wheel on; stick-down item wheel off
- HUD aligned vertically per eye (the Frame's eyes have different vertical extents: ~1.7 deg mismatch)
- both eyes submitted from one double-wide swapchain (per-eye swapchains ghosted the right eye under load);
  Q2_PER_EYE_SWAPCHAINS=1 restores the old path"""
import os, re, sys
ROOT = sys.argv[1]

def src(rel):
    return os.path.join(ROOT, rel)

# rsqrt -> tb_rsqrt
for rel in ("src/vr/teambeef/mathlib.h", "src/vr/teambeef/mathlib.c"):
    s = open(src(rel)).read()
    t = re.sub(r"(?<!tb_)\brsqrt\b", "tb_rsqrt", s)
    if t != s:
        open(src(rel), "w").write(t); print("patched", rel)

def fix_msaa():
    p = src("src/vr/vr_surface.c")
    s = open(p).read()
    old = "\t\telse if (samples > 8)\n\t\t{\n\t\t\tsamples = 8;\n\t\t}\n\n\t\tfb->Samples = (samples > 1) ? samples : 0;"
    new = ("\t\telse\n\t\t{\n"
           "\t\t\t/* Frame: zink on Turnip allows 4; asking for 8 left the framebuffer incomplete and\n"
           "\t\t\t   the session never started (flat, black theatre view). Clamp to the driver. */\n"
           "\t\t\tGLint maxSamples = 4;\n"
           "\t\t\tglGetIntegerv(GL_MAX_SAMPLES, &maxSamples);\n"
           "\t\t\tif (maxSamples < 1) maxSamples = 1;\n"
           "\t\t\tif (samples > maxSamples)\n\t\t\t{\n"
           "\t\t\t\tCom_Printf(\"VR: vr_msaa %d is above this driver's %d, using %d\\n\", samples, (int)maxSamples, (int)maxSamples);\n"
           "\t\t\t\tsamples = maxSamples;\n\t\t\t}\n\t\t}\n\n"
           "\t\tfb->Samples = (samples > 1) ? samples : 0;")
    if "GL_MAX_SAMPLES, &maxSamples" in s:
        print("already")
    else:
        assert s.count(old) == 1
        s = s.replace(old, new, 1)
        if "#define GL_MAX_SAMPLES" not in s and "GL_MAX_SAMPLES" not in (open("/usr/include/GL/glext.h").read() if os.path.exists("/usr/include/GL/glext.h") else ""):
            s = s.replace("#include <GL/gl.h>\n", "#include <GL/gl.h>\n#ifndef GL_MAX_SAMPLES\n#define GL_MAX_SAMPLES 0x8D57\n#endif\n", 1)
        open(p, "w").write(s)
        print("patched")

fix_msaa()

def fix_weapon():
    p = src("src/vr/teambeef/VrInputDefault.c")
    s = open(p).read()
    if "Frame: stick switches weapons" in s:
        print("already")
    else:
        old1 = ("                    } else if ((primaryJoystickNew.y < -0.9f) &&\n"
                "                               !(secondaryJoystickNew.y < -0.9f)) {")
        new1 = ("                    } else if (0 && (primaryJoystickNew.y < -0.9f) && /* Frame: stick switches weapons; items stay on the left d-pad */\n"
                "                               !(secondaryJoystickNew.y < -0.9f)) {")
        old2 = "\t\t\t\tif (!itemSwitched && vr_use_wheels->value == 0) {"
        new2 = "\t\t\t\tif (!itemSwitched && !draw_item_wheel) { /* Frame: stick switches weapons even with the grip wheel on */"
        assert s.count(old1) == 1 and s.count(old2) == 1, (s.count(old1), s.count(old2))
        s = s.replace(old1, new1, 1).replace(old2, new2, 1)
        open(p, "w").write(s)
        print("patched")

fix_weapon()

def fix_hudv():
    p = src("src/client/refresh/gl1/gl1_main.c")
    s = open(p).read()
    marker = "Frame: per-eye vertical HUD alignment"
    old = ("\tglViewport(x, y, w, h);\n\tglMatrixMode(GL_PROJECTION);\n\tglLoadIdentity();\n"
           "\tglOrthof(0, vid.width, vid.height, 0, -99999, 99999);\n\tglMatrixMode(GL_MODELVIEW);\n"
           "\tglLoadIdentity();\n\tglDisable(GL_DEPTH_TEST);\n\tglDisable(GL_CULL_FACE);\n\tglDisable(GL_BLEND);\n"
           "\tglEnable(GL_ALPHA_TEST);\n\tglColor4f(1, 1, 1, 1);\n}")
    new = ("\tglViewport(x, y, w, h);\n\tglMatrixMode(GL_PROJECTION);\n\tglLoadIdentity();\n"
           "\t{\n"
           "\t\t/* " + marker + ": the HUD code offsets each eye horizontally to its optical\n"
           "\t\t   centre but not vertically. The Frame's eyes have different vertical extents\n"
           "\t\t   (up/down tangents differ by ~0.01 rad), so the same row was ~1.7 degrees apart\n"
           "\t\t   between the eyes and the HUD could not be fused. Shift this eye's 2D layer so a\n"
           "\t\t   row means the same angle in both eyes (the average of the two). */\n"
           "\t\tfloat dy = 0.0f;\n"
           "\t\tif (gl_state.stereo_mode == STEREO_OPENXR && gl_state.camera_separation != 0 &&\n"
           "\t\t\tgl1_openxr_fov_up[0] && gl1_openxr_fov_up[1] && gl1_openxr_fov_down[0] && gl1_openxr_fov_down[1])\n"
           "\t\t{\n"
           "\t\t\tconst int eye = gl_state.camera_separation < 0 ? 0 : 1;\n"
           "\t\t\tfloat u = gl1_openxr_fov_up[eye]->value, d = gl1_openxr_fov_down[eye]->value;\n"
           "\t\t\tfloat ua = 0.5f * (gl1_openxr_fov_up[0]->value + gl1_openxr_fov_up[1]->value);\n"
           "\t\t\tfloat da = 0.5f * (gl1_openxr_fov_down[0]->value + gl1_openxr_fov_down[1]->value);\n"
           "\t\t\tif (u - d > 0.001f && ua - da > 0.001f)\n"
           "\t\t\t{\n"
           "\t\t\t\t/* a 2D row r sits at tan ua - r/H*(ua-da) in the average eye; in this eye that\n"
           "\t\t\t\t   tan is at row (u - t)/(u - d)*H. Linear in r: r' = a*r + b. */\n"
           "\t\t\t\tfloat a = (ua - da) / (u - d);\n"
           "\t\t\t\tfloat b = (u - ua) / (u - d) * vid.height;\n"
           "\t\t\t\t/* ortho maps row r' -> NDC; solve for the top/bottom that put r at r' */\n"
           "\t\t\t\tfloat top = -b / a, bottom = (vid.height - b) / a;\n"
           "\t\t\t\tglOrthof(0, vid.width, bottom, top, -99999, 99999);\n"
           "\t\t\t\tdy = 1.0f;\n"
           "\t\t\t}\n"
           "\t\t}\n"
           "\t\tif (dy == 0.0f)\n"
           "\t\t{\n"
           "\t\t\tglOrthof(0, vid.width, vid.height, 0, -99999, 99999);\n"
           "\t\t}\n"
           "\t}\n"
           "\tglMatrixMode(GL_MODELVIEW);\n"
           "\tglLoadIdentity();\n\tglDisable(GL_DEPTH_TEST);\n\tglDisable(GL_CULL_FACE);\n\tglDisable(GL_BLEND);\n"
           "\tglEnable(GL_ALPHA_TEST);\n\tglColor4f(1, 1, 1, 1);\n}")
    if marker in s:
        print("already")
    else:
        assert s.count(old) == 1, s.count(old)
        s = s.replace(old, new, 1)
        open(p, "w").write(s)
        print("patched")

fix_hudv()

def fix_wide():
    p = src("src/vr/vr_surface.c")
    s = open(p).read()

    def rep(old, new, count=1):
        nonlocal s
        if s.count(old) != count:
            raise SystemExit("PATCH FAILED (%d): %r" % (s.count(old), old[:80]))
        s = s.replace(old, new)

    if "Frame: double-wide" in s:
        print("wide already present"); return

    # 1. state
    rep("\tq2xrFramebuffer Menu;\t\t/* vr_menu_in_world 2: the menu's own layer */\n",
        "\tq2xrFramebuffer Menu;\t\t/* vr_menu_in_world 2: the menu's own layer */\n"
        "\tq2xrFramebuffer Wide;\t\t/* Frame: double-wide swapchain, both eyes side by side */\n")
    rep("static qboolean\nq2xrFramebuffer_Create(q2xrFramebuffer *fb, int width, int height)\n{",
        "static qboolean q2xrSwapchainOnly = false;\t/* Frame: double-wide - no engine render target */\n"
        "static qboolean q2xrUseWide = true;\n\n"
        "static qboolean\nq2xrFramebuffer_Create(q2xrFramebuffer *fb, int width, int height)\n{")
    # 2. swapchain-only creation stops after the resolve framebuffers
    rep("\t/*\n\t * The target the engine renders into. One per eye is enough, because it is\n",
        "\tif (q2xrSwapchainOnly)\n\t{\n\t\tCom_Printf(\"VR: double-wide swapchain ready\\n\");\n\t\treturn true;\n\t}\n\n"
        "\t/*\n\t * The target the engine renders into. One per eye is enough, because it is\n")
    # 3. create / destroy alongside the eyes
    rep("\tfor (eye = 0; eye < NUM_EYES; ++eye)\n\t{\n\t\tif (!q2xrFramebuffer_Create(&gApp.Eye[eye], gApp.Width, gApp.Height))\n\t\t{\n\t\t\treturn false;\n\t\t}\n\t}\n",
        "\tfor (eye = 0; eye < NUM_EYES; ++eye)\n\t{\n\t\tif (!q2xrFramebuffer_Create(&gApp.Eye[eye], gApp.Width, gApp.Height))\n\t\t{\n\t\t\treturn false;\n\t\t}\n\t}\n\n"
        "\t/* Frame: double-wide - one swapchain for both eyes. */\n"
        "\t{\n\t\tconst char *perEye = getenv(\"Q2_PER_EYE_SWAPCHAINS\");\n"
        "\t\tq2xrUseWide = !(perEye && perEye[0] == '1');\n"
        "\t\tif (q2xrUseWide)\n\t\t{\n"
        "\t\t\tq2xrSwapchainOnly = true;\n"
        "\t\t\tif (!q2xrFramebuffer_Create(&gApp.Wide, gApp.Width * NUM_EYES, gApp.Height))\n\t\t\t{\n"
        "\t\t\t\tCom_Printf(\"VR: no double-wide swapchain - per-eye swapchains\\n\");\n"
        "\t\t\t\tmemset(&gApp.Wide, 0, sizeof(gApp.Wide));\n\t\t\t\tq2xrUseWide = false;\n\t\t\t}\n"
        "\t\t\tq2xrSwapchainOnly = false;\n\t\t}\n"
        "\t\tCom_Printf(\"VR: eye submission: %s\\n\", q2xrUseWide ? \"one double-wide swapchain\" : \"one swapchain per eye\");\n"
        "\t}\n")
    rep("\tq2xrFramebuffer_Destroy(&gApp.Menu);\n\tq2xrWasUsingMenuLayer = false;\n",
        "\tq2xrFramebuffer_Destroy(&gApp.Menu);\n\tq2xrFramebuffer_Destroy(&gApp.Wide);\n\tq2xrWasUsingMenuLayer = false;\n")

    # 4. the eye loop
    rep("\teyeCount = screenLayer ? 1 : NUM_EYES;\n\n\tfor (eye = 0; eye < eyeCount; ++eye)\n\t{\n\t\tq2xrFramebuffer *fb = &gApp.Eye[eye];\n\n\t\tif (!q2xrFramebuffer_Acquire(fb))\n\t\t{\n\t\t\tcontinue;\n\t\t}\n",
        "\teyeCount = screenLayer ? 1 : NUM_EYES;\n\n"
        "\t/* Frame: double-wide - acquire the shared image once for both eyes. */\n"
        "\tqboolean wide = q2xrUseWide && !screenLayer && gApp.Wide.Handle != XR_NULL_HANDLE;\n"
        "\tqboolean wideAcquired = wide && q2xrFramebuffer_Acquire(&gApp.Wide);\n\n"
        "\tfor (eye = 0; eye < eyeCount; ++eye)\n\t{\n\t\tq2xrFramebuffer *fb = &gApp.Eye[eye];\n\n"
        "\t\tif (wide ? !wideAcquired : !q2xrFramebuffer_Acquire(fb))\n\t\t{\n\t\t\tcontinue;\n\t\t}\n")
    rep("\t\tq2xrFramebuffer_Resolve(fb);\n\t\tgl.BindFramebuffer(GL_FRAMEBUFFER, 0);\n\n\t\t/*\n\t\t * Whichever eye",
        "\t\tif (wide)\n\t\t{\n"
        "\t\t\t/* Frame: double-wide - resolve into this eye's half of the shared image. */\n"
        "\t\t\tglDisable(GL_FRAMEBUFFER_SRGB);\n"
        "\t\t\tgl.BindFramebuffer(GL_READ_FRAMEBUFFER, fb->MsaaFrameBuffer);\n"
        "\t\t\tgl.BindFramebuffer(GL_DRAW_FRAMEBUFFER, gApp.Wide.FrameBuffers[gApp.Wide.Index]);\n"
        "\t\t\tgl.BlitFramebuffer(0, 0, fb->Width, fb->Height,\n"
        "\t\t\t\t\teye * fb->Width, 0, (eye + 1) * fb->Width, fb->Height,\n"
        "\t\t\t\t\tGL_COLOR_BUFFER_BIT, GL_NEAREST);\n"
        "\t\t\tgl.BindFramebuffer(GL_READ_FRAMEBUFFER, 0);\n"
        "\t\t\tgl.BindFramebuffer(GL_DRAW_FRAMEBUFFER, 0);\n"
        "\t\t}\n\t\telse\n\t\t{\n\t\t\tq2xrFramebuffer_Resolve(fb);\n\t\t}\n"
        "\t\tgl.BindFramebuffer(GL_FRAMEBUFFER, 0);\n\n\t\t/*\n\t\t * Whichever eye")
    rep("\t\t\tif (eye == mirrorEye && vr_mirror != NULL && vr_mirror->value != 0)\n\t\t\t{\n\t\t\t\tq2xrFramebuffer_Mirror(fb);\n\t\t\t}\n",
        "\t\t\tif (wide)\n\t\t\t{\n"
        "\t\t\t\t/* Frame: double-wide - the mirror shows the left half (left eye). */\n"
        "\t\t\t\tif (eye == 0 && vr_mirror != NULL && vr_mirror->value != 0)\n\t\t\t\t{\n"
        "\t\t\t\t\tq2xrFramebuffer half = gApp.Wide;\n\t\t\t\t\thalf.Width = fb->Width;\n"
        "\t\t\t\t\tq2xrFramebuffer_Mirror(&half);\n\t\t\t\t}\n\t\t\t}\n"
        "\t\t\telse if (eye == mirrorEye && vr_mirror != NULL && vr_mirror->value != 0)\n\t\t\t{\n\t\t\t\tq2xrFramebuffer_Mirror(fb);\n\t\t\t}\n")
    rep("\t\tq2xrFramebuffer_Release(fb, eye == eyeCount - 1);\n",
        "\t\tif (wide)\n\t\t{\n"
        "\t\t\tif (eye == eyeCount - 1)\n\t\t\t{\n\t\t\t\tq2xrFramebuffer_Release(&gApp.Wide, true);\n\t\t\t}\n"
        "\t\t\telse\n\t\t\t{\n\t\t\t\tglFlush();\n\t\t\t}\n\t\t}\n"
        "\t\telse\n\t\t{\n\t\t\tq2xrFramebuffer_Release(fb, eye == eyeCount - 1);\n\t\t}\n")
    rep("\t\t\tprojectionViews[eye].subImage.swapchain = fb->Handle;\n\t\t\tprojectionViews[eye].subImage.imageRect.offset.x = 0;\n",
        "\t\t\tprojectionViews[eye].subImage.swapchain = wide ? gApp.Wide.Handle : fb->Handle;\n"
        "\t\t\tprojectionViews[eye].subImage.imageRect.offset.x = wide ? eye * fb->Width : 0;\n")
    open(p, "w").write(s)
    print("wide patched")

fix_wide()
