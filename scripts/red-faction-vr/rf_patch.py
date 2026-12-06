#!/usr/bin/env python3
"""Frame patches for alpinefactionVR (game_patch/vr): jump/crouch/reload/flashlight/menu/alt-fire actions accept either
hand, and the menu action pauses even on SteamVR (the reload+crouch chord keeps working). Idempotent."""
import os, re, sys
SRC = os.path.expanduser('~/PCVR/RedFactionVR/src/game_patch/vr')

def patch(rel, old, new, count=1):
    p = os.path.join(SRC, rel); s = open(p).read()
    if new in s: print('  already:', rel, repr(new[:40])); return  # also for insertions whose new text contains old
    if old not in s: sys.exit('PATCH FAILED %s: %r' % (rel, old[:70]))
    open(p, 'w').write(s.replace(old, new, count)); print('  patched:', rel, repr(new[:40]))

X = 'openxr_context.cpp'
# actions usable from either hand
for name, old in (('reload', 'left_hand'), ('jump', 'right_hand'), ('crouch', 'right_hand'), ('flashlight', 'left_hand')):
    patch(X, '"%s", ' % name, '"%s", ' % name)  # anchor sanity
s = open(os.path.join(SRC, X)).read()
s = re.sub(r'("reload", "Reload", )left_hand\)', r'\1both_hands)', s)
s = re.sub(r'("jump", "Jump", )right_hand\)', r'\1both_hands)', s)
s = re.sub(r'("crouch", "Crouch", )right_hand\)', r'\1both_hands)', s)
s = re.sub(r'("flashlight", "Toggle Flashlight or Headlight", )left_hand\)', r'\1both_hands)', s)
s = re.sub(r'("left_trigger", "Index Alternate Fire", )left_hand\)', r'\1both_hands)', s)
s = s.replace('create_action(menu_action_, XR_ACTION_TYPE_BOOLEAN_INPUT, "menu", "Menu", left_hand);',
              'create_action(menu_action_, XR_ACTION_TYPE_BOOLEAN_INPUT, "menu", "Menu", both_hands);')
# read them combined across hands (XR_NULL_PATH = any subaction)
for act, hand in (('reload', 0), ('jump', 1), ('crouch', 1), ('flashlight', 0), ('menu', 0)):
    s = s.replace('get_boolean(%s_action_, hand_paths_[%d])' % (act, hand), 'get_boolean(%s_action_, XR_NULL_PATH)' % act)
s = s.replace('input_state_.left_trigger = get_float(left_trigger_action_, hand_paths_[0]);',
              'input_state_.left_trigger = get_float(left_trigger_action_, XR_NULL_PATH); // Frame: either hand (right bumper)')
open(os.path.join(SRC, X), 'w').write(s)
print('  openxr_context.cpp: both_hands x6, XR_NULL_PATH reads x6 ->',
      s.count('both_hands)'), 'both_hands uses,', s.count('XR_NULL_PATH)'), 'null-path reads')

# --- a "recenter" action (Frame: right stick click), driving the mod's existing recenter_tracking()
H = 'openxr_context.h'
patch(H, '        bool menu = false;\n    };', '        bool menu = false;\n        bool recenter = false; // Frame\n    };')
patch(H, '        XrAction menu_action_ = XR_NULL_HANDLE;', '        XrAction menu_action_ = XR_NULL_HANDLE;\n        XrAction recenter_action_ = XR_NULL_HANDLE; // Frame')
patch(X, 'create_action(menu_action_, XR_ACTION_TYPE_BOOLEAN_INPUT, "menu", "Menu", both_hands);',
         'create_action(menu_action_, XR_ACTION_TYPE_BOOLEAN_INPUT, "menu", "Menu", both_hands);\n'
         '        create_action(recenter_action_, XR_ACTION_TYPE_BOOLEAN_INPUT, "recenter", "Recenter View", both_hands);')
patch(X, 'input_state_.menu = get_boolean(menu_action_, XR_NULL_PATH);',
         'input_state_.menu = get_boolean(menu_action_, XR_NULL_PATH);\n'
         '            input_state_.recenter = get_boolean(recenter_action_, XR_NULL_PATH);')
patch(X, '        menu_action_ = XR_NULL_HANDLE;\n', '        menu_action_ = XR_NULL_HANDLE;\n        recenter_action_ = XR_NULL_HANDLE;\n')

V = 'vr.cpp'
patch(V, '            g_previous_laser_toggle_pressed = laser_toggle_pressed;\n',
         '            g_previous_laser_toggle_pressed = laser_toggle_pressed;\n'
         '            {   // Frame: recenter action (right stick click)\n'
         '                static bool previous_recenter_pressed = false;\n'
         '                const bool recenter_pressed = g_openxr->is_session_running() && input.recenter;\n'
         '                if (recenter_pressed && !previous_recenter_pressed) {\n'
         '                    recenter_tracking();\n'
         '                    xlog::info("[AFVR] Recenter requested (controller)");\n'
         '                }\n'
         '                previous_recenter_pressed = recenter_pressed;\n'
         '            }\n')
patch(V, '(g_openxr->is_steamvr_runtime()\n                    ? steamvr_menu_chord_held : input.menu);',
         '(input.menu || steamvr_menu_chord_held); // Frame: a real menu button on SteamVR too')

# --- 2026-12-05: HUD alpha. RF's blend states never write alpha (they emulate X8R8G8B8), so the VR HUD quad
# kept the clear's alpha 0; it is submitted with SOURCE_ALPHA and SteamVR 2.19.5 drew it fully transparent
# (October's SteamVR showed it additively). During the HUD pass blend states also write alpha, accumulating
# coverage, which leaves the HUD premultiplied as OpenXR expects.
G = '../graphics/d3d11/'
patch(G + 'gr_d3d11_state.h',
      '            int key = static_cast<int>(ab);\n            auto it = blend_state_cache_.find(key);',
      '            int key = static_cast<int>(ab) + (vr_hud_alpha_write ? 1000 : 0);\n            auto it = blend_state_cache_.find(key);')
patch(G + 'gr_d3d11_state.h',
      '        ComPtr<ID3D11BlendState> create_blend_state(rf::gr::AlphaBlend ab);\n',
      '        ComPtr<ID3D11BlendState> create_blend_state(rf::gr::AlphaBlend ab);\n'
      '    public:\n        static inline bool vr_hud_alpha_write = false; // Frame: VR HUD pass writes alpha\n    private:\n')
patch(G + 'gr_d3d11_state.cpp',
      '        switch (ab) {\n            case rf::gr::ALPHA_BLEND_NONE: {',
      '        if (vr_hud_alpha_write) {\n'
      '            desc.RenderTarget[0].RenderTargetWriteMask = D3D11_COLOR_WRITE_ENABLE_ALL;\n'
      '            desc.RenderTarget[0].SrcBlendAlpha = D3D11_BLEND_ONE;\n'
      '            desc.RenderTarget[0].DestBlendAlpha = D3D11_BLEND_INV_SRC_ALPHA;\n'
      '            desc.RenderTarget[0].BlendOpAlpha = D3D11_BLEND_OP_ADD;\n'
      '        }\n'
      '        switch (ab) {\n            case rf::gr::ALPHA_BLEND_NONE: {')
patch(G + 'gr_d3d11.cpp',
      '        constexpr float transparent_black[] = {0.0f, 0.0f, 0.0f, 0.0f};\n        context_->ClearRenderTargetView(render_target_view, transparent_black);\n',
      '        constexpr float transparent_black[] = {0.0f, 0.0f, 0.0f, 0.0f};\n        context_->ClearRenderTargetView(render_target_view, transparent_black);\n'
      '        StateManager::vr_hud_alpha_write = true;\n        render_context_->invalidate_mode();\n')
patch(G + 'gr_d3d11.cpp',
      '    void Renderer::finish_vr_hud()\n    {\n        dyn_geo_renderer_->flush();\n',
      '    void Renderer::finish_vr_hud()\n    {\n        dyn_geo_renderer_->flush();\n'
      '        StateManager::vr_hud_alpha_write = false;\n        render_context_->invalidate_mode();\n')
print('hud alpha patched')
# --- 2026-12-05 (b): HUD tighter. Upstream 2.75 m wide at 2.4 m spans ~60 deg and reaches into the periphery;
# 2.1 m spans ~47 deg.
patch(X, '        constexpr float hud_width_m = 2.75f;', '        constexpr float hud_width_m = 2.1f; // Frame: was 2.75 (~60 deg), now ~47 deg')
# --- 2026-12-05 (b): sound listener follows the head. RF hands snd_update_sounds the body camera, so turning
# the head never changed where sounds came from.
patch('vr.h', '    [[nodiscard]] bool is_primary_trigger_active();\n}',
      '    [[nodiscard]] bool is_primary_trigger_active();\n'
      '    // Frame: tracked head pose in RF world space, for the sound listener.\n'
      '    [[nodiscard]] bool get_head_listener_pose(rf::Vector3& position, rf::Matrix3& orientation);\n}')
patch('vr.cpp', '    bool is_primary_trigger_active()\n    {\n',
      '    bool get_head_listener_pose(rf::Vector3& position, rf::Matrix3& orientation)\n    {\n'
      '#ifdef AF_ENABLE_OPENXR\n        if (!g_head_pose_valid) {\n            return false;\n        }\n'
      '        position = g_head_position;\n        orientation = g_head_orientation;\n        return true;\n'
      '#else\n        (void)position;\n        (void)orientation;\n        return false;\n#endif\n    }\n\n'
      '    bool is_primary_trigger_active()\n    {\n')
S = '../sound/sound.cpp'
patch(S, '#include "sound.h"\n', '#include "sound.h"\n#include "../vr/vr.h"\n')
patch(S, '    [](const rf::Vector3& camera_pos, const rf::Vector3& camera_vel, const rf::Matrix3& camera_orient) {\n        if (is_headless_mode()) {',
      '    [](const rf::Vector3& camera_pos_in, const rf::Vector3& camera_vel, const rf::Matrix3& camera_orient_in) {\n'
      '        rf::Vector3 camera_pos = camera_pos_in;\n        rf::Matrix3 camera_orient = camera_orient_in;\n'
      '        (void)afvr::get_head_listener_pose(camera_pos, camera_orient); // Frame: listener follows the head\n'
      '        if (is_headless_mode()) {')
print('hud size + head listener patched')
# --- 2026-12-05 (b): no DirectSound3D. Wine's DS3D pans by the angle to the listener's left vector and negates it
# for sources below ear level, which clamps them hard left: enemy dialogue only in the left ear. Off, RF pans in
# software from sound_listener_rvec (now the head), a path Alpine already supports.
patch('../sound/sound_ds.cpp', '        auto& ds_use_eax = addr_as_ref<bool>(0x01AD751C);\n        xlog::info("DirectSound3D: {}", ds_use_ds3d);',
      '        auto& ds_use_eax = addr_as_ref<bool>(0x01AD751C);\n'
      '        ds_use_ds3d = false; // Frame: Wine DS3D pans sources below ear level hard left\n'
      '        xlog::info("DirectSound3D: {}", ds_use_ds3d);')
print('ds3d off patched')
