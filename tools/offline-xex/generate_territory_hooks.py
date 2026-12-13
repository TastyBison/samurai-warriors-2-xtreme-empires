"""Audited setup-only scalar guards and isolated eligibility bytes.

Keep native 415-entry lists and loop bounds unchanged. Extra officers are
merged into the final filtered selector, which gets a private 417-entry list.
"""
from pathlib import Path
import re,json
ROOT=Path(__file__).resolve().parents[2]
functions={'82224B98','82225E48','82226A20','82227290'}
hooks=[];cpp=[];toml=['# BEGIN XL TERRITORY HOOKS']
for p in (ROOT/'empires-rex10/generated/default').glob('*recomp.*.cpp'):
 for m in re.finditer(r'DEFINE_REX_FUNC\(sub_([0-9A-F]+)\) \{(.*?)(?=\nDEFINE_REX_FUNC|\Z)',p.read_text(),re.S):
  if m[1] not in functions:continue
  pc=int(m[1],16)
  for line in m[2].splitlines():
   if line.startswith('loc_'):pc=int(line[4:].rstrip(':'),16)
   if not line.strip().startswith('// '):continue
   ins=line.strip()[3:];at=pc+4;pc+=4
   flag=re.fullmatch(r'addi (r\d+),(r31|r11),151',ins)
   guard=re.fullmatch(r'cmpl?wi (cr\d+),(r\d+),(414|415)',ins)
   # The builder's r30 comparison is its stock enumeration loop, not an ID guard.
   if guard and m[1]=='82224B98' and guard[2]!='r3':guard=None
   if flag:
    name=f'sw2e_territory_flags_{at:08X}'
    regs=[flag[1]];body='TerritoryFlags(pointer);'
    signature='PPCRegister& pointer'
   elif guard:
    name=f'sw2e_territory_id_{at:08X}'
    regs=[guard[1],guard[2]]
    signature='PPCCRRegister& condition,PPCRegister& officer'
    body='if(sw2e::officers::ExtraRecord(officer.u32)) {condition.lt=true;condition.eq=false;condition.gt=false;}'
   else:continue
   hooks.append(dict(function=m[1],address=at,instruction=ins,registers=regs))
   cpp.append(f'void {name}({signature}) {{ {body} }}')
   toml+=['[[entrypoint.midasm_hook]]',f'address = 0x{at:08X}',f'name = "{name}"','registers = ['+', '.join('"'+r+'"' for r in regs)+']','']
toml+=['# END XL TERRITORY HOOKS']
assert sum('addi ' in h['instruction'] for h in hooks)==11
out=ROOT/'empires-rex10/src/recomp/TerritorySetupHooks.inc'
out.write_text('\n'.join(cpp)+'\n')
manifest=ROOT/'empires-rex10/samurai_warriors_2_empires_manifest.toml'
text=manifest.read_text();text=re.sub(r'\n?# BEGIN XL TERRITORY HOOKS.*?# END XL TERRITORY HOOKS\n?', '',text,flags=re.S)
manifest.write_text(text+'\n'+'\n'.join(toml)+'\n')
audit=ROOT/'tools/offline-xex/gracia/territory-hook-audit.json'
audit.write_text(json.dumps(hooks,indent=2)+'\n')
print(f'{len(hooks)} setup hooks; native enumeration unchanged')
