"""Audit every native name/base-attack table materialization for private IDs."""
import json
import re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
hooks=[]
validity=[]
for path in (ROOT/'empires-rex10/generated/default').glob('*recomp.*.cpp'):
    for function in re.finditer(r'DEFINE_REX_FUNC\(sub_([0-9A-F]+)\) \{(.*?)(?=\nDEFINE_REX_FUNC|\Z)',path.read_text(),re.S):
        pc=int(function[1],16)
        for line in function[2].splitlines():
            if line.startswith('loc_'):pc=int(line[4:].rstrip(':'),16)
            if not line.strip().startswith('// '):continue
            instruction=line.strip()[3:]
            match=re.fullmatch(r'addi (r\d+),r\d+,(-1576|6936)',instruction)
            if match:
                kind='names' if match[2]=='-1576' else 'attack'
                # The runtime hook also checks the resulting exact address;
                # unrelated constants using this displacement stay untouched.
                hooks.append(dict(address=pc+4,register=match[1],kind=kind,function=function[1]))
            comparison=re.fullmatch(r'cmplwi cr6,(r\d+),127',instruction)
            if comparison and function[1] in ['8228D530','822E1738','8221F468','822EA050','82229E40']:
                validity.append(dict(address=pc+4,register=comparison[1],function=function[1]))
            pc+=4
manifest=ROOT/'empires-rex10/samurai_warriors_2_empires_manifest.toml'
text=manifest.read_text()
start,end='# BEGIN XL WEAPON ITEM HOOKS','# END XL WEAPON ITEM HOOKS'
if start in text:text=text[:text.index(start)]+text[text.index(end)+len(end):]
block=[start]
for h in validity:
    block += ['[[entrypoint.midasm_hook]]',f'address = 0x{h["address"]:08X}',
              'name = "sw2e_xl_weapon_valid"',f'registers = ["cr6", "{h["register"]}"]','']
for h in hooks:
    block += ['[[entrypoint.midasm_hook]]',f'address = 0x{h["address"]:08X}',
              f'name = "sw2e_xl_weapon_{h["kind"]}"',f'registers = ["{h["register"]}"]','']
block += ['[[entrypoint.midasm_hook]]','address = 0x822165B4',
          'name = "sw2e_xl_fourth_item"','registers = ["r29", "r28", "r31", "r30"]','',end]
block[-1:-1]=['[[entrypoint.midasm_hook]]','address = 0x821A5C14',
              'name = "sw2e_xl_weapon_valid"','registers = ["cr6", "r3"]','']
block[-1:-1]=['[[entrypoint.midasm_hook]]','address = 0x822EA138',
              'name = "sw2e_xl_weapon_preload_index"','registers = ["r11"]','',
              '[[entrypoint.midasm_hook]]','address = 0x822EA15C',
              'name = "sw2e_xl_weapon_preload_source"','registers = ["r4"]','']
text=text.replace('[entrypoint.functions.','\n'.join(block)+'\n\n[entrypoint.functions.',1)
manifest.write_text(text)
(ROOT/'tools/offline-xex/xl-roster/weapon-hook-audit.json').write_text(json.dumps(hooks,indent=2))
print('Weapon metadata hooks:',len(hooks))
