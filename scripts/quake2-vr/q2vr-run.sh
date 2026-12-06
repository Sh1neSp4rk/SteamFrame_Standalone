#!/bin/bash
# Steam launch wrapper for the native ARM64 Quake II VR build (Quake-II-PCVR, GLX/OpenXR port).
# Log: ~/PCVR/Quake2VR-game/q2vr-last.log.  Extra args pass through (e.g. +set game xatrix).
cd "$(dirname "$0")"
export SDL_VIDEODRIVER=x11                                   # OpenXR binding is GLX (Xlib)
unset MESA_GL_VERSION_OVERRIDE MESA_GLSL_VERSION_OVERRIDE   # Steam's session caps Mesa at GL 4.3
export DISABLE_VULKAN_FDM_INJECTION_LAYER=1                 # drops only the OpenXR manifest; vrclient loads the FDM layer anyway (kept: harmless)
export LD_PRELOAD=/home/steamos/PCVR/bin/no_trace_marker.so${LD_PRELOAD:+:$LD_PRELOAD}   # stop Mesa gpuvis per-draw trace markers (CPU 25 -> 14 ms)
exec stdbuf -oL -eL ./quake2 -portable "$@" > q2vr-last.log 2>&1
