"""Static evidence checks only; does not run or inspect a game process."""
from pathlib import Path
import json, re, struct, hashlib

root = Path(__file__).resolve().parents[2]
emp = root / 'empires-rex10/generated/default/samurai_warriors_2_empires_recomp.34.cpp'
xl = root / 'sw2xl-recomp-main/generated/sw2xl_us/samurai_warriors_2_recomp.17.cpp'

def function(path, address):
    pattern = r'DEFINE_REX_FUNC\(sub_' + address + r'\) \{(.*?)(?=\nDEFINE_REX_FUNC|\Z)'
    return re.search(pattern, path.read_text(), re.S)[1]

e = function(emp, '822BB100')
x = function(xl, '882609B0')
assert '// lhz r10,920(r30)' in e  # The HP set by the attacked-officer update.
assert '// lhz r9,924(r30)' in e  # Its maximum HP.
for text, colour_register, upper, lower, offset in [
    (e, 9, -25561, 9312, 4832),
    (e, 11, 20519, 9312, 4752),
    (x, 9, 20046, 18880, 4432),
    (x, 11, 10318, 18880, 4352),
]:
    assert f'// lis r{colour_register},{upper}' in text
    assert f'// ori r{colour_register},r{colour_register},{lower}' in text
    assert f'// std r{colour_register},{offset}(r31)' in text

# Cross-check the Empires pair directly against decoded disc instructions.
code = (root / 'tools/offline-xex/empires/820D0000_.text.bin').read_bytes()
assert struct.unpack_from('>II', code, 0x822BB334 - 0x820D0000) == (0x3D209C27, 0x61292460)
assert struct.unpack_from('>II', code, 0x822BB384 - 0x820D0000) == (0x3D605027, 0x616B2460)

patch = (root / 'empires-rex10/src/recomp/TargetHpColours.h').read_text()
assert '0x9C272460' in patch and '0x4E4E49C0' in patch
assert '0x50272460' in patch and '0x284E49C0' in patch
report = {
    'verification': 'PASS: static donor/original checks and decoded Empires instructions',
    'empires_draw': '0x822BB100', 'xl_draw': '0x882609B0',
    'current_health': {'original_rgba': '9C272460', 'replacement_rgba': '4E4E49C0'},
    'damage_trail': {'original_rgba': '50272460', 'replacement_rgba': '284E49C0'},
    'visual_check': 'Pending; game not launched for this patch',
    'test_executable_sha256': hashlib.sha256((root / 'empires-rex10/gpu-hp-colour/samurai_warriors_2_empires.exe').read_bytes()).hexdigest(),
}
(root / 'empires-rex10/captures/2026-11-19/hp-colour-static-verification.json').write_text(json.dumps(report, indent=2))
print(report['verification'])
