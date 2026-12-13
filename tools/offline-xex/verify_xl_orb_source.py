"""Check the local donor's orb burst, variant costs and actual strum flags."""
from pathlib import Path
import json
import struct
from prepare_xl_projectiles import convert_record
from prepare_xl_effect_recipes import RECIPE_MAP

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'tools/offline-xex/xl-roster'
mods = ROOT / 'empires-rex10/gpu-xl-roster/mods/xl-roster'
ids = (mods / 'motochika-orb-ids.bin').read_bytes()
assert len(ids) == 24 and ids[:4] == b'XORB'
values = struct.unpack('>5I', ids[4:])
mapping = json.loads((OUT / 'projectile-candidates.json').read_text())['motochika']['xl_to_private_id']
assert values == tuple(mapping[str(i)] for i in [296,295,305,308,344])
source = (OUT / 'xl-bullet.bin').read_bytes()[16+296*84:16+297*84]
assert source[78] == 144
expected = convert_record(source)
struct.pack_into('>H', expected, 2, values[0])
expected[52] = values[0]
child = struct.unpack_from('>H', source, 82)[0]
expected[67] = mapping.get(str(child), child if child < 255 else 255)
expected[69] = RECIPE_MAP[144]
expected[70:72] = bytes(2)
bank = (mods / 'motochika-projectile-bank.bin').read_bytes()
assert bank[16+values[0]*72:16+(values[0]+1)*72] == expected
pac = (OUT / 'xl-888.bin').read_bytes()
control = struct.unpack_from('>I', pac, 16)[0]
states, attacks = struct.unpack_from('>II', pac, control+8)
start = control+16+states*32
costs, strums = {}, []
for i in range(attacks):
    row = pac[start+i*60:start+(i+1)*60]
    state = struct.unpack_from('>H', row, 2)[0]
    if row[39] & 8:
        strums.append(state)
    if state in (203,204):
        flags52, flags56 = struct.unpack_from('>II', row, 52)
        assert flags52 & 64
        costs[state] = 70 if flags56 & 16 else 90 if flags56 & 32 else 40
assert costs == {203:70, 204:40}
assert {153,154,155,156,157,158,159,160,161,168,174,175}.issubset(strums)
log = (ROOT / 'empires-rex10/runtime-xl-asset-probe.log').read_text()
session = log[log.rfind('Guest memory arena mapped:'):]
assert 'SM2 XL Musou probe: PASS 4/4 low-gauge rejections; R1+X=70 R1+Y=40' in session
report = dict(status='PASS: exact converted XL burst, strum flags, donor costs and native rejection probe',
              burst_source=296, burst_private=values[0], burst_effect_source=144,
              orb_private_ids=list(values[1:]), musou_costs=costs,
              donor_strum_states=strums, native_low_gauge_cases_passed=4,
              gameplay_verified=False)
(ROOT / 'empires-rex10/captures/2026-11-20/orb-detonation-verification.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report))
