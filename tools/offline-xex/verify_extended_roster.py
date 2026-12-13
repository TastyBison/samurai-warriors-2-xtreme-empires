"""Independent archive and native-probe evidence audit; no synthetic gameplay claim."""
import hashlib
import json
import re
import struct
import subprocess
from pathlib import Path
from xl_roster_inventory import Archive, OUT, ROOT
from prepare_xl_buff_effects import records
from prepare_xl_effect_recipes import recipes, definition_map, pack_recipes
from prepare_xl_effect_recipes import RECIPE_MAP

emp, xl = Archive('empires'), Archive('xl')
folder = ROOT / 'empires-xl-test-data/data'
index = (folder / 'LINKDATA_BNS.IDX').read_bytes()
count = struct.unpack_from('>I', index, 4)[0]
assert count == 3627
assert len(index) == 16 + count * 16
assert struct.unpack_from('>I', index, 8)[0] * 2048 == (folder / 'LINKDATA_BNS.LNK').stat().st_size

def staged(entry):
    sector, _, size, flags = struct.unpack_from('>4I', index, 16 + entry * 16)
    assert not flags
    with (folder / 'LINKDATA_BNS.LNK').open('rb') as stream:
        stream.seek(sector * 2048)
        return stream.read(size)

# HUD plate assets are separate from face.LZP menu expressions.
plate_metadata = (ROOT/'empires-rex10/gpu-xl-roster/mods/xl-roster/portrait-plate-ids.bin').read_bytes()
assert plate_metadata == b'XLPT' + struct.pack('>2I',3625,3626)
assert staged(3625) == xl.get(59)
assert staged(3626) == xl.get(60)

units, original = staged(66), emp.get(66)
# Independent code evidence: battle setup feeds byte6 to the body constructor.
# Do not merely repeat the converter's field assumption in the verifier.
setup = subprocess.check_output(['python', str(ROOT/'tools/offline-xex/asm_function.py'),
                                 '82140770'], cwd=ROOT, text=True)
assert '82140E14 lbz r4,6(r16)' in setup
assert '82140E10 clrlwi r5,r11,24' in setup
for officer in range(595):
    old, new = original[4 + officer * 44:4 + (officer + 1) * 44], units[4 + officer * 44:4 + (officer + 1) * 44]
    if officer in [169, 221]:
        assert all(a == b for i, (a, b) in enumerate(zip(old, new)) if i not in [6, 7])
        assert new[6] == (67 if officer == 169 else 66)
        assert new[7] == (113 if officer == 169 else 112)
    else:
        assert new == old
equipment = staged(1578)
assert len(equipment) == 149 * 32
assert equipment[:133 * 32] == emp.get(1578)[:133 * 32]
assert staged(1577)[:64 * 160] == emp.get(1577)
assert len(staged(1577)) == 68 * 160
assert len(staged(1579)) == 246 * 48
body_desc = (OUT / 'body-descriptors.bin').read_bytes()
assert body_desc[:64 * 16] == emp.data[0x15430:0x15830]
weapon_desc = (OUT / 'weapon-descriptors.bin').read_bytes()
assert weapon_desc[:206 * 16] == emp.data[0x15830:0x15830 + 206 * 16]
motion_desc = (OUT / 'motion-descriptors.bin').read_bytes()
assert motion_desc[:106 * 12] == emp.data[0x16590:0x16590 + 106 * 12]
for model, motion in [(66, 112), (67, 113)]:
    body_start = struct.unpack_from('>H', body_desc, model * 16)[0]
    donor_start = 610 if model == 66 else 615
    for i in range(5):
        assert staged(body_start + i) == xl.get(donor_start + i)
    main, aux = struct.unpack_from('>HH', motion_desc, motion * 12)
    blob = staged(main)
    control = struct.unpack_from('>I', blob, 16)[0]
    assert struct.unpack_from('>II', blob, control + 8) == (290, 140)
    assert len(blob) == control + 16 + 290 * 32 + 140 * 48
    assert staged(aux) == xl.get(887 if model == 66 else 889)

source_fx = records(xl.get(xl.names.index('/effect/EFFECT_DEF_ALL_ORIG_1P.BIN')))
source_recipes = recipes(xl)
effect_mapping = definition_map(source_recipes)
effect_count = 396 + len(effect_mapping)
assert (OUT/'effect-recipes.bin').read_bytes() == pack_recipes(source_recipes, effect_mapping)
assert (ROOT/'empires-rex10/gpu-xl-roster/mods/xl-roster/effect-recipes.bin').read_bytes() == (OUT/'effect-recipes.bin').read_bytes()
source_bullets = (OUT/'xl-bullet.bin').read_bytes()
projectile_maps = json.loads((OUT/'projectile-candidates.json').read_text())
effect_links = 0
for character, info in projectile_maps.items():
    bank = (ROOT/f'empires-rex10/gpu-xl-roster/mods/xl-roster/{character}-projectile-bank.bin').read_bytes()
    for source_id, target_id in info['xl_to_private_id'].items():
        # Xbox XL constructor88142218 reads byte78; Empires82132838 reads69.
        source_effect = source_bullets[16 + int(source_id)*84 + 78]
        if source_effect in RECIPE_MAP:
            assert bank[16 + target_id*72 + 69] == RECIPE_MAP[source_effect]
            effect_links += 1
assert effect_links == 27
fx_count = 0
for entry, name in enumerate(emp.names):
    if not name.startswith('/effect/EFFECT_DEF_') or not name.endswith('.BIN'):
        continue
    rows = records(staged(entry))
    assert len(rows) == effect_count
    assert rows[:395] == records(emp.get(entry))
    assert rows[395] == b''
    for source, target in effect_mapping.items():
        assert rows[target] == source_fx[source]
    fx_count += 1
assert fx_count == 58

log = (ROOT / 'empires-rex10/runtime-xl-asset-probe.log').read_text()
session = log[log.rfind('Guest memory arena mapped:'):]
assert session.count('SM2 XL actor-class probe: PASS 7/7 native officer/special classifications') == 2
assert 'SM2 XL equipment bounds probe: PASS 20/20 initial/reload boundary cases' in session
assert 'SM2 XL weapon bounds probe: PASS 64/64 private attachment records; table_count=246' in session
assert 'SM2 XL attachment mode7 probe: PASS 32/32 donor routing and native-mode preservation cases' in session
# No attachment may be redirected to the first out-of-range transform row.
assert 'sw2e_xl_pool_8215E424' not in (ROOT/'empires-rex10/src/recomp/XlPoolHooks.inc').read_text()
assert 'sw2e_xl_pool_8215E424' not in (ROOT/'empires-rex10/samurai_warriors_2_empires_manifest.toml').read_text()
assert 'SM2 XL effect recipe probe: PASS 18/18 private recipes' in session
assert 'event fallback probe: PASS 20/20 private effect IDs' in session
for model, motion, template in [(66, 112, 143), (67, 113, 147)]:
    assert f'SM2 XL native constructor probe: PASS body={model} motion={motion} equipment={template}' in session
    found = re.search(rf'model={model} parsed=1 render_resource=(0x[0-9a-f]+) bones=(\d+) motion={motion} flags=0x80000000 states=(0x[0-9a-f]+)', session)
    assert found and int(found[1], 16) and int(found[2]) > 21 and int(found[3], 16)
    row = equipment[template * 32:(template + 1) * 32]
    for slot in range(8):
        weapon, bone = row[3 + slot * 2:5 + slot * 2]
        if weapon == 255:
            continue
        found = re.search(rf'model={model} slot={slot} weapon={weapon} bone={bone} render_resource=(0x[0-9a-f]+)', session)
        assert found and int(found[1], 16)
assert not re.search(r'\[error\].*\[gpu\]|\[gpu\].*\[error\]', session)
assert 'SM2 XL native constructor probe: FAIL' not in session
default_exe = ROOT / 'empires-rex10/gpu-hp-colour/samurai_warriors_2_empires.exe'
assert hashlib.sha256(default_exe.read_bytes()).hexdigest().upper() == 'EDEB42BD4417E434B5CCA078C87AC9570485D093C2839E28064D55F2BEF5CDA9'
report = dict(status='PASS: archive invariants and native resource parsing',
              gameplay_verified=False, original_generic_officers_preserved=593,
              shared_equipment_rows_preserved=133, stock_body_slots_preserved=64,
              stock_weapon_model_slots_preserved=206, stock_motion_descriptors_preserved=106,
              effect_banks=58, original_effect_rows_preserved_per_bank=395,
              native_probe_characters=['Toshiie', 'Motochika'],
              native_actor_constructor_selection_verified=True,
              native_officer_classification_cases_passed=14,
              equipment_attachment_boundary_cases_passed=20,
              private_weapon_bounds_initializer_cases_passed=64,
              xl_attachment_mode_cases_passed=32,
              imported_projectile_effect_recipes=18, private_effect_definitions=effect_count-396,
              verified_projectile_effect_links=effect_links,
              native_event_fallback_cases_passed=20,
              limitations=['Visual capture unavailable: repeated Windows capture timeouts',
                           'Combat, menu previews and effects not visually verified',
                           'User confirmed XXXY crash fixed, correct projectile rendering and R1+Y count/placement',
                           'User confirmed orb detonations; live log records five-orb and one-orb bursts',
                           'Foot alignment and remaining XL special mechanics incomplete'])
path = ROOT / 'empires-rex10/captures/2026-11-20/extended-roster-verification.json'
path.write_text(json.dumps(report, indent=2))
print(json.dumps(report))
