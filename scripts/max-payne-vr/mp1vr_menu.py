#!/usr/bin/env python3
"""Build Max Payne VR's "VR Settings" menu page the way the mod's Install.ps1 does (Install-MenuPage):
read data\\menu\\menu.txt and menuid.h out of x_data.ras, insert vr_page.txt before the Credits page,
and write both as loose files under <game>/data/menu. Nothing in the game's own files is changed.
   python3 mp1vr_menu.py <game folder> <vr_page.txt>"""
import os
import re
import struct
import sys


def decrypt(data, seed):
    d = bytearray(data)
    if seed == 0:
        seed = 1
    for i in range(len(d)):
        r = i % 5
        b = d[i]
        if r:
            b = ((b << r) | (b >> (8 - r))) & 0xFF
        q = abs(seed) // 177
        if seed < 0:
            q = -q  # C# int division truncates toward zero
        v = (171 * seed - 30269 * q) & 0xFFFFFFFF
        seed = v - 0x100000000 if v >= 0x80000000 else v
        key = ((i + 3) * 6) & 0xFF
        d[i] = ((b ^ key) + (seed & 0xFF)) & 0xFF
    return bytes(d)


def ras_read(archive, directory, name):
    with open(archive, 'rb') as f:
        head = f.read(0x2C)
        if len(head) != 0x2C or head[:4] != b'RAS\0':
            raise SystemExit(archive + ' is not a RAS archive')
        seed = struct.unpack_from('<i', head, 4)[0]
        enc = decrypt(head[8:], seed)
        files = struct.unpack_from('<i', enc, 0)[0]
        file_size, dir_size = struct.unpack_from('<ii', enc, 8)
        files_table = decrypt(f.read(file_size), seed)
        dir_table = decrypt(f.read(dir_size), seed)
        paths = ['\\']
        pos = 0
        while pos < len(dir_table):
            if dir_table[pos] == 0x5C:
                end = dir_table.find(b'\0', pos)
                if end > pos:
                    text = dir_table[pos:end].decode('latin-1')
                    if text.endswith('\\') and len(text) > 1:
                        paths.append(text)
                        pos = end + 1
                        continue
            pos += 1
        offset = 0x2C + file_size + dir_size
        pos = 0
        for _ in range(files):
            end = files_table.index(b'\0', pos)
            file_name = files_table[pos:end].decode('latin-1')
            length = struct.unpack_from('<I', files_table, end + 1 + 4)[0]
            folder_index = struct.unpack_from('<I', files_table, end + 1 + 12)[0]
            pos = end + 1 + 40
            folder = paths[folder_index] if folder_index < len(paths) else ''
            if file_name.lower() == name.lower() and folder.lower() == directory.lower():
                f.seek(offset)
                return f.read(length)
            offset += length
    raise SystemExit(directory + name + ' not in ' + archive)


def main():
    game, page_file = sys.argv[1], sys.argv[2]
    archive = os.path.join(game, 'x_data.ras')
    script = ras_read(archive, '\\data\\menu\\', 'menu.txt').decode('latin-1')
    ids = ras_read(archive, '\\data\\menu\\', 'menuid.h')
    with open(page_file, 'rb') as f:
        page = f.read().decode('latin-1')
    at = script.find('Name = GCID_CREDITS;')
    if at < 0:
        raise SystemExit("The game's menu script has no Credits page.")
    start = script.rfind('[Menu]', 0, at + 1)
    if start < 0:
        raise SystemExit("The game's menu script has no Credits page.")
    line_start = script.rfind('\n', 0, start + 1) + 1
    patched = script[:line_start] + page + script[line_start:]
    offset = re.compile(r'(?m)^(ToggleOffset\s*=\s*)90;')
    if len(offset.findall(patched)) == 1:
        patched = offset.sub(r'\g<1>130;', patched)
    else:
        print('ToggleOffset 90 not found; the check boxes stay where they are.')
    folder = os.path.join(game, 'data', 'menu')
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, 'menu.txt'), 'wb') as f:
        f.write(patched.encode('latin-1'))
    with open(os.path.join(folder, 'menuid.h'), 'wb') as f:
        f.write(ids)
    print('menu.txt %d bytes (game %d + page %d), menuid.h %d bytes' % (len(patched), len(script), len(page), len(ids)))


main()
