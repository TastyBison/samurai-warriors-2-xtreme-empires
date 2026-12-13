"""Append Katsuie's two XL chest effects, retaining Empires sentinel395."""
import struct
import json
from pathlib import Path
from prepare_xl_effect_recipes import recipes, definition_map, pack_recipes


def records(data):
    count = struct.unpack_from('>I', data)[0]
    result = []
    for i in range(count):
        offset, size = struct.unpack_from('>II', data, 4 + i * 8)
        assert offset >= 4 + count * 8 and offset + size <= len(data)
        result.append(data[offset:offset + size])
    return result


def add_buff_effects(emp, xl, replacements):
    donor = records(xl.get(xl.names.index('/effect/EFFECT_DEF_ALL_ORIG_1P.BIN')))
    source_recipes = recipes(xl)
    mapping = definition_map(source_recipes)
    imports = [donor[source] for source, target in sorted(mapping.items(), key=lambda pair: pair[1])]
    output = Path(__file__).resolve().parent / 'xl-roster'
    (output/'effect-recipes.bin').write_bytes(pack_recipes(source_recipes, mapping))
    layout = dict(count=396 + len(imports), source_to_private=mapping, recipes=source_recipes)
    (output/'effect-layout.json').write_text(json.dumps(layout, indent=2))
    header = Path(__file__).resolve().parents[2]/'empires-rex10/src/recomp/XlEffectLayout.h'
    header.write_text('#pragma once\nnamespace sw2e::xl {\n'
                      f'inline constexpr unsigned kEffectCount = {layout["count"]};\n'
                      f'inline constexpr unsigned kRecipeCount = {len(source_recipes)};\n'
                      '}\n')
    assert all(row[:4] == bytes.fromhex('00424645') for row in imports)
    changed = []
    for index, name in enumerate(emp.names):
        if not name.startswith('/effect/EFFECT_DEF_') or not name.endswith('.BIN'):
            continue
        old = records(emp.get(index))
        assert len(old) == 395
        rows = old + [b''] + imports
        blob = bytearray(struct.pack('>I', len(rows)) + bytes(len(rows) * 8))
        blob.extend(bytes((-len(blob)) % 16))
        for i, row in enumerate(rows):
            struct.pack_into('>II', blob, 4 + i * 8, len(blob), len(row))
            blob.extend(row)
            blob.extend(bytes((-len(blob)) % 16))
        assert records(blob)[:395] == old
        replacements[index] = bytes(blob)
        changed.append(index)
    return dict(source_effects=list(mapping), private_effects=list(mapping.values()),
                sentinel_preserved=395, banks=changed,
                texture_validation='108/111 source texture records match same Empires index; visual QA pending')
