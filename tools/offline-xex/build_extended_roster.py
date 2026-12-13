"""Private four-officer asset build, preserving every shared generic asset."""
import struct
import json
import sys
from xl_roster_inventory import Archive, OUT
from prepare_xl_counterparts import prepare, katsuie_axes, convert_main, verify, stage
from prepare_xl_buff_effects import add_buff_effects


def build(write_stage=False):
    emp, replacements, manifest = prepare(True)
    xl = Archive('xl')
    katsuie_axes(emp, replacements, manifest)
    next_entry = max(replacements) + 1

    def append(blob):
        nonlocal next_entry
        result = next_entry
        replacements[result] = blob
        next_entry += 1
        return result

    body_desc = bytearray(emp.data[0x15430:0x15830])
    body_desc.extend(bytes(4 * 16))
    for model in range(64, 68):
        struct.pack_into('>HH', body_desc, model * 16, 65535, 65535)
    motion_desc = bytearray(emp.data[0x16590:0x16590 + 106 * 12])
    motion_desc.extend(bytes(8 * 12))
    params = bytearray(emp.get(1577))
    assert len(params) == 64 * 160
    params.extend(bytes(4 * 160))
    source_params = xl.get(450)
    unitbase = bytearray(emp.get(66))
    mappings = json.loads((OUT / 'projectile-candidates.json').read_text())
    characters = [('toshiie', 221, 66, 112, 26, 610, 886, 130),
                  ('motochika', 169, 67, 113, 27, 615, 888, 135)]
    report = []
    for key, officer, model, motion, donor_model, donor_body, donor_main, equip in characters:
        start = next_entry
        for offset in range(5):
            append(xl.get(donor_body + offset))
        append(xl.get(donor_body))  # Same texture for the alternate-body request.
        desc = bytearray(emp.data[0x15430:0x15440])
        struct.pack_into('>HH', desc, 0, start, start)
        body_desc[model * 16:(model + 1) * 16] = desc
        params[model * 160:(model + 1) * 160] = source_params[donor_model * 160:(donor_model + 1) * 160]
        projectile_map = {int(k): v for k, v in mappings[key]['xl_to_private_id'].items()}
        source = xl.get(donor_main)
        converted, omitted = convert_main(source, projectile_map)
        verify(source, converted, projectile_map)
        assert not omitted
        main_entry, aux_entry = append(converted), append(xl.get(donor_main + 1))
        desc = bytearray(emp.data[0x16590:0x16590 + 12])
        struct.pack_into('>HH', desc, 0, main_entry, aux_entry)
        motion_desc[motion * 12:(motion + 1) * 12] = desc
        # Native battle setup82140E14 reads body from +6, not +5.
        # Keep +5's original identity/voice selector untouched.
        unitbase[4 + officer * 44 + 6] = model
        unitbase[4 + officer * 44 + 7] = motion
        # Equipment tier, portrait/voice selector and campaign identity stay native.
        report.append(dict(name=key, officer=officer, model=model, motion=motion,
                           body_archive=start, action_archive=main_entry,
                           equipment_source=equip))
    replacements[66] = bytes(unitbase)
    replacements[1577] = bytes(params)
    # Existing Kojirō has a different XL skeleton mesh despite matching texture.
    replacements[1765] = xl.get(631)

    weapon_desc = bytearray(emp.data[0x15830:0x15830 + 214 * 16])
    weapon_desc.extend(bytes(32 * 16))
    katsuie_desc = (OUT / 'katsuie-weapon-descriptors.bin').read_bytes()
    for i in range(4):
        weapon_desc[(210 + i) * 16:(211 + i) * 16] = katsuie_desc[i * 20 + 4:(i + 1) * 20]
    equipment = bytearray(replacements[1578])
    equipment.extend(bytes(8 * 32))
    transforms = bytearray(replacements[1579])
    assert len(transforms) == 147 * 48
    transforms.extend(bytes((246 - 147) * 48))
    source_equip, source_transforms = xl.get(451), xl.get(452)
    source_models = set()
    for index in [*range(130, 134), *range(135, 139), *range(150, 154)]:
        for attachment in range(8):
            value = struct.unpack_from('>H', source_equip, index * 48 + 2 + attachment * 4)[0]
            if value != 65535:
                source_models.add(value)
    primary = {190 + i: 206 + i for i in range(4)}
    remaining = sorted(source_models - primary.keys())
    assert len(remaining) == 32
    model_map = {**primary, **dict(zip(remaining, range(214, 246)))}
    texture_entries = {}
    for donor, target in sorted(model_map.items()):
        desc = bytearray(xl.data[0xB370 + donor * 16:0xB370 + (donor + 1) * 16])
        tex, mesh = struct.unpack_from('>II', desc)
        if tex != 65535 and tex not in texture_entries:
            texture_entries[tex] = append(xl.get(tex))
        target_tex = texture_entries.get(tex, 65535)
        target_mesh = append(xl.get(mesh)) if mesh != 65535 else 65535
        struct.pack_into('>II', desc, 0, target_tex, target_mesh)
        weapon_desc[target * 16:(target + 1) * 16] = desc
        transform = target - 67 if target in range(206, 214) else target
        # XL's extra back-mounted props have no transform-table row. Their
        # attachment flags select the native untransformed model path.
        value = source_transforms[donor * 48:(donor + 1) * 48]
        assert len(value) in [0, 48]
        transforms[transform * 48:(transform + 1) * 48] = value or bytes(48)
    assert len(transforms) == 246 * 48

    for source_start, target_start, category in [(130, 141, 30), (135, 145, 31), (150, 133, 26)]:
        for tier in range(4):
            row = source_equip[(source_start + tier) * 48:(source_start + tier + 1) * 48]
            target = bytearray([category, tier, row[34]])
            for attachment in range(8):
                model, bone = struct.unpack_from('>HH', row, 2 + attachment * 4)
                assert bone <= 255
                target.extend([255 if model == 65535 else model_map[model], bone])
            target.extend(row[35:48])
            assert len(target) == 32
            equipment[(target_start + tier) * 32:(target_start + tier + 1) * 32] = target
    # Shared generic inventory and body resources are never replaced.
    original_equip = emp.get(1578)
    for i in range(133):
        assert equipment[i * 32:(i + 1) * 32] == original_equip[i * 32:(i + 1) * 32]
    original_units = emp.get(66)
    for i in range(595):
        if i not in [169, 221]:
            assert unitbase[4 + i * 44:4 + (i + 1) * 44] == original_units[4 + i * 44:4 + (i + 1) * 44]
    replacements[1578], replacements[1579] = bytes(equipment), bytes(transforms)
    (OUT / 'weapon-transforms.bin').write_bytes(transforms)
    for name, blob in [('body-descriptors.bin', body_desc), ('motion-descriptors.bin', motion_desc),
                       ('weapon-descriptors.bin', weapon_desc)]:
        (OUT / name).write_bytes(blob)
    manifest['extended_counterparts'] = report
    # Separate256px HUD plates; face.LZP only supplies menu/dialogue images.
    plate_ids = [append(xl.get(59)), append(xl.get(60))]
    (OUT / 'portrait-plate-ids.bin').write_bytes(b'XLPT' + struct.pack('>2I', *plate_ids))
    manifest['private_hud_plates'] = dict(toshiie=plate_ids[0], motochika=plate_ids[1])
    manifest['katsuie_buff_effects'] = add_buff_effects(emp, xl, replacements)
    manifest['weapon_model_map'] = model_map
    manifest['limitations'] = ['Gameplay validation pending', 'New officer portraits/voices not imported',
                               'XL-specific effect and special-action code still requires porting']
    (OUT / 'extended-roster-manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    if write_stage:
        stage(emp, replacements)
    print(json.dumps(dict(changed_entries=len(replacements), entries=next_entry,
                          characters=report, weapon_models=len(model_map))))


if __name__ == '__main__':
    build('--stage' in sys.argv)
