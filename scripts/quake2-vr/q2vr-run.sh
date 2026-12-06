#!/bin/bash
# Steam launch wrapper for the native ARM64 Quake II VR build (Quake-II-PCVR, GLX/OpenXR port).
# Log: ~/PCVR/Quake2VR-game/q2vr-last.log.  Extra args pass through (e.g. +set game xatrix).
cd "$(dirname "$0")"
export SDL_VIDEODRIVER=x11                                   # OpenXR binding is GLX (Xlib)
unset MESA_GL_VERSION_OVERRIDE MESA_GLSL_VERSION_OVERRIDE   # Steam's session caps Mesa at GL 4.3
export DISABLE_VULKAN_FDM_INJECTION_LAYER=1                 # only drops the OpenXR manifest; vrclient loads the FDM layer anyway
export FDM_DEBUG=disable_layered,disable_offsets LAYERED=0  # FDM layer expects one 2-layer swapchain; Q2 has one per eye, so the right eye got the left eye's foveation
export LD_PRELOAD=/home/steamos/PCVR/bin/no_trace_marker.so${LD_PRELOAD:+:$LD_PRELOAD}   # stop Mesa gpuvis per-draw trace markers (CPU 25 -> 14 ms)
exec stdbuf -oL -eL ./quake2 -portable "$@" > q2vr-last.log 2>&1
