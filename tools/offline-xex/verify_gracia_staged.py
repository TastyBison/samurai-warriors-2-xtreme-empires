"""Independent staged Gracia archive/voice/portrait/weapon checks; no game boot."""
import hashlib,json,struct
from pathlib import Path
from xl_roster_inventory import ROOT,Archive
from inspect_ui_archive import lzp2
from prepare_gracia import extract_texture
from prepare_xl_buff_effects import records
from prepare_xl_voices import parse

target=ROOT/'empires-gracia-test';mods=target/'runtime/mods/xl-roster'
report=json.loads((target/'asset-manifest.json').read_text())
xl=Archive('xl');index=(target/'game_files/data/LINKDATA_BNS.IDX').read_bytes()
count=struct.unpack_from('>I',index,4)[0];assert count==report['archive_count']
assert len(index)==16+count*16
path=target/'game_files/data/LINKDATA_BNS.LNK'
assert path.stat().st_size==struct.unpack_from('>I',index,8)[0]*2048
def read(i):
    sector,_,size,flags=struct.unpack_from('>4I',index,16+i*16);assert not flags
    with path.open('rb') as f:f.seek(sector*2048);return lzp2(f.read(size))
units=read(66);assert len(units)==4+596*44 and struct.unpack_from('>I',units)[0]==596
gracia=units[4+595*44:4+596*44]
assert struct.unpack_from('>HH',gracia)==(32766,32766) and gracia[5:8]==bytes([28,68,114]) and gracia[9]==149
body=(mods/'body-descriptors.bin').read_bytes();assert len(body)==69*16
start=struct.unpack_from('>H',body,68*16)[0]
for i,donor in enumerate([620,621,622,623,624,829]):assert read(start+i)==xl.get(donor)
motion=(mods/'motion-descriptors.bin').read_bytes();assert len(motion)==115*12
main,aux=struct.unpack_from('>HH',motion,114*12)
assert read(main)==(ROOT/'tools/offline-xex/gracia/action-converted.candidate.pac').read_bytes()
assert read(aux)==xl.get(891)
assert len(read(1577))==69*160 and len(read(1578))==153*32 and len(read(1579))==254*48
for component in report['weapon_models']:
    source=component['source'];desc=xl.data[0xB370+source*16:0xB370+(source+1)*16]
    texture,mesh=struct.unpack_from('>II',desc)
    assert read(component['texture'])==xl.get(texture) and read(component['mesh'])==xl.get(mesh)
for i in range(4):
    assert extract_texture((mods/'portraits.tl').read_bytes(),8+i)==extract_texture(xl.get(26),112+i)
    assert extract_texture((mods/'weapon-pictures.tl').read_bytes(),16+i)==extract_texture(xl.get(75),140+i)
assert read(report['hud_plate'])==xl.get(61)
default=(target/'runtime/mods/gracia/default-officer.bin').read_bytes();assert len(default)==164 and default[:8]==b'XGOD\0\0\0\1'
assert default[8:10]==b'\x02\x53' and default[8+82]==25 and default[8+84]==0
items=(mods/'weapon-items.bin').read_bytes();assert len(items)==8+20*96 and items[:8]==b'XLWI\0\0\0\24'
for i in range(4):
    row=items[8+(16+i)*96:8+(17+i)*96]
    assert struct.unpack_from('>3I',row)==(140+i,149+i,[19,27,35,42][i])
    assert row[12]==176+i
effects=report['effects'];recipes=(mods/'effect-recipes.bin').read_bytes()
assert len(recipes)==8+effects['recipe_count']*36
for i in range(effects['recipe_count']):
    row=recipes[8+i*36:8+(i+1)*36]
    assert struct.unpack_from('>H',row,2)[0]==131+i
    assert all(395<=v<effects['effect_count'] for v in struct.unpack_from('>3I',row,4))
for i,name in enumerate(Archive('empires').names):
    if name.startswith('/effect/EFFECT_DEF_') and name.endswith('.BIN'):
        assert len(records(read(i)))==effects['effect_count']
meta=struct.unpack('>7If',(mods/'voice-bank.bin').read_bytes()[4:]);assert meta[0]==140
hdx=(target/'game_files/data/LINK_SEBANK.HDX').read_bytes();bdx=(target/'game_files/data/LINK_SEBANK.BDX').read_bytes()
programs,samples=parse(hdx[meta[1]*2048:(meta[1]+meta[2])*2048]);assert len(programs)==140 and len(samples)==144
assert len(hdx)==meta[5] and len(bdx)==meta[6]
source_meta=struct.unpack('>7If',(ROOT/'empires-rex10/gpu-xl-roster/mods/xl-roster/voice-bank.bin').read_bytes()[4:])
original_hdx=(ROOT/'empires-xl-test-data/data/LINK_SEBANK.HDX').read_bytes()
original_programs,original_samples=parse(original_hdx[source_meta[1]*2048:(source_meta[1]+source_meta[2])*2048])
assert programs[:128]==original_programs and samples[:132]==original_samples
assert hdx[:len(original_hdx)]==original_hdx
result=dict(status='PASS: staged resources and voice preservation',native_unitbase_count=596,
    body=68,motion=114,exact_body_components=6,exact_weapon_components=8,
    exact_portraits=4,weapon_tiers=4,effect_definitions=effects['effect_count'],recipes=effects['recipe_count'],
    stock_voice_programs_preserved=128,added_voice_programs=12,starts_available=True,
    game_launched=False,gameplay_verified=False,remaining_texture_differences=effects['donor_texture_mismatches_pending'])
(target/'staged-verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
