"""Read-only SW4 DX LINKDATA reader, with bounded complete block decoding.

Format references: Cethleann Archive/LINKDATA.cs and StreamCompression.cs.
Source archives are always opened rb. Extracted data stays in the local lab.
"""
from pathlib import Path
import argparse
import json
import struct
import zlib

SOURCE = Path(r'D:\SteamLibrary\steamapps\common\SAMURAI WARRIORS 4 DX\Data')
MAX_ENTRY = 512 * 1024 * 1024
# C archive movie rows use their BTSC signature in place of an unpacked size.
RAW_MARKERS = {0x43535442}


class Archive:
    def __init__(self, path):
        self.path = Path(path)
        length = self.path.stat().st_size
        with self.path.open('rb') as f:
            header = f.read(16)
            magic, count, self.alignment, reserved = struct.unpack('<4I', header)
            if magic != 0x00102A49 or not 0 < count < 100000 or self.alignment != 2048:
                raise ValueError(f'Unsupported LINKDATA header: {header.hex()}')
            table = f.read(count * 16)
        self.entries = list(struct.iter_unpack('<QII', table))
        for sector, stored, unpacked in self.entries:
            if sector * self.alignment + stored > length or (unpacked > MAX_ENTRY and unpacked not in RAW_MARKERS):
                raise ValueError('Invalid archive entry bounds')

    def get(self, index):
        sector, stored, unpacked = self.entries[index]
        if stored > MAX_ENTRY:
            raise ValueError('Entry exceeds research memory limit')
        with self.path.open('rb') as f:
            f.seek(sector * self.alignment)
            raw = f.read(stored)
        if len(raw) != stored:
            raise ValueError('Truncated entry')
        if not unpacked or unpacked in RAW_MARKERS:
            return raw
        expected, = struct.unpack_from('<I', raw)
        if expected != unpacked:
            raise ValueError(f'Unpacked size disagreement {expected} != {unpacked}')
        output, pos = bytearray(), 4
        while pos < len(raw):
            if pos + 4 > len(raw):
                raise ValueError('Truncated block header')
            size, = struct.unpack_from('<I', raw, pos)
            pos += 4
            if not size:
                break
            if pos + size > len(raw):
                raise ValueError('Truncated compressed block')
            dec = zlib.decompressobj()
            block = dec.decompress(raw[pos:pos+size], expected - len(output) + 1)
            if not dec.eof or dec.unconsumed_tail or dec.unused_data:
                raise ValueError('Invalid or overlong zlib block')
            output.extend(block)
            pos += size
            if len(output) > expected:
                raise ValueError('Output exceeds declared size')
        if pos != len(raw) or len(output) != expected:
            raise ValueError(f'Decode length mismatch {pos}/{len(raw)}, {len(output)}/{expected}')
        return bytes(output)


def g1m_chunks(data, start=0):
    if data[start:start+4] not in (b'_M1G', b'G1M_'):
        raise ValueError('Not a G1M')
    endian = '<' if data[start:start+4] == b'_M1G' else '>'
    size, first, reserved, count = struct.unpack_from(endian+'4I', data, start+8)
    if size > len(data)-start or count > 100 or first < 24:
        raise ValueError('Invalid G1M header')
    chunks, at = [], start+first
    for _ in range(count):
        tag, version, length = struct.unpack_from(endian+'4s4sI', data, at)
        if length < 12 or at + length > start+size:
            raise ValueError('Invalid G1M chunk bounds')
        chunks.append(dict(tag=(tag[::-1] if endian=='<' else tag).decode('ascii'),
                           version=(version[::-1] if endian=='<' else version).decode('ascii'),
                           offset=at, size=length))
        at += length
    return chunks


def summarize(data):
    result = dict(size=len(data), header=data[:32].hex(), models=[])
    at = 0
    while True:
        at = data.find(b'_M1G', at)
        if at < 0: break
        try:
            chunks = g1m_chunks(data, at)
            result['models'].append(dict(offset=at, chunks=chunks))
        except (ValueError, struct.error, UnicodeDecodeError):
            pass
        at += 4
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument('archive')
    p.add_argument('index', type=int)
    p.add_argument('--output', type=Path)
    args = p.parse_args()
    archive = Archive(SOURCE / args.archive)
    data = archive.get(args.index)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(data)
    print(json.dumps(summarize(data), indent=2))


if __name__ == '__main__':
    main()
