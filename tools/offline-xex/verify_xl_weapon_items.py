"""Audit imported items against XL data and native menu/blacksmith results."""
import hashlib
import json
import struct
from xl_roster_inventory import Archive, ROOT, OUT
from inspect_ui_archive import lzp2

xl,emp=Archive('xl'),Archive('empires')
folder=ROOT/'empires-rex10/gpu-xl-roster/mods/xl-roster'
metadata=(folder/'weapon-items.bin').read_bytes()
assert metadata[:8]==b'XLWI'+struct.pack('>I',16) and len(metadata)==1544
private=(folder/'weapon-pictures.tl').read_bytes()
idx=(ROOT/'empires-xl-test-data/data/LINKDATA_BNS.IDX').read_bytes()
sector,_,length,flags=struct.unpack_from('>4I',idx,16+72*16)
assert not flags
with (ROOT/'empires-xl-test-data/data/LINKDATA_BNS.LNK').open('rb') as f:
    f.seek(sector*2048);expanded=lzp2(f.read(length))
def texture(blob,index):
    offset,size=struct.unpack_from('>II',blob,16+index*8)
    return blob[offset*16:offset*16+size]
assert struct.unpack_from('>I',expanded,4)[0]==121
original=emp.get(72);donor=xl.get(75)
assert expanded==original
for i in range(121):assert texture(expanded,i)==texture(original,i)
expected_classes=[26,27,30,31]
expected_templates=[141,145,133,137]
manifest=json.loads((OUT/'extended-roster-manifest.json').read_text())
model_map={int(k):v for k,v in manifest['weapon_model_map'].items()}
model_map.update({200+i:210+i for i in range(4)})
source_equipment=xl.get(451)
equipment_sector,_,equipment_size,_=struct.unpack_from('>4I',idx,16+1578*16)
with (ROOT/'empires-xl-test-data/data/LINKDATA_BNS.LNK').open('rb') as f:
    f.seek(equipment_sector*2048);equipment=f.read(equipment_size)
descriptors=(OUT/'weapon-descriptors.bin').read_bytes()
def staged(entry):
    block,_,size,_=struct.unpack_from('>4I',idx,16+entry*16)
    with (ROOT/'empires-xl-test-data/data/LINKDATA_BNS.LNK').open('rb') as f:
        f.seek(block*2048);return lzp2(f.read(size))
model_components=0
fourth=0x8800F56A-xl.rbase
attack=0x8800EA14-xl.rbase
names=0x88028538-xl.rbase
for i in range(16):
    source,template,power=struct.unpack_from('>3I',metadata,8+i*96)
    native=metadata[20+i*96:40+i*96]
    assert source==expected_classes[i//4]*5+i%4
    assert template==expected_templates[i//4]+i%4
    assert power==xl.rdata[attack+source]
    pointer=struct.unpack_from('>I',xl.rdata,names+source*4)[0]-xl.rbase
    name=xl.rdata[pointer:xl.rdata.index(0,pointer)]
    assert metadata[40+i*96:104+i*96]==name.ljust(64,b'\0')
    assert native[0]==160+i and native[18]==2*(i%4+1)
    assert texture(private,i)==texture(donor,source)
    for slot in range(8):
        source_model,bone=struct.unpack_from('>HH',source_equipment,source*48+2+slot*4)
        target_model,target_bone=equipment[template*32+3+slot*2:template*32+5+slot*2]
        assert target_bone==bone
        if source_model==65535:
            assert target_model==255
            continue
        assert target_model==model_map[source_model]
        source_tex,source_mesh=struct.unpack_from('>II',xl.data,0xB370+source_model*16)
        target_tex,target_mesh=struct.unpack_from('>II',descriptors,target_model*16)
        for original_entry,imported_entry in [(source_tex,target_tex),(source_mesh,target_mesh)]:
            if original_entry==65535:
                assert imported_entry==65535
            else:
                assert staged(imported_entry)==xl.get(original_entry)
                model_components+=1
    if i%4==3:
        fixed=xl.rdata[fourth+expected_classes[i//4]*19:fourth+(expected_classes[i//4]+1)*19]
        assert native[1]==fixed[1] and native[2:10]==fixed[3:11]
        assert native[10:18]==fixed[11:19] and native[18]==fixed[2]
    else:
        assert native[1]==0 and native[2:10]==bytes([10]*8) and native[10:18]==bytes(8)
log=(ROOT/'empires-rex10/runtime-xl-asset-probe.log').read_text()
session=log[log.rfind('Guest memory arena mapped:'):]
for message in ['weapon item probe: PASS 96/96','Equipment-list probe: PASS 24/24','blacksmith probe: PASS 96/96']:
    assert message in session,message
assert 'weapon preview probe: PASS 64/64' in session
assert 'tier model probe: PASS 24/24' in session
assert 'Unhandled guest access violation' not in session
default=ROOT/'empires-rex10/gpu-hp-colour/samurai_warriors_2_empires.exe'
assert hashlib.sha256(default.read_bytes()).hexdigest().upper()=='EDEB42BD4417E434B5CCA078C87AC9570485D093C2839E28064D55F2BEF5CDA9'
report=dict(status='PASS',items=16,tiers=4,fifth_weapons=0,
            stock_pictures_preserved=121,exact_xl_fourth_stat_sets=4,
            native_inventory_cases=96,native_menu_cases=24,native_blacksmith_cases=96,
            native_preview_cache_cases=64,native_tier_model_cases=24,
            exact_source_model_components=model_components,
            categories=dict(toshiie='Sword',motochika='Special',kojiro='Sword',katsuie='Sword'),
            visual_equipment_check_pending=True)
confirmation=ROOT/'empires-rex10/captures/2026-11-21/weapon-items-user-confirmations.json'
if confirmation.exists():
    confirmed=json.loads(confirmation.read_text())
    report['user_confirmations']=confirmed
    report['visual_equipment_check_pending']=not confirmed.get('equipment_names_and_pictures',False)
(ROOT/'empires-rex10/captures/2026-11-21/weapon-items-verification.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report))
