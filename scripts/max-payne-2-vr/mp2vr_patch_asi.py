#!/usr/bin/env python3
"""Point Max Payne 2 VR's plugin at the Steam Frame compatibility shim.
   python3 mp2vr_patch_asi.py <path to maxpayne2vr.asi>      (keep a copy of the original first)

Renames the plugin's KERNEL32.dll import to mp2vrcmp.dll, the same length, so nothing else in the
file moves. The shim (source: the "Steam Frame support" pull request in the mod's repository,
steam-frame/compat/) forwards every call to KERNEL32 except VirtualQuery and VirtualProtect, which
under Proton/FEX report the engine's code pages without the execute bit; the mod then skips its
menu and render hooks and the game stays in theater mode.

The import name is found through the PE import table, so this works on any release. Only the
import directory's name is changed; other "KERNEL32.dll" strings in the file are left alone.
Checked on 0.1.0-rc.67 (name at file offset 0x207206) and 1.0.3 + menu hotfix (0x218C36).
Before using a shim built for another release, check that it exports every function the plugin
imports: this prints the list with --imports.
"""
import struct, sys

path = sys.argv[-1]
b = bytearray(open(path, 'rb').read())
pe = struct.unpack_from('<I', b, 0x3c)[0]
nsec, optsize = struct.unpack_from('<H', b, pe + 6)[0], struct.unpack_from('<H', b, pe + 20)[0]
secs = [struct.unpack_from('<IIII', b, pe + 24 + optsize + 40 * i + 8) for i in range(nsec)]

def off(rva):
    for vsize, va, rsize, raw in secs:
        if va <= rva < va + max(vsize, rsize):
            return raw + rva - va
    raise SystemExit('bad RVA %x' % rva)

def cstr(o):
    return bytes(b[o:b.index(0, o)]).decode()

imp = off(struct.unpack_from('<I', b, pe + 24 + 96 + 8)[0])
while True:
    oft, _, _, name, ft = struct.unpack_from('<IIIII', b, imp)
    if not name:
        raise SystemExit('no KERNEL32.dll import found (already patched?)' if b'mp2vrcmp.dll' not in b else 'already patched')
    o = off(name)
    if cstr(o).upper() == 'KERNEL32.DLL':
        break
    imp += 20
if '--imports' in sys.argv:
    t = off(oft or ft)
    while struct.unpack_from('<I', b, t)[0]:
        print(cstr(off(struct.unpack_from('<I', b, t)[0]) + 2)); t += 4
    raise SystemExit(0)
b[o:o + 8] = b'mp2vrcmp'
open(path, 'wb').write(b)
print('import renamed at file offset', hex(o))
