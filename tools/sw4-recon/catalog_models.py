"""Catalog model-bearing entries without decoding unrelated texture archives."""
import argparse
import json
from pathlib import Path
import struct
import zlib
from sw4_archive import Archive, SOURCE, summarize, RAW_MARKERS


def prefix(archive, index):
    sector, stored, unpacked = archive.entries[index]
    with archive.path.open('rb') as stream:
        stream.seek(sector * archive.alignment)
        raw = stream.read(min(stored, 131072))
    if not unpacked or unpacked in RAW_MARKERS:
        return raw[:65536]
    if len(raw) < 8:
        return b''
    block, = struct.unpack_from('<I', raw, 4)
    return zlib.decompressobj().decompress(raw[8:8+block], 65536)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('archive')
    args = parser.parse_args()
    archive = Archive(SOURCE / args.archive)
    models, errors = [], []
    for i in range(len(archive.entries)):
        try:
            head = prefix(archive, i)
            if b'_M1G' not in head:
                continue
            data = archive.get(i)
            record = summarize(data)
            record['entry'] = i
            if not record['models']:
                raise ValueError('Model signature without valid model')
            for model in record['models']:
                for chunk in model['chunks']:
                    if chunk['tag'] == 'G1MS':
                        chunk['joints'], = struct.unpack_from('<H', data, chunk['offset']+20)
            models.append(record)
        except Exception as exc:
            errors.append(dict(entry=i, error=str(exc)))
    out = Path(__file__).parent / (args.archive+'-model-catalog.json')
    out.write_text(json.dumps(dict(models=models, errors=errors), indent=2), encoding='utf-8')
    print(args.archive, 'models', len(models), 'errors', len(errors))


if __name__ == '__main__':
    main()
