"""Generate audited mid-instruction relocations for the four private caches."""
from pathlib import Path
import re
import json

ROOT = Path(__file__).resolve().parents[2]
POOLS = {
    (-32135, -16224): 'body',
    (-32135, -5936): 'motion',
    (-32136, -3008): 'weapon',
    (-32138, -328): 'pending',
    (-32136, 5552): 'lookup',
    (-32143, -4728): 'effect',
    (-32164, -4656): 'equipment_status',
    (-32175, -3752): 'effect_fallback',
}
hooks = []
for path in (ROOT / 'empires-rex10/generated/default').glob('*recomp.*.cpp'):
    for fn in re.finditer(r'DEFINE_REX_FUNC\(sub_([0-9A-Fa-f]+)\) \{(.*?)(?=\nDEFINE_REX_FUNC|\Z)', path.read_text(), re.S):
        pc, high = int(fn[1], 16), {}
        for line in fn[2].splitlines():
            if line.startswith('loc_'):
                pc, high = int(line[4:].rstrip(':'), 16), {}
            if not line.strip().startswith('// '):
                continue
            instruction = line.strip()[3:]
            lis = re.fullmatch(r'lis (r\d+),(-?\d+)', instruction)
            addi = re.fullmatch(r'addi (r\d+),(r\d+),(-?\d+)', instruction)
            if lis:
                high[lis[1]] = int(lis[2])
            elif addi and (high.get(addi[2]), int(addi[3])) in POOLS:
                kind = POOLS[(high[addi[2]], int(addi[3]))]
                hooks.append(dict(address=pc + 4, register=addi[1], pool=kind, function=fn[1]))
                high.pop(addi[1], None)
            else:
                destination = re.match(r'\w+ (r\d+)', instruction)
                if destination and not instruction.startswith(('st', 'cmp', 'mt')):
                    high.pop(destination[1], None)
            count = re.fullmatch(r'li (r\d+),214', instruction)
            if count and fn[1].upper() in ['8222FFD0', '8222ECD0', '8222EAC0']:
                hooks.append(dict(address=pc + 4, register=count[1], pool='weapon_count', function=fn[1]))
            status_count = re.fullmatch(r'li (r\d+),141', instruction)
            if status_count and fn[1].upper() == '8215CFB8':
                hooks.append(dict(address=pc + 4, register=status_count[1], pool='equipment_count', function=fn[1]))
            pc += 4

hooks.extend([
    dict(address=0x82230318, register='r30', pool='body_count', function='8222FFD0'),
    dict(address=0x8223048C, register='r11', pool='lookup_end', function='8222FFD0'),
    dict(address=0x8222FECC, register='r11', pool='weapon_end', function='8222FCA0'),
])

# Hooks run BEFORE their annotated instruction. Attach to the next instruction,
# so the preceding base materialization has completed.
assert len(hooks) >= 45, len(hooks)
manifest = ROOT / 'empires-rex10/samurai_warriors_2_empires_manifest.toml'
text = manifest.read_text()
start, end = '# BEGIN XL CACHE HOOKS', '# END XL CACHE HOOKS'
if start in text:
    text = text[:text.index(start)] + text[text.index(end) + len(end):]
block = [start]
for hook in hooks:
    block.extend(['[[entrypoint.midasm_hook]]', f'address = 0x{hook["address"]:08X}',
                  f'name = "sw2e_xl_pool_{hook["address"]:08X}"',
                  f'registers = ["{hook["register"]}"]', ''])
block.append(end)
text = text.replace('[entrypoint.functions.', '\n'.join(block) + '\n\n[entrypoint.functions.', 1)
manifest.write_text(text)
cpp = ['// Generated from decoded PowerPC base materializations; do not hand-edit.']
for hook in hooks:
    kind = hook['pool']
    body = f'sw2e::xl::Relocate(pointer, sw2e::xl::Pool::{kind});'
    if kind in ['weapon_count', 'body_count', 'equipment_count']:
        count = {'weapon_count': 'sw2e::xl::WeaponCount()', 'body_count': 'sw2e::xl::BodyCount()', 'equipment_count': 'sw2e::xl::EquipmentCount()'}[kind]
        body = f'if (sw2e::xl::Extended()) pointer.u64 = {count};'
    if kind in ['lookup_end', 'weapon_end']:
        pool, size = ('lookup', 'sw2e::xl::WeaponCount()*8') if kind == 'lookup_end' else ('weapon', 'sw2e::xl::WeaponCount()*40')
        body = f'if (sw2e::xl::Extended()) pointer.u64 = sw2e::xl::Assets().pools[static_cast<uint32_t>(sw2e::xl::Pool::{pool})] + {size};'
    cpp.extend([f'void sw2e_xl_pool_{hook["address"]:08X}(PPCRegister& pointer) {{', '  ' + body, '}'])
(ROOT / 'empires-rex10/src/recomp/XlPoolHooks.inc').write_text('\n'.join(cpp) + '\n')
(ROOT / 'tools/offline-xex/xl-roster/pool-hook-audit.json').write_text(json.dumps(hooks, indent=2))
print('Generated', len(hooks), 'cache relocations')
