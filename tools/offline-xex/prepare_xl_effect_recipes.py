"""Extract private Xbox XL recipes from the user's local binary sections."""
import struct

SOURCE_IDS = [12, 14, 19, 25, 52, 54, 59, 89, 127, 132, 134, 137, 138, 143, 144, 145, 146, 154]
RECIPE_MAP = {source: 131 + i for i, source in enumerate(SOURCE_IDS)}

def recipes(xl):
    at = 0x8802DEB0 - xl.rbase
    result = []
    for source in SOURCE_IDS:
        primary, secondary = struct.unpack_from('>II', xl.rdata, at + source * 8)
        flags0, flags1 = struct.unpack_from('>II', xl.rdata, at + 1248 + source * 8)
        third = struct.unpack_from('>I', xl.rdata, at + 2496 + source * 4)[0]
        third_flags = struct.unpack_from('>I', xl.rdata, at + 3120 + source * 4)[0]
        transform, gate, group, sound, extra, family = [xl.rdata[at + offset + source]
            for offset in [3744, 3904, 4064, 4224, 4384, 4544]]
        assert group == 0 and sound == 7 and transform in [0, 1]
        assert family in [9, 11, 17, 20]
        result.append(dict(source=source, private=RECIPE_MAP[source], efb=[primary, secondary, third],
                           flags=[flags0, flags1, third_flags], transform=transform, gate=gate,
                           group=group, sound=sound, extra=extra, family=family))
    return result

def definition_map(rows):
    needed = {i for row in rows for i in row['efb'] if i != 433}
    # Keep already implemented chest effect IDs stable.
    result = {222: 396, 223: 397}
    for source in sorted(needed - set(result)):
        result[source] = 396 + len(result)
    # XL aura29 (Toshiie rage) dispatches EFB220 in group3 and219 in group0.
    # Append these AFTER existing recipes so every projectile mapping stays stable.
    for source in [220, 219]:
        if source not in result:
            result[source] = 396 + len(result)
    return result

def pack_recipes(rows, mapping):
    blob = bytearray(b'XFX1' + struct.pack('>I', len(rows)))
    for row in rows:
        effects = [mapping[i] if i != 433 else 395 for i in row['efb']]
        blob.extend(struct.pack('>HH6I8B', row['source'], row['private'], *effects, *row['flags'],
                                row['transform'], row['gate'], row['group'], row['family'],
                                row['sound'], row['extra'], 0, 0))
    assert len(blob) == 8 + len(rows) * 36
    return bytes(blob)
