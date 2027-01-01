#!/usr/bin/env python3
"""Two patches to evilSheep's Max Payne 1 VR plugin v1.0.2 (maxpaynevr.asi,
sha256 c31603c7...0b42cc) that it needs on Steam Frame (Proton 11.0 ARM64, FEX).
   python3 mp1vr_patch_asi.py <path to maxpaynevr.asi>      (keep a copy of the original first)

1. 0xF7630  B0 -> C3        The function that starts the load-profiler thread returns at once.
   That thread SuspendThread()s the game thread ~800 times a second whenever no frame arrives for
   150 ms; under Wine/FEX the game thread ends up suspended for good (stuck in readv on its wait
   pipe): hangs on loading screens. No ini switch exists.
2. 0x1312E0 55 8B EC -> 32 C0 C3   The SteamVR frame-timing reader returns false at once.
   It calls IVRCompositor::GetFrameTimings(buf, 90) after each "Play (10 s)" report; Proton's 32-bit
   vrclient bridge gives SteamVR's native vrclient.so a buffer too small for 90 x 192 bytes and the
   memcpy runs off Wine's syscall stack ("nested exception on signal stack"): the game vanishes
   ~10 s into play. The mod then logs "SteamVR's frame timing not read".
"""
import sys

PATCHES = [(0xF7630, 'b001b9b8225a1086', 'c3'), (0x1312E0, '558bec6aff681086', '32c0c3')]
path = sys.argv[1]
data = bytearray(open(path, 'rb').read())
for offset, before, patch in PATCHES:
    new = bytes.fromhex(patch)
    want = bytes.fromhex(before)
    have = bytes(data[offset:offset + len(want)])
    if have == new + want[len(new):]:
        print(hex(offset), 'already patched')
        continue
    if have != want:
        raise SystemExit('%s: unexpected bytes %s (not v1.0.2?)' % (hex(offset), have.hex()))
    data[offset:offset + len(new)] = new
    print(hex(offset), 'patched')
open(path, 'wb').write(data)
