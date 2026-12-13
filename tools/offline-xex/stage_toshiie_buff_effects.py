"""Append only rage EFB220/219 to the existing isolated candidate's effect banks.

Preserve all existing roster, portraits, weapons and archive index records.
Run with the isolated client closed; this script never launches a game.
"""
import json
import struct
from pathlib import Path
from xl_roster_inventory import Archive, ROOT
from prepare_xl_buff_effects import records

folder = ROOT / 'empires-xl-test-data/data'
index_path = folder / 'LINKDATA_BNS.IDX'
archive_path = folder / 'LINKDATA_BNS.LNK'
emp, xl = Archive('empires'), Archive('xl')
assert archive_path.resolve() != emp.path.resolve()
index = bytearray(index_path.read_bytes())
before = bytes(index)
donor = records(xl.get(xl.names.index('/effect/EFFECT_DEF_ALL_ORIG_1P.BIN')))
changed = []
with archive_path.open('r+b') as stream:
    for entry, name in enumerate(emp.names):
        if not name.startswith('/effect/EFFECT_DEF_') or not name.endswith('.BIN'):
            continue
        sector, _, size, flags = struct.unpack_from('>4I', index, 16 + entry * 16)
        assert not flags
        stream.seek(sector * 2048)
        old = records(stream.read(size))
        assert len(old) in (416, 418)
        assert old[:395] == records(emp.get(entry))
        if len(old) == 418:
            assert old[416:] == [donor[220], donor[219]]
            continue
        rows = old + [donor[220], donor[219]]
        blob = bytearray(struct.pack('>I', len(rows)) + bytes(len(rows) * 8))
        blob.extend(bytes(-len(blob) % 16))
        for i, row in enumerate(rows):
            struct.pack_into('>II', blob, 4 + i * 8, len(blob), len(row))
            blob.extend(row)
            blob.extend(bytes(-len(blob) % 16))
        assert records(blob)[:416] == old
        stream.seek(0, 2)
        aligned = (stream.tell() + 2047) & ~2047
        stream.write(bytes(aligned - stream.tell()))
        stream.write(blob)
        sectors = (len(blob) + 2047) // 2048
        stream.write(bytes(sectors * 2048 - len(blob)))
        struct.pack_into('>4I', index, 16 + entry * 16, aligned // 2048, sectors, len(blob), 0)
        changed.append(entry)
    struct.pack_into('>I', index, 8, stream.seek(0, 2) // 2048)
index_path.write_bytes(index)
for entry in range(struct.unpack_from('>I', index, 4)[0]):
    if entry not in changed:
        assert index[16 + entry * 16:32 + entry * 16] == before[16 + entry * 16:32 + entry * 16]
print(json.dumps(dict(updated_banks=len(changed), preserved_existing_effect_rows=416,
                      source_effects=[220, 219], private_effects=[416, 417],
                      other_archive_records_unchanged=True, game_launched=False)))
