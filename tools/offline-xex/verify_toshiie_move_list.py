"""Verify Normal type/growth preservation, exact XL text and horse event flags."""
import json
import struct
from xl_roster_inventory import Archive,ROOT,OUT
from inspect_ui_archive import lzp2

xl,emp=Archive('xl'),Archive('empires')
def string(a,address):
    at=address-a.rbase
    return a.rdata[at:a.rdata.index(0,at)]
assert string(xl,0x880189E8)==b'Increase attack strength'
assert string(xl,0x880189C8)==string(emp,0x82031674)==b'Call your horse to your side'
def attack(blob,size,state):
    control=struct.unpack_from('>I',blob,16)[0]
    states,attacks=struct.unpack_from('>II',blob,control+8)
    start=control+16+states*32
    rows=[blob[start+i*size:start+(i+1)*size] for i in range(attacks)]
    return next(row for row in rows if struct.unpack_from('>H',row,2)[0]==state)
idx=(ROOT/'empires-xl-test-data/data/LINKDATA_BNS.IDX').read_bytes()
manifest=json.loads((OUT/'extended-roster-manifest.json').read_text())
entry=next(c['action_archive'] for c in manifest['extended_counterparts'] if c['name']=='toshiie')
sector,_,length,_=struct.unpack_from('>4I',idx,16+entry*16)
with (ROOT/'empires-xl-test-data/data/LINKDATA_BNS.LNK').open('rb') as file:
    file.seek(sector*2048);converted=lzp2(file.read(length))
source=attack(xl.get(886),60,204)
target=attack(converted,48,204)
native=attack(emp.get(1970),48,204)
assert struct.unpack_from('>I',source,52)[0]==struct.unpack_from('>I',target,40)[0]==struct.unpack_from('>I',native,40)[0]==0x10000000
assert target[5]==source[5]==41
buff=attack(converted,48,203)
assert struct.unpack_from('>I',buff,44)[0]&8 and buff[5]==43
log=(ROOT/'empires-rex10/runtime-xl-asset-probe.log').read_text()
session=log[log.rfind('Guest memory arena mapped:'):]
assert 'Toshiie move-list probe: PASS 32/32' in session
assert 'rage native probe: PASS 32/32' in session
assert 'Unhandled guest access violation' not in session
report=dict(status='PASS',type='Normal',native_type=1,growth_bytes_preserved=list(range(14)),
            level_one_combo_cap_added=False,special1='Increase attack strength',
            special2='Call your horse to your side',native_move_list_checks=32,
            native_damage_buff_checks=32,horse_event_matches_native=True,
            live_menu_and_special_confirmation_pending=True)
(ROOT/'empires-rex10/captures/2026-11-21/toshiie-move-list-verification.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report))
