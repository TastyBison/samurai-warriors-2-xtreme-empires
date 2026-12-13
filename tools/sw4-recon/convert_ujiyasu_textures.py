"""Convert Ujiyasu's BC1/BC3 textures to native G1TG0040 in the private lab.

Keep every supplied mip. No recompression, resizing, or archive installation.
The native header follows the G1TG0040 writer already used by Empires labels.
"""
from pathlib import Path
import hashlib
import json
import struct
import numpy as np
from PIL import Image
from g1t_textures import textures

ROOT = Path(__file__).resolve().parents[2]
DONOR = ROOT / 'empires-sw4-ujiyasu/donor/ujiyasu'


def word_swap(payload):
    if len(payload) % 2:
        raise ValueError('Odd Xbox texture payload')
    return np.frombuffer(payload, dtype='u1').reshape(-1, 2)[:, ::-1].tobytes()


def convert(source):
    entries = textures(source)
    table, = struct.unpack_from('<I', source, 12)
    payloads, metadata = [], []
    for entry in entries:
        index = entry['index']
        start = table + struct.unpack_from('<I', source, table + index*4)[0]
        mip_byte, fmt, dim = source[start:start+3]
        mips = mip_byte >> 4
        if mip_byte & 15 or not 1 <= mips <= 15:
            raise ValueError('Unsupported texture subsystem/mip count')
        native_fmt, block_bytes = {0x59: (6, 8), 0x5b: (8, 16)}[fmt]
        size = sum(max(1, ((entry['width'] >> level)+3)//4) *
                   max(1, ((entry['height'] >> level)+3)//4) * block_bytes
                   for level in range(mips))
        begin = entry['data_offset']
        end = (table + struct.unpack_from('<I', source, table+(index+1)*4)[0]
               if index+1 < len(entries) else len(source))
        if end-begin != size:
            raise ValueError(f'Texture {index}: mip payload length mismatch')
        raw = source[begin:end]
        # Xbox stores mip count and dimension nibbles in the opposite order.
        native_dim = ((dim & 15) << 4) | (dim >> 4)
        header = bytes([mips, native_fmt, native_dim, 0, 0x11, 0x11, 0x10, 0])
        payloads.append(header + word_swap(raw))
        metadata.append(dict(index=index, width=entry['width'], height=entry['height'],
                             mip_count=mips, format=native_fmt, payload_bytes=size,
                             source_payload_sha256=hashlib.sha256(raw).hexdigest()))
    table_size = len(payloads)*4
    offsets, position = [], table_size
    for payload in payloads:
        offsets.append(position)
        position += len(payload)
    output = (b'G1TG0040' + struct.pack('>4I', 24+position, 24, len(payloads), 2) +
              struct.pack('>'+str(len(offsets))+'I', *offsets) + b''.join(payloads))
    return output, metadata


def verify(native, source, metadata):
    size, table, count, platform = struct.unpack_from('>4I', native, 8)
    assert size == len(native) and platform == 2 and count == len(metadata)
    source_images = textures(source)
    results = []
    for i, meta in enumerate(metadata):
        start = table + struct.unpack_from('>I', native, table+i*4)[0]
        end = (table + struct.unpack_from('>I', native, table+(i+1)*4)[0]
               if i+1 < count else len(native))
        raw = word_swap(native[start+8:end])
        assert hashlib.sha256(raw).hexdigest() == meta['source_payload_sha256']
        mip, fmt, dim = native[start:start+3]
        width, height = 1 << (dim >> 4), 1 << (dim & 15)
        assert (width, height, mip, fmt) == (meta['width'], meta['height'], meta['mip_count'], meta['format'])
        block = 8 if fmt == 6 else 16
        image = Image.frombytes('RGBA', (width, height), raw[:width*height*block//16],
                                'bcn', 1 if fmt == 6 else 3)
        assert image.tobytes() == source_images[i]['image'].tobytes()
        results.append(dict(index=i, all_mips_byte_identical=True, base_pixels_identical=True))
    return results


def main():
    source = (DONOR / 'source-textures.g1t').read_bytes()
    native, metadata = convert(source)
    checks = verify(native, source, metadata)
    destination = DONOR / 'native-conversion'
    destination.mkdir(exist_ok=True)
    (destination / 'ujiyasu-textures.g1t').write_bytes(native)
    report = dict(source='LINKDATA_1ST.BIN:3406', target_format='G1TG0040/Xbox360',
                  bytes=len(native), sha256=hashlib.sha256(native).hexdigest(),
                  textures=metadata, verification=checks,
                  installed=False, runtime_validation='Pending native mesh conversion and game test')
    (destination / 'texture-conversion.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
