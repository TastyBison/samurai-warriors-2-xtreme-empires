"""Prepare Gracia's private XL import without modifying a runtime or a save.

Uses the owner's local donor files. Campaign-slot integration is deliberately
separate: 415 is Empires' invalid-officer sentinel, not a free character slot.
"""
from pathlib import Path
import hashlib
import json
import re
import struct

from xl_roster_inventory import Archive, ROOT
from prepare_xl_counterparts import convert_main, verify
from prepare_xl_projectiles import attack_ids, convert_record
from inspect_ui_archive import texture

OUT = ROOT / 'tools/offline-xex/gracia'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def atlas(textures):
    result = bytearray(struct.pack('>4I', 0x33B59, len(textures), 16, 0)
                       + bytes(len(textures) * 8))
    for i, data in enumerate(textures):
        result.extend(bytes(-len(result) % 16))
        struct.pack_into('>II', result, 16 + i * 8, len(result) // 16, len(data))
        result.extend(data)
    for i, data in enumerate(textures):
        assert extract_texture(result, i) == data
    return bytes(result)


def extract_texture(data, index):
    assert struct.unpack_from('>I', data)[0] == 0x33B59
    count = struct.unpack_from('>I', data, 4)[0]
    assert index < count
    offset, size = struct.unpack_from('>II', data, 16 + index * 8)
    result = bytes(data[offset * 16:offset * 16 + size])
    assert len(result) == size and result[:8] == b'G1TG0040'
    return result


def slot_audit():
    """Inventory actual instructions, never blindly patch numeric constants."""
    sites = []
    pattern = re.compile(r'(?:cmpwi|cmplwi) cr\d+,r\d+,(?:399|400|414|415)$'
                         r'|li r\d+,(?:400|415|416)$')
    for path in (ROOT / 'empires-rex10/generated/default').glob('*recomp.*.cpp'):
        for fn in re.finditer(r'DEFINE_REX_FUNC\(sub_([0-9A-F]+)\) \{(.*?)(?=\nDEFINE_REX_FUNC|\Z)',
                              path.read_text(), re.S):
            pc = int(fn[1], 16)
            for line in fn[2].splitlines():
                if line.startswith('loc_'):
                    pc = int(line[4:].rstrip(':'), 16)
                if not line.strip().startswith('// '):
                    continue
                instruction = line.strip()[3:]
                if pattern.fullmatch(instruction):
                    sites.append(dict(address=f'{pc:08X}', function=fn[1],
                                      instruction=instruction, reviewed=False))
                pc += 4
    assert any(s['address'] == '821618F4' for s in sites)
    return dict(status='inventory only; no numeric bounds patched',
                existing_stock_officers='0..399', existing_custom_officers='400..414',
                invalid_officer_sentinel=415,
                proposed_new_officer=416,
                warning='416 is a proposal, not an enabled roster slot. Keep sentinel415 and all custom slots.',
                required=['officer allocation/accessors', 'selection list capacities and filtering',
                          'campaign initialization and scenario placement', 'AI/faction enumeration',
                          'save serialization and old-save migration', 'name/portrait/voice resolution'],
                sites=sites)


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    xl = Archive('xl')
    outputs = {}

    def write(name, data, donor=None):
        (OUT / name).write_bytes(data)
        outputs[name] = dict(bytes=len(data), sha256=sha(data), donor=donor)

    assert xl.names[890].endswith('/garasha_act.pac')
    assert xl.names[891].endswith('/garasha_p.pac')
    assert xl.names[620].endswith('/L52_garasha.g1t')
    for index, name in [(620, 'body-texture.g1t'), (621, 'body-mesh.g1m'),
                        (622, 'face-animation.g1a'), (623, 'body-ogs.pac'),
                        (624, 'body-oge.pac'), (829, 'body-alternate-texture.g1t'),
                        (891, 'player.pac'), (61, 'hud-portrait.g1t')]:
        write(name, xl.get(index), index)
    write('model-parameters.bin', xl.get(450)[28 * 160:29 * 160], 450)
    units = xl.get(66)
    unit = units[4 + 31 * 44:4 + 32 * 44]
    assert len(unit) == 44 and unit[6:8] == bytes([28, 28])
    write('unitbase-source.bin', unit, 66)
    source = xl.get(890)
    write('action-source.pac', source, 890)

    # Preserve exact XL projectile records including recursively referenced
    # children. The staged conversion disables unimplemented effect dispatch;
    # its name and report must never imply it is the finished combat import.
    assert xl.names[454] == '/Action/Bullet.bt2'
    bullets = xl.get(454)
    assert len(bullets) == 16 + 364 * 84
    write('projectile-bank-source.bt2', bullets,454)
    from xl_roster_inventory import OUT as PRIOR
    stock = (PRIOR / 'empires-bullet.bin').read_bytes()
    direct = attack_ids(source)
    needed = {i for i in direct if i not in (0,65535)}
    pending = list(needed)
    while pending:
        parent = pending.pop()
        child = struct.unpack_from('>H', bullets, 16 + parent * 84 + 82)[0]
        assert child == 65535 or child < 364
        if child not in (0,65535) and child not in needed:
            needed.add(child)
            pending.append(child)
    stock_children = {stock[16 + i * 72 + 67] for i in range(256)}
    free = [i for i in range(254, 213, -1) if i not in direct and i not in stock_children]
    assert len(free) >= len(needed)
    mapping = dict(zip(sorted(needed), free))
    converted, omitted = convert_main(source, mapping)
    verify(source, converted, mapping)
    assert not omitted
    write('action-converted.candidate.pac', converted, 890)
    bank = bytearray(stock)
    projectile_rows = []
    for original in sorted(direct | needed):
        record = bullets[16 + original * 84:16 + (original + 1) * 84]
        write(f'projectile-source-{original:03d}.bin', record)
        row = dict(donor=original, direct=original in direct,
                   effect_recipe=record[78], child=struct.unpack_from('>H', record, 82)[0],
                   source_sha256=sha(record), private=mapping.get(original),
                   runtime_verified=False)
        projectile_rows.append(row)
        if original not in mapping:
            continue
        target = mapping[original]
        native = convert_record(record)
        struct.pack_into('>H', native, 2, target)
        native[52] = target
        child = row['child']
        native[67] = mapping.get(child, child if child < 255 else 255)
        native[69] = 255  # Never substitute unrelated stock visuals.
        native[70:72] = bytes(2)
        bank[16 + target * 72:16 + (target + 1) * 72] = native
    for i in range(256):
        if i not in mapping.values():
            assert bank[16+i*72:16+(i+1)*72] == stock[16+i*72:16+(i+1)*72]
    write('projectile-bank-no-effects.candidate.bin', bytes(bank))
    recipes = []
    at = 0x8802DEB0 - xl.rbase
    for recipe in sorted({r['effect_recipe'] for r in projectile_rows} - {255}):
        assert recipe < 156
        recipes.append(dict(source=recipe,
            efb=list(struct.unpack_from('>II', xl.rdata, at + recipe * 8))
                + [struct.unpack_from('>I', xl.rdata, at + 2496 + recipe * 4)[0]],
            flags=list(struct.unpack_from('>II', xl.rdata, at + 1248 + recipe * 8))
                + [struct.unpack_from('>I', xl.rdata, at + 3120 + recipe * 4)[0]],
            **{key: xl.rdata[at + offset + recipe] for key, offset in
               [('transform',3744),('gate',3904),('group',4064),('sound',4224),
                ('extra',4384),('family',4544)]}))
    # Keep exact emitter definitions and their texture atlas for the next
    # runtime step, rather than only saving numeric effect IDs.
    from prepare_xl_buff_effects import records
    effect_index = xl.names.index('/effect/EFFECT_DEF_ALL_ORIG_1P.BIN')
    source_effects = records(xl.get(effect_index))
    effect_ids = sorted({i for row in recipes for i in row['efb']} - {433})
    for effect in effect_ids:
        assert effect < len(source_effects)
        data = source_effects[effect]
        assert data[:4] == bytes.fromhex('00424645')
        write(f'effect-source-{effect:03d}.efb',data,effect_index)
    texture_index = xl.names.index('/effect/EFFECT_TM2.BIN')
    write('effect-textures-source.bin',xl.get(texture_index),texture_index)

    # Keep source gesture/event details accessible without reparsing the PAC.
    action_start = struct.unpack_from('>I',source,16)[0]
    controls = source[action_start+16:action_start+16+290*32]
    write('control-states-source.bin',controls,890)
    (OUT/'special-control-records.json').write_text(json.dumps([
        dict(state=i,record=list(controls[i*32:(i+1)*32]))
        for i in range(200,240)],indent=2)+'\n')

    faces = xl.get(26)
    face_textures = [extract_texture(faces, i) for i in range(112, 116)]
    portraits = atlas(face_textures)
    write('portraits.tl', portraits, 26)
    from PIL import Image
    preview = Image.new('RGBA', (4 * 128, 128), '#303030')
    for i in range(4):
        portrait = texture(portraits, i)
        assert portrait.size == (128,128)
        preview.alpha_composite(portrait, (i*128,0))
    preview.save(OUT / 'portrait-preview.png')

    equip = xl.get(451)
    transforms = xl.get(452)
    weapon_atlas = xl.get(75)
    pictures, weapons = [], []
    native_equipment, native_weapons, native_transforms = bytearray(),bytearray(),bytearray()
    native_inventory = bytearray(b'XLWI'+struct.pack('>I',4))
    model_map = {170+i:246+i for i in range(4)} | {175+i:250+i for i in range(4)}
    names_at = 0x88028538 - xl.rbase
    fixed = xl.rdata[0x8800F56A-xl.rbase+28*19:0x8800F56A-xl.rbase+29*19]
    assert fixed[0] == 143 and fixed[2] == 8
    for tier in range(4):
        donor_item = 140 + tier
        row = equip[donor_item*48:(donor_item+1)*48]
        assert row[:2] == bytes([28,tier])
        write(f'weapon-tier-{tier+1}-equipment-source.bin', row, 451)
        converted_row = bytearray([32,tier,row[34]])
        components = []
        for attachment in range(8):
            model, bone = struct.unpack_from('>HH', row, 2 + attachment*4)
            assert bone <= 255
            converted_row.extend([model_map[model] if model != 65535 else 255,bone])
            if model == 65535:
                continue
            desc = xl.data[0xB370+model*16:0xB370+(model+1)*16]
            tex, mesh = struct.unpack_from('>II', desc)
            for index, suffix in [(tex, 'g1t'), (mesh,'g1m')]:
                write(f'weapon-model-{model}.{suffix}', xl.get(index), index)
            write(f'weapon-model-{model}-transform.bin', transforms[model*48:(model+1)*48],452)
            components.append(dict(donor_model=model,bone=bone,texture=tex,mesh=mesh))
        pointer = struct.unpack_from('>I',xl.rdata,names_at+donor_item*4)[0]-xl.rbase
        name = xl.rdata[pointer:xl.rdata.index(0,pointer)].decode('ascii')
        pictures.append(extract_texture(weapon_atlas,donor_item))
        converted_row.extend(row[35:48])
        assert len(converted_row)==32
        native_equipment.extend(converted_row)
        item = 176+tier
        inventory = bytearray([item,0]+[10]*8+[0]*8+[2*(tier+1),0])
        if tier==3:
            inventory[1]=fixed[1]
            inventory[2:10]=fixed[3:11]
            inventory[10:18]=fixed[11:19]
            inventory[18]=fixed[2]
        attack = xl.rdata[0x8800EA14-xl.rbase+donor_item]
        assert len(name.encode('ascii'))<64
        native_inventory.extend(struct.pack('>3I',donor_item,149+tier,attack)
                                +inventory+name.encode('ascii').ljust(64,b'\0'))
        weapons.append(dict(tier=tier+1,source_item=donor_item,name=name,
                            base_attack=xl.rdata[0x8800EA14-xl.rbase+donor_item],
                            fourth_fixed_record=list(fixed) if tier==3 else None,
                            components=components))
    write('weapon-pictures.tl', atlas(pictures),75)
    write('weapon-equipment.candidate.bin',bytes(native_equipment))
    write('weapon-items.candidate.bin',bytes(native_inventory))
    for donor,target in sorted(model_map.items(),key=lambda item:item[1]):
        desc = xl.data[0xB370+donor*16:0xB370+(donor+1)*16]
        native_weapons.extend(struct.pack('>I',target)+desc)
        native_transforms.extend(transforms[donor*48:(donor+1)*48])
    write('weapon-descriptors-source-indexed.candidate.bin',bytes(native_weapons))
    write('weapon-transforms.candidate.bin',bytes(native_transforms))
    # Archive indices in these descriptors remain DONOR indices and cannot be
    # loaded until the isolated archive append assigns and rewrites each one.
    proposed_unit = bytearray(unit)
    proposed_unit[6:8] = bytes([68,114])
    write('unitbase-needs-name-routing.candidate.bin',bytes(proposed_unit))
    audit = slot_audit()
    (OUT/'new-slot-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
    manifest = dict(character='Gracia',source_key='garasha',donor_unitbase=31,
        start_unlocked_requested=True,
        donor_body=28,donor_motion=28,donor_action=890,donor_player=891,
        donor_portraits=list(range(112,116)),donor_hud=61,
        status='offline assets prepared; new campaign slot and runtime integration pending',
        installed=False,game_launched=False,existing_files_modified=False,
        proposed_private_ids=dict(body=68,motion=114,equipment=list(range(149,153)),
                                  weapon_models=list(range(246,254)),items=list(range(176,180)),
                                  unitbase=595,campaign_officer=416),
        preserved_invalid_sentinel=415,custom_slots_preserved=list(range(400,415)),
        projectiles=projectile_rows,effect_recipes=recipes,effect_definitions=effect_ids,weapons=weapons,
        candidate_descriptor_warning='Donor archive indices and names require relocation before runtime loading.',
        required_runtime_work=['new campaign slot allocation, enumeration, names and serialization',
            'private body/motion/weapon cache extension and actor classification',
            'Gracia projectile recipes, emitter families and special actions',
            'weapon inventory, blacksmith progression and fourth-weapon bonuses',
            'portrait and HUD routing, attack voices, dialogue mapping',
            'manual battle, menu, campaign and save/reload verification'],
        outputs=outputs)
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(dict(status=manifest['status'],files=len(outputs),
                          projectile_records=len(projectile_rows),effects=len(recipes),
                          weapon_names=[w['name'] for w in weapons],
                          slot_audit_sites=len(audit['sites']),output=str(OUT)),indent=2))


if __name__ == '__main__':
    build()
