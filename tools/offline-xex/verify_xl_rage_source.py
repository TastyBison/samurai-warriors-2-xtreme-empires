"""Check the imported buff against the local XL binary and generated PPC."""
import json
import struct
import subprocess
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
xl = (ROOT / 'tools/offline-xex/xl-sections/88000600_.rdata.bin').read_bytes()
emp = (ROOT / 'tools/offline-xex/empires/82000600_.rdata.bin').read_bytes()
assert struct.unpack_from('>f', xl, 0x88010000 - 13808 - 0x88000600)[0] == struct.unpack('>f', bytes.fromhex('3fcccccd'))[0]
assert struct.unpack_from('>f', emp, 28532 - 0x600)[0] == struct.unpack('>f', bytes.fromhex('3f99999a'))[0]
pac = (ROOT / 'tools/offline-xex/xl-roster/xl-886.bin').read_bytes()
control = struct.unpack_from('>I', pac, 16)[0]
states, attacks = struct.unpack_from('>II', pac, control + 8)
start = control + 16 + states * 32
buffs = [(i, struct.unpack_from('>H', pac, start+i*60+2)[0], pac[start+i*60+5])
         for i in range(attacks) if struct.unpack_from('>I', pac, start+i*60+56)[0] & 8]
assert buffs == [(53, 203, 43)]

def asm(address, directory=None):
    args = ['python', str(ROOT/'tools/offline-xex/asm_function.py'), address]
    if directory:
        args.append(directory)
    return subprocess.check_output(args, cwd=ROOT, text=True)

activation = asm('88132478', 'sw2xl-recomp-main/generated/sw2xl_us')
assert '88133734 lwz r11,56(r23)' in activation
assert '88133738 rlwinm. r10,r11,0,28,28' in activation
assert '8813373C li r11,1800' in activation
assert '88133744 sth r11,1116(r28)' in activation
native_damage = asm('82147FC0')
for instruction in ['82148034 beq cr6,0x8214803c',
                    '82148048 beq cr6,0x82148050',
                    '82148050 lwz r11,1248(r9)']:
    assert instruction in native_damage
assert '8215625C cmpwi cr6,r11,0' in asm('82156148')
manifest = (ROOT/'empires-rex10/samurai_warriors_2_empires_manifest.toml').read_text()
hooks = {}
for block in manifest.split('[[entrypoint.midasm_hook]]')[1:]:
    block = block.split('\n[')[0]
    name = re.search(r'name = "([^"]+)"', block)[1]
    address = int(re.search(r'address = (0x[0-9A-Fa-f]+)', block)[1], 16)
    registers = re.findall(r'"([^"]+)"', re.search(r'registers = \[([^\]]+)\]', block)[1])
    hooks[name] = dict(address=address, registers=registers)
for name, pc, registers in [
    ('outgoing', 0x82148034, ['cr6', 'f30', 'r31']),
    ('incoming', 0x82148048, ['cr6', 'f30', 'r9']),
    ('restore', 0x82148050, ['f30']),
    ('armour', 0x8215625C, ['r11', 'r30'])]:
    hook = hooks['sw2e_xl_rage_' + name]
    assert hook['address'] == pc and hook['registers'] == registers
log = (ROOT/'empires-rex10/runtime-xl-asset-probe.log').read_text()
session = log[log.rfind('Guest memory arena mapped:'):]
assert 'SM2 XL rage native probe: PASS 32/32 damage/passive/restoration cases' in session
assert not re.search(r'\[error\].*SM2 XL rage native probe', session)
report = dict(status='PASS: local XL source/binary, native hook locations and native damage probe',
              activation_state=203, donor_attack_row=53, trigger_frame=43,
              duration_ticks=1800, outgoing_and_incoming_multiplier=1.6,
              native_passive_when_unbuffed=1.2,
              native_damage_cases_passed=32, gameplay_verified=False)
(ROOT/'empires-rex10/captures/2026-11-20/toshiie-rage-source-verification.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report))
