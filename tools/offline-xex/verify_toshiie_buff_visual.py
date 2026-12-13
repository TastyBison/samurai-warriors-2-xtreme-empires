"""Verify XL aura29 dispatch and the staged pair without starting either game."""
import json
import struct
import subprocess
from xl_roster_inventory import Archive, ROOT
from prepare_xl_buff_effects import records

xl = Archive('xl')
# XL's byte-indexed jump dispatch: aura29 -> case88196374 ->220/219.
dispatch = xl.rdata[0x8802FA58 - xl.rbase + 29]
assert 0x88196180 + dispatch * 4 == 0x88196374
def asm(address):
    return subprocess.check_output(['python', 'tools/offline-xex/asm_function.py',
        address, 'sw2xl-recomp-main/generated/sw2xl_us'], cwd=ROOT, text=True)
switch = asm('88196130')
assert '88196374 li r6,219' in switch
assert '88196378 li r5,220' in switch
assert '88196390 bl 0x88195ed8' in switch
assert '88195ED8 b 0x88194a28' in asm('88195ED8')
attach = asm('88194A28')
for instruction in ['88194AA0 mr r3,r27', '88194A94 ori r6,r31,9',
                    '88194A9C addi r4,r28,48', '88194A90 li r11,3',
                    '88194AC0 mr r3,r26', '88194AB0 li r11,0']:
    assert instruction in attach
donor = records(xl.get(xl.names.index('/effect/EFFECT_DEF_ALL_ORIG_1P.BIN')))
emp = Archive('empires')
folder = ROOT / 'empires-xl-test-data/data'
index = (folder/'LINKDATA_BNS.IDX').read_bytes()
banks = 0
with (folder/'LINKDATA_BNS.LNK').open('rb') as stream:
    for entry, name in enumerate(emp.names):
        if not name.startswith('/effect/EFFECT_DEF_') or not name.endswith('.BIN'):
            continue
        sector, _, size, flags = struct.unpack_from('>4I', index, 16 + entry * 16)
        assert not flags
        stream.seek(sector * 2048)
        rows = records(stream.read(size))
        assert len(rows) == 418 and rows[416:] == [donor[220], donor[219]]
        assert rows[:395] == records(emp.get(entry)) and rows[395] == b''
        banks += 1
assert banks == 58
report = dict(status='PASS', source_aura=29, xl_effect_pair=[220,219],
              private_effect_pair=[416,417], attachment='chest transform +48',
              groups=[3,0], flags=9, verified_banks=banks,
              build_passed=True, game_launched=False, visual_confirmation_pending=True)
out = ROOT/'empires-rex10/captures/2026-11-21/toshiie-buff-visual-verification.json'
out.write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(report))
