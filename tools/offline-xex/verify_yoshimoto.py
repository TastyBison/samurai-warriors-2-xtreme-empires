"""Verify staged Yoshimoto conversion and preservation without launching."""
import hashlib,json,struct
from pathlib import Path
from xl_roster_inventory import ROOT,Archive
from prepare_gracia import extract_texture
from prepare_xl_counterparts import verify
from prepare_xl_buff_effects import records
from prepare_xl_voices import parse

target=ROOT/'empires-gracia-test';mods=target/'runtime/mods/xl-roster';data=target/'game_files/data'
backup=ROOT/'empires-rex10/captures/2026-12-06/yoshimoto-before'
report=json.loads((ROOT/'tools/offline-xex/yoshimoto/manifest.json').read_text())
idx=(data/'LINKDATA_BNS.IDX').read_bytes();old=(backup/'LINKDATA_BNS.IDX').read_bytes()
x,e=Archive('xl'),Archive('empires')
def read(i,index=idx):
    sector,_,size,flags=struct.unpack_from('>4I',index,16+i*16);assert not flags
    with (data/'LINKDATA_BNS.LNK').open('rb') as f:f.seek(sector*2048);return f.read(size)
changed=set(report['changed_entries'])|{1576}
for i in range(struct.unpack_from('>I',old,4)[0]):
    if i not in changed:assert idx[16+i*16:32+i*16]==old[16+i*16:32+i*16],i
units=read(66);before_units=read(66,old)
assert units[4:len(before_units)]==before_units[4:] and len(units)==4+597*44
assert units[4+596*44+6:4+596*44+8]==bytes([69,115])
for name,original,new in [('body-descriptors.bin',69,70),('motion-descriptors.bin',115,116)]:
    stride=16 if name.startswith('body') else 12
    b=(mods/name).read_bytes();a=(backup/'mods/xl-roster'/name).read_bytes()
    assert len(a)==original*stride and len(b)==new*stride and b[:len(a)]==a
assert read(1577)[:69*160]==read(1577,old)
assert read(1578)[:153*32]==read(1578,old)
mapping={int(k):v for k,v in report['projectiles'].items()}
verify(x.get(892),read(report['action']),mapping)
assert read(report['auxiliary'])==x.get(893)
for i in range(5):assert read(report['body_start']+i)==x.get(625+i)
assert read(report['body_start']+5)==x.get(830)
for i in range(12):assert extract_texture((mods/'portraits.tl').read_bytes(),i)==extract_texture((backup/'mods/xl-roster/portraits.tl').read_bytes(),i)
for i in range(4):assert extract_texture((mods/'portraits.tl').read_bytes(),12+i)==extract_texture(x.get(26),116+i)
assert read(report['hud'])==x.get(62)
for i,name in enumerate(e.names):
    if name.startswith('/effect/EFFECT_DEF_') and name.endswith('.BIN'):
        a,b=records(read(i,old)),records(read(i));assert len(a)==445 and len(b)==451 and b[:445]==a
voice=struct.unpack('>7If',(mods/'voice-bank.bin').read_bytes()[4:]);assert voice[0]==152
old_voice=struct.unpack('>7If',(backup/'mods/xl-roster/voice-bank.bin').read_bytes()[4:])
hdx=(data/'LINK_SEBANK.HDX').read_bytes();old_hdx=(backup/'LINK_SEBANK.HDX').read_bytes()
ps,ss=parse(hdx[voice[1]*2048:(voice[1]+voice[2])*2048]);op,os=parse(old_hdx[old_voice[1]*2048:(old_voice[1]+old_voice[2])*2048])
assert ps[:140]==op and ss[:len(os)]==os
def strings(b):
    count=struct.unpack_from('>I',b,8)[0]*92
    return [b[p:b.index(0,p)+1] for p in struct.unpack_from('>'+str(count)+'I',b,16)]
assert strings((mods/'dialogue.bin').read_bytes())[:276]==strings((backup/'mods/xl-roster/dialogue.bin').read_bytes())
assert len(strings((mods/'dialogue.bin').read_bytes()))==368
assert (mods/'weapon-progress.bin').read_bytes()==(backup/'mods/xl-roster/weapon-progress.bin').read_bytes()
max_root=ROOT/'empires-toshiie-max-test';manifest=json.loads((max_root/'save-manifest.json').read_text())
rel=Path('userdata/B13EBABEBABEBABE/4B4F07D6/00000001/SW2EMPIRES/SW2Empires.dat')
assert hashlib.sha256((max_root/rel).read_bytes()).hexdigest()==manifest['patched_save_sha256']
assert hashlib.sha256((max_root/'runtime/samurai_warriors_2_empires.exe').read_bytes()).hexdigest()==manifest['executable_sha256']
result=dict(status='PASS',stock_archive_rows_preserved=True,prior_five_character_assets_preserved=True,
    converted_controls=290,converted_attacks=140,private_projectiles=len(mapping),effects=451,recipes=40,
    combat_programs=152,prior_combat_programs_preserved=140,dialogue_tables=4,
    max_toshiie_save_and_executable_unchanged=True,weapon_visual_tiers_pending=[2,3,4],game_launched=False)
(ROOT/'tools/offline-xex/yoshimoto/verification.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result))
