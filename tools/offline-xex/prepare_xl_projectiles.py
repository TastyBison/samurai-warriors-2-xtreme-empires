"""Offline candidate projectile banks; not enabled by the current test launcher.

Each imported motion gets its own 256-record bank. Stock/common records are
preserved, while XL-only records get byte-sized IDs in that private bank.
This script does not mutate the staged game data or a running process.
"""
from pathlib import Path
import struct
import json
from xl_roster_inventory import OUT
from prepare_xl_effect_recipes import RECIPE_MAP

TAIL = [60, 61, 62, 63, 65, 68, 66, 67, 69, 70, 71, 72,
        73, 74, 75, 76, 77, 79, 80, 83, 81, 78, 64, 82]

def attack_ids(data):
    start = struct.unpack_from('>I', data, 16)[0]
    count, attacks = struct.unpack_from('>II', data, start + 8)
    offset = start + 16 + count * 32
    assert offset + attacks * 60 == len(data)
    return {struct.unpack_from('>H', data, offset + i * 60 + 24)[0]
            for i in range(attacks)} - {65535}

def convert_record(record):
    assert len(record) == 84
    element=struct.unpack_from('>H',record,28)[0]
    assert element<=255
    result = record[:24] + record[25:26] + bytes([element]) + record[33:35] + record[36:44] + record[48:60]
    result += bytes(record[i] for i in TAIL)
    assert len(result) == 72
    assert result[48:52] == record[60:64]
    assert result[54:56] == record[66:68]
    return bytearray(result)

def build():
    stock = (OUT / 'empires-bullet.bin').read_bytes()
    source = (OUT / 'xl-bullet.bin').read_bytes()
    assert len(stock) == 16 + 256 * 72
    assert len(source) == 16 + 364 * 84
    stock_children = {stock[16 + i * 72 + 67] for i in range(256)}
    report = {}
    for key, motion, main in [('kojiro', 104, 894), ('katsuie', 105, 896),
                             ('toshiie', 112, 886), ('motochika', 113, 888)]:
        ids = attack_ids((OUT / f'xl-{main}.bin').read_bytes())
        needed = {i for i in ids if i >= 255}
        if key == 'katsuie':
            # XL 88131E00 emits this record from the timed explosion buff;
            # it is referenced by code rather than by the main attack PAC.
            needed.add(324)
        if key == 'motochika':
            # XL881321CC..88132260 replaces owned orbs with this burst.
            needed.add(296)
        pending = list(needed)
        while pending:
            parent = pending.pop()
            child = struct.unpack_from('>H', source, 16 + parent * 84 + 82)[0]
            assert child == 65535 or child < 364
            if 255 <= child < 364 and child not in needed:
                needed.add(child)
                pending.append(child)
        # Avoid all original child IDs and common main references, as well as
        # low IDs used by built-in element and damage handlers.
        free = [i for i in range(254, 213, -1) if i not in ids and i not in stock_children]
        assert len(free) >= len(needed)
        # Append the code-referenced burst after existing IDs, preserving the
        # already verified projectile IDs when adding this dependency.
        ordered = sorted(needed - {296}) + [296] if key == 'motochika' else sorted(needed)
        mapping = dict(zip(ordered, free))
        bank = bytearray(stock)
        omitted_effects = []
        for original, destination in mapping.items():
            record = source[16 + original * 84:16 + (original + 1) * 84]
            converted = convert_record(record)
            struct.pack_into('>H', converted, 2, destination)
            converted[52] = destination
            child = struct.unpack_from('>H', record, 82)[0]
            converted[67] = mapping.get(child, child if child < 255 else 255)
            if converted[69] in RECIPE_MAP:
                converted[69] = RECIPE_MAP[converted[69]]
            elif converted[69] != 255 and not (key == 'katsuie' and original == 324):
                omitted_effects.append([original, converted[69]])
                converted[69] = 255
            converted[70:72] = bytes(2)
            bank[16 + destination * 72:16 + (destination + 1) * 72] = converted
        for i in range(256):
            if i not in mapping.values():
                assert bank[16 + i * 72:16 + (i + 1) * 72] == stock[16 + i * 72:16 + (i + 1) * 72]
        (OUT / f'{key}-projectile-bank.candidate.bin').write_bytes(bank)
        if key == 'katsuie':
            # Effect 99 is also used by stock Empires projectile 49. Keep
            # XL's requested effect for this candidate, pending visual QA.
            assert bank[16 + mapping[324] * 72 + 69] == stock[16 + 49 * 72 + 69] == 99
            (OUT / 'katsuie-explosion-id.bin').write_bytes(struct.pack('>I', mapping[324]))
        if key == 'motochika':
            (OUT / 'motochika-orb-ids.bin').write_bytes(
                b'XORB' + struct.pack('>5I', *(mapping[i] for i in [296,295,305,308,344])))
        report[key] = {'motion_slot': motion, 'xl_to_private_id': mapping,
                       'effects_pending_mapping': omitted_effects,
                       'status': 'offline candidate only; constructor and effect handling not yet verified'}
    (OUT / 'projectile-candidates.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report))

if __name__ == '__main__':
    build()
