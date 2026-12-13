"""Private, offline inspection of the user's Empires UI assets."""
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / 'ui-assets'

def lzp2(data):
    if data[:4] != b'LZP2':
        return data
    expected = struct.unpack_from('<I', data, 8)[0]
    out = bytearray()
    pos = 16
    while True:
        tag = data[pos]
        pos += 1
        if tag == 0:
            break
        if tag & 128:
            distance = ((tag & 7) << 8) + data[pos] + 1
            pos += 1
            count = ((tag >> 3) & 15) + 3
            assert distance <= len(out)
            for _ in range(count):
                out.append(out[-distance])
        elif tag & 64:
            count = ((tag & 63) << 8) + data[pos] + 4
            out.extend(bytes([data[pos + 1]]) * count)
            pos += 2
        else:
            out.extend(data[pos:pos + tag])
            pos += tag
        assert len(out) <= expected
    assert len(out) == expected, (len(out), expected)
    return bytes(out)

def extract(index):
    idx = (ROOT / 'game_files/data/LINKDATA_BNS.IDX').read_bytes()
    sector, sectors, size, flags = struct.unpack_from('>4I', idx, 16 + index * 16)
    assert not flags
    with (ROOT / 'game_files/data/LINKDATA_BNS.LNK').open('rb') as stream:
        stream.seek(sector * 2048)
        data = stream.read(size)
    return lzp2(data)

def texture(archive, index):
    from PIL import Image
    offset, size = struct.unpack_from('>II', archive, 16 + index * 8)
    g = archive[offset * 16:offset * 16 + size]
    assert g[:8] == b'G1TG0040' and g[29] == 8
    width, height = 1 << (g[30] >> 4), 1 << (g[30] & 15)
    raw = g[36:]
    # These type-08 UI textures are linear DXT5 with swapped 16-bit words.
    linear = bytearray(raw[:width * height])
    linear[0::2], linear[1::2] = linear[1::2], linear[0::2]
    return Image.frombytes('RGBA', (width, height), bytes(linear), 'bcn', 3)

if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    for arg in sys.argv[1:]:
        index = int(arg)
        data = extract(index)
        (OUT / f'{index}.bin').write_bytes(data)
        print(index, len(data), data[:96].hex(' '))
