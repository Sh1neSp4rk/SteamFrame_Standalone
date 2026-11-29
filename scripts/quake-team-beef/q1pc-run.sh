#!/bin/bash
# Steam launch wrapper for the native ARM64 Quake-PCVR build (Team Beef's QuakeQuest on DarkPlaces, GLX/OpenXR).
# Log: ~/PCVR/QuakePCVR-game/q1pc-last.log. Extra args pass through (e.g. -game hipnotic, -novr).
cd "$(dirname "$0")"
export SDL_VIDEODRIVER=x11                                   # the OpenXR binding is GLX (Xlib)
unset MESA_GL_VERSION_OVERRIDE MESA_GLSL_VERSION_OVERRIDE   # Steam's session caps Mesa at GL 4.3
export DISABLE_VULKAN_FDM_INJECTION_LAYER=1                 # Valve FDM foveation layer: per-eye swapchains (right-eye smear in Quake II)
export LD_PRELOAD=/home/steamos/PCVR/bin/no_trace_marker.so${LD_PRELOAD:+:$LD_PRELOAD}   # stop Mesa gpuvis per-draw trace markers
exec stdbuf -oL -eL ./darkplaces-sdl -basedir . -nohome "$@" > q1pc-last.log 2>&1
