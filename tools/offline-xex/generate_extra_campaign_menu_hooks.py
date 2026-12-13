"""Explicit scalar menu/player checks and structurally identified clan rulers.

No enumeration, profile-array or stock snapshot bounds are expanded.
"""
from pathlib import Path
import re,json
ROOT=Path(__file__).resolve().parents[2]
explicit={0x822C9C54:'r30',0x8219EDF4:'r3',0x8219EE14:'r3',
          0x8219EE74:'r3',0x8219EE9C:'r3',0x8219EFA8:'r3',
          0x821653AC:'r29',0x821653C8:'r31',0x8222B51C:'r3',0x8222B550:'r3',
          0x822F99F4:'r26',0x82227038:'r30',0x82227078:'r10',
          0x822206AC:'r3',0x822D2114:'r29', # Station selection and fief-detail stats.
          0x822CFF10:'r4',0x821E4EBC:'r4', # Troop bar and strategy speaker producer.
          0x82216CC8:'r29',0x822171A4:'r3',
          0x821650A8:'r28',0x821650D4:'r31', # Battle candidate role sorter.
          0x821925F0:'r11',0x82192708:'r11',0x82192744:'r11',
          0x82192814:'r3',0x82192A10:'r3',0x82192C88:'r9',0x82192E1C:'r11',
          0x8219A46C:'r29',0x8219A4B8:'r29',
          # Main campaign transition checks and officer -> unit conversion.
          0x8218013C:'r3',0x82180150:'r3',
          0x8218018C:'r3',0x821801A0:'r3',0x821801F8:'r31',
          0x8218057C:'r3',0x82180590:'r3',
          # Event cutscene cast -> battle actor roster. The checked value is
          # an officer ID; the destination is a sequential scene cast slot.
          0x821E63BC:'r3',
          0x82203ABC:'r3', # Resolved campaign scene participant cache.
          0x82199044:'r3'} # Prebattle slot stats and deployment list.
# Audited normal campaign request path. These compare candidate officer IDs;
# destinations are battle slots or bounded roster positions, never ID indexes.
battle_request_functions={
 '8217FE98','82193DE8','821940B8','821938B0','82193988','82193C48',
 '821936D8','821932C8','821933B0','82193498','821934F8','821935D8',
 '821943B0','8233B698'}
# Events34..37 (the pre-battle rally) choose speakers from battle slots.
# These predicates compare identity values and never enlarge native arrays.
prebattle_speaker_functions={'821D7238','821D77F0','821D8038','821D8188','821D82D8','821E5D70'}
hooks=[]
for p in (ROOT/'empires-rex10/generated/default').glob('*recomp.*.cpp'):
 for fn in re.finditer(r'DEFINE_REX_FUNC\(sub_([A-F0-9]+)\) \{(.*?)(?=\nDEFINE_REX_FUNC|\Z)',p.read_text(),re.S):
  pc=int(fn[1],16);inst=[]
  for line in fn[2].splitlines():
   if line.startswith('loc_'):pc=int(line[4:].rstrip(':'),16)
   if line.strip().startswith('// '):inst.append((pc,line.strip()[3:]));pc+=4
  for i,(pc,ins) in enumerate(inst):
   match=re.fullmatch(r'cmpl?wi (cr\d+),(r\d+),(414|415)',ins)
   if not match:continue
   at=pc+4
   clan=('bl 0x8217d650' in fn[2] and i>=2 and
         inst[i-1][1].startswith('lhzx '+match[2]+',') and
         re.fullmatch(r'mulli r\d+,r\d+,120',inst[i-2][1]))
   request=fn[1] in battle_request_functions and match[3]=='414'
   speaker=fn[1] in prebattle_speaker_functions and match[3]=='414'
   if at not in explicit and not clan and not request and not speaker:continue
   if at in explicit:assert explicit[at]==match[2]
   hooks.append(dict(function=fn[1],address=at,register=match[2],purpose='clan ruler validity' if clan else 'campaign battle request scalar' if request else 'prebattle speaker scalar' if speaker else 'explicit menu/player scalar',evidence=[s for _,s in inst[max(i-2,0):i+5]]))
assert explicit.keys()<=set(h['address'] for h in hooks)
assert sum(h['purpose']=='clan ruler validity' for h in hooks)==12
cpp=[];manifest=['# BEGIN EXTRA CAMPAIGN MENU HOOKS']
for h in sorted(hooks,key=lambda h:h['address']):
 name=f'sw2e_extra_campaign_id_{h["address"]:08X}'
 cpp.append(f'void {name}(PPCCRRegister& condition,PPCRegister& officer) {{\n'
            ' if(sw2e::officers::ExtraRecord(officer.u32)) {condition.lt=true;condition.eq=false;condition.gt=false;}\n}')
 manifest+=['[[entrypoint.midasm_hook]]',f'address = 0x{h["address"]:08X}',f'name = "{name}"',f'registers = ["cr6", "{h["register"]}"]','']
for address,name,regs in [
 (0x821EF368,'sw2e_xl_inline_scene_speaker',['r1']),
 (0x821EF3B8,'sw2e_xl_inline_scene_caption',['r31']),
 (0x822D02F0,'sw2e_xl_menu_portrait',['r3','r4','r25']),
 (0x822F8B70,'sw2e_xl_menu_portrait',['r3','r4','r31']),
 (0x822F8FA4,'sw2e_xl_menu_portrait',['r3','r4','r26']),
 (0x8216395C,'sw2e_extra_fief_pointer_guard',['cr6','r31']),
 (0x821E9100,'sw2e_strategy_render_side',['r27']),
 (0x821E9620,'sw2e_xl_strategy_portrait',['r3','r4','r5','r20','r27']),
 # Hooks execute BEFORE the selected instruction. Redirect after the native
 # source-address add, or that add immediately overwrites our private source.
 (0x8222B28C,'sw2e_extra_campaign_source',['r4','r28']),
 (0x8222B2D8,'sw2e_extra_campaign_source',['r4','r28']),
 (0x8222B7DC,'sw2e_extra_campaign_population',['r28','r29']),
 (0x821673B4,'sw2e_xl_general_class',['cr6','r3']),
 (0x82224CA0,'sw2e_xl_lieutenant_exclude',['cr6','r30']),
 (0x82224CF0,'sw2e_xl_lieutenant_exclude',['cr6','r30']),
 (0x82226B28,'sw2e_xl_lieutenant_biased',['cr6','r10']),
 (0x82226BA0,'sw2e_xl_lieutenant_exclude',['cr6','r3']),
 (0x8217FF20,'sw2e_extra_roster_copy_trace',['r28','r27','r29']),
 (0x82196F48,'sw2e_extra_battle_cursor',['r30']),
 (0x82197024,'sw2e_extra_candidate_continue',['cr6','r30','r25','r24']),
 (0x821921DC,'sw2e_extra_clan_valid',['r11']),
 (0x821926A4,'sw2e_extra_clan_valid',['r11']),
 (0x821627C0,'sw2e_xl_general_class',['cr6','r3']),
 (0x82165C40,'sw2e_xl_general_class',['cr6','r31']),
 # Count-only battle availability loops: no stock array is indexed here.
 (0x821D6788,'sw2e_extra_battle_cursor',['r31']),
 (0x821D678C,'sw2e_gracia_named_class',['cr6','r31']),
 (0x821D67FC,'sw2e_extra_battle_continue',['cr6','r31']),
 (0x821D6858,'sw2e_extra_battle_cursor',['r31']),
 (0x821D685C,'sw2e_gracia_named_class',['cr6','r31']),
 (0x821D68CC,'sw2e_extra_battle_continue',['cr6','r31']),
 (0x821D6920,'sw2e_extra_battle_cursor',['r31']),
 (0x821D6924,'sw2e_gracia_named_class',['cr6','r31']),
 (0x821D6984,'sw2e_extra_battle_continue',['cr6','r31']),
 (0x821D69E8,'sw2e_extra_battle_cursor',['r31']),
 (0x821D69EC,'sw2e_gracia_named_class',['cr6','r31']),
 (0x821D6A6C,'sw2e_extra_battle_continue',['cr6','r31']),
 (0x821D6AC0,'sw2e_extra_battle_cursor',['r31']),
 (0x821D6AE4,'sw2e_gracia_named_class',['cr6','r31']),
 (0x821D6B50,'sw2e_extra_battle_continue',['cr6','r31']),
 (0x8216938C,'sw2e_extra_clan_valid',['r11'])]:
 manifest+=['[[entrypoint.midasm_hook]]',f'address = 0x{address:08X}',f'name = "{name}"','registers = ['+', '.join('"'+r+'"' for r in regs)+']','']
manifest+=['# END EXTRA CAMPAIGN MENU HOOKS']
(ROOT/'empires-rex10/src/recomp/ExtraCampaignMenuHooks.inc').write_text('\n'.join(cpp)+'\n')
path=ROOT/'empires-rex10/samurai_warriors_2_empires_manifest.toml';s=path.read_text()
s=re.sub(r'\n?# BEGIN EXTRA CAMPAIGN MENU HOOKS.*?# END EXTRA CAMPAIGN MENU HOOKS\n?','',s,flags=re.S)
path.write_text(s+'\n'+'\n'.join(manifest)+'\n')
out=ROOT/'tools/offline-xex/gracia/campaign-menu-hook-audit.json';out.write_text(json.dumps(hooks,indent=2)+'\n')
print(json.dumps(dict(scalar_guards=len(hooks),stock_bounds_unchanged=True)))
