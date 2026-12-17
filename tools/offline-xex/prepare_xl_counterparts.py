"""Prepare the first isolated XL moveset slice from local Xbox 360 archives.

Only Kojirō and Katsuie are enabled here. XL-only projectile/effect dispatch
is an explicit next step; never substitute unrelated Empires effects for it.
"""
from xl_roster_inventory import Archive, OUT, ROOT, describe
import struct
import json
import shutil
import hashlib
import sys

CHARACTERS = [
    {'name': 'Kojirō Sasaki', 'key': 'kojiro', 'motion': 104, 'empires': 1382, 'xl': 894},
    {'name': 'Katsuie Shibata', 'key': 'katsuie', 'motion': 105, 'empires': 1384, 'xl': 896},
]

def convert_main(data, projectile_map=None):
    assert struct.unpack_from('>I', data)[0] == 4
    offsets = struct.unpack_from('>4I', data, 4)
    assert offsets[0] == 32 and offsets[1] == offsets[2] == offsets[3]
    start = offsets[3]
    states, attacks = struct.unpack_from('>II', data, start + 8)
    assert (states, attacks) == (290, 140)
    attack_start = start + 16 + states * 32
    assert attack_start + attacks * 60 == len(data)
    result = bytearray(data[:attack_start])
    omitted = set()
    for i in range(states):
        # The loader resolves these references for this process.
        struct.pack_into('>I', result, start + 16 + i * 32 + 20, 0)
    for i in range(attacks):
        record = data[attack_start + i * 60:attack_start + (i + 1) * 60]
        assert struct.unpack_from('>H', record, 2)[0] < states
        projectile = struct.unpack_from('>H', record, 24)[0]
        assert projectile == 65535 or projectile < 364
        if projectile == 65535:
            target = 255
        elif projectile_map is not None and projectile in projectile_map:
            target = projectile_map[projectile]
        elif projectile >= 255:
            omitted.add(projectile)
            target = 255
        else:
            target = projectile
        # XL8813DB80 reads element as uint16 at28; Empires8212DD80 reads
        # uint8 at25. XL32 is a different field, NOT the element selector.
        element=struct.unpack_from('>H',record,28)[0]
        assert element<=255
        converted = record[:24] + bytes([target,element]) + record[33:35] + record[36:44] + record[48:60]
        assert len(converted) == 48
        result.extend(converted)
    assert len(result) == attack_start + attacks * 48
    assert result[:start] == data[:start]  # All animation bytes unchanged.
    return bytes(result), sorted(omitted)

def verify(data, converted, projectile_map=None):
    start = struct.unpack_from('>I', data, 16)[0]
    attack_start = start + 16 + 290 * 32
    for i in range(140):
        old = data[attack_start + i * 60:attack_start + (i + 1) * 60]
        new = converted[attack_start + i * 48:attack_start + (i + 1) * 48]
        assert new[:24] == old[:24]
        assert new[25] == struct.unpack_from('>H',old,28)[0]
        assert new[26:28] == old[33:35]
        assert new[28:36] == old[36:44]
        assert new[36:] == old[48:]
        source_id = struct.unpack_from('>H', old, 24)[0]
        expected = (projectile_map or {}).get(source_id,source_id if source_id<255 else 255)
        assert new[24] == expected

def prepare(projectiles=False):
    empires, xl = Archive('empires'), Archive('xl')
    replacements, report = {}, []
    for character in CHARACTERS:
        index, donor = character['empires'], character['xl']
        assert empires.names[index] == xl.names[donor]
        source, aux = xl.get(donor), xl.get(donor + 1)
        mapping = None
        if projectiles:
            info = json.loads((OUT / 'projectile-candidates.json').read_text())[character['key']]
            mapping = {int(k): v for k, v in info['xl_to_private_id'].items()}
        main, omitted = convert_main(source, mapping)
        verify(source, main, mapping)
        replacements[index], replacements[index + 1] = main, aux
        for entry in [index, index + 1]:
            (OUT / f'converted-{entry}.bin').write_bytes(replacements[entry])
        original = empires.get(index)
        def animation_count(blob):
            return struct.unpack_from('>I', blob, 32)[0]
        report.append({**character, 'animations_original': animation_count(original),
                       'animations_xl': animation_count(main), 'main': describe(main),
                       'aux': describe(aux), 'pending_xl_projectiles': omitted})
    manifest = {'status': 'animation/attack-record test; not a complete XL combat import',
                'characters': report,
                'limitations': ['XL-only projectile records are disabled pending their separate import',
                                'XL summoned weapon attachments and effect dispatch are not imported yet',
                                'Special-action code, AI use and runtime compatibility are not yet verified',
                                'Toshiie and Motochika are not changed in this first slice'],
                'projectile_candidate_enabled': projectiles,
                'runtime_validation': 'pending'}
    (OUT / 'counterpart-manifest.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding='utf-8')
    return empires, replacements, manifest

def katsuie_axes(empires, replacements, manifest):
    xl = Archive('xl')
    equip = bytearray(empires.get(1578))
    source_equip = xl.get(451)
    transforms = bytearray(empires.get(1579))
    source_transforms = xl.get(452)
    descriptors = bytearray()
    for tier in range(4):
        source_model, target_model = 200 + tier, 210 + tier
        # Dedicated NPC Katsuie models already occupy IDs 210..213. Retain
        # those slots, so neither generic spears nor another officer changes.
        texture_entry = empires.count + tier
        mesh_entry = 1570 + tier
        replacements[texture_entry] = xl.get(1318 + tier * 2)
        replacements[mesh_entry] = xl.get(1319 + tier * 2)
        source_desc = xl.data[0xB370 + source_model * 16:0xB370 + (source_model + 1) * 16]
        assert struct.unpack_from('>II', source_desc) == (1318 + tier * 2, 1319 + tier * 2)
        descriptors += struct.pack('>III', target_model, texture_entry, mesh_entry) + source_desc[8:16]
        row = source_equip[(155 + tier) * 48:(156 + tier) * 48]
        target = bytearray([27, tier, row[34]])
        for attachment in range(8):
            model, bone = struct.unpack_from('>HH', row, 2 + attachment * 4)
            assert model in (source_model, 65535)
            assert bone <= 255
            target.extend([255 if model == 65535 else target_model, bone])
        target.extend(row[35:48])
        assert len(target) == 32
        # Native class-27 selection uses special NPC templates 137..140,
        # rather than inventory rows 108..111.
        # 108..111 are SHARED spear inventory templates. Only the separate
        # class-27 NPC path (137..140) may be changed for Katsuie.
        template = 137 + tier
        equip[template * 32:(template + 1) * 32] = target
        # Empires already remaps its high model IDs 210..213 to transform
        # records 143..146 inside sub_8215E2C0. Keep that native remapping.
        transforms[(143 + tier) * 48:(144 + tier) * 48] = source_transforms[source_model * 48:(source_model + 1) * 48]
    replacements[1578], replacements[1579] = bytes(equip), bytes(transforms)
    (OUT / 'katsuie-weapon-descriptors.bin').write_bytes(descriptors)
    manifest['katsuie_axes'] = {'models': [210, 211, 212, 213], 'templates': [137, 138, 139, 140],
                               'shared_spear_templates_preserved': [108, 109, 110, 111],
                               'extra_texture_entries': list(range(empires.count, empires.count + 4)),
                               'transforms': [143, 144, 145, 146],
                               'runtime_validation': 'pending'}

def stage(empires, replacements):
    source = ROOT / 'game_files'
    target = ROOT / 'empires-xl-test-data'
    if not target.exists():
        total = sum(p.stat().st_size for p in source.rglob('*') if p.is_file())
        assert shutil.disk_usage(ROOT).free > total + 4 * 1024**3
        shutil.copytree(source, target)
    # Rebuild the small index from the original on every run. Test payloads are
    # appended to a PRIVATE copy, never to the original archive or an ISO.
    path = target / 'data/LINKDATA_BNS.LNK'
    index_path = target / 'data/LINKDATA_BNS.IDX'
    original_size = empires.path.stat().st_size
    assert path.resolve().parent == (target / 'data').resolve()
    assert not path.samefile(empires.path)
    index = bytearray(empires.idx)
    new_count = max(empires.count, max(replacements) + 1)
    index.extend(bytes((new_count - empires.count) * 16))
    struct.pack_into('>I', index, 4, new_count)
    with path.open('r+b') as output:
        # Only discard prior test payloads appended beyond the original size.
        output.truncate(original_size)
        output.seek(original_size)
        for entry, data in sorted(replacements.items()):
            aligned = (output.tell() + 2047) & ~2047
            output.write(bytes(aligned - output.tell()))
            output.write(data)
            sectors = (len(data) + 2047) // 2048
            output.write(bytes(aligned + sectors * 2048 - output.tell()))
            struct.pack_into('>4I', index, 16 + entry * 16, aligned // 2048, sectors, len(data), 0)
    assert path.stat().st_size % 2048 == 0
    struct.pack_into('>I', index, 8, path.stat().st_size // 2048)
    index_path.write_bytes(index)
    with path.open('rb') as stream:
        for entry, expected in replacements.items():
            sector, sectors, size, flags = struct.unpack_from('>4I', index, 16 + entry * 16)
            stream.seek(sector * 2048)
            assert stream.read(size) == expected
    for entry in range(empires.count):
        if entry not in replacements:
            assert index[16 + entry * 16:32 + entry * 16] == empires.idx[16 + entry * 16:32 + entry * 16]
    def prefix_hash(path, length):
        result = hashlib.sha256()
        with path.open('rb') as stream:
            while length:
                block = stream.read(min(length, 8 * 1024**2))
                assert block
                result.update(block)
                length -= len(block)
        return result.hexdigest()
    assert prefix_hash(path, original_size) == prefix_hash(empires.path, original_size)
    untouched = sum(entry not in replacements for entry in range(empires.count))
    print(f'Staged {len(replacements)} changed/new entries; all {untouched} untouched original index records and original archive bytes verified')

if __name__ == '__main__':
    archive, replacements, manifest = prepare('--projectiles' in sys.argv)
    if '--axes' in sys.argv:
        katsuie_axes(archive, replacements, manifest)
        for entry, data in replacements.items():
            (OUT / f'converted-{entry}.bin').write_bytes(data)
        (OUT / 'counterpart-manifest.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(manifest))
    if '--stage' in sys.argv:
        stage(archive, replacements)
