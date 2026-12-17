"""Compare staged Musou controls, attack records and visual definitions with XL."""
import struct,json,hashlib
from xl_roster_inventory import ROOT,Archive
from inspect_ui_archive import lzp2
from prepare_xl_buff_effects import records
target=ROOT/'empires-gracia-test';mods=target/'runtime/mods/xl-roster'
x,e=Archive('xl'),Archive('empires');idx=(target/'game_files/data/LINKDATA_BNS.IDX').read_bytes()
def read(i):
 sector,_,size,flags=struct.unpack_from('>4I',idx,16+i*16);assert flags==0
 with (target/'game_files/data/LINKDATA_BNS.LNK').open('rb') as f:f.seek(sector*2048);return lzp2(f.read(size))
desc=(mods/'motion-descriptors.bin').read_bytes();states=list(range(193,203))+list(range(280,290))
char_report=[]
for key,motion,donor in [('kojiro',104,894),('katsuie',105,896),('toshiie',112,886),('motochika',113,888),('gracia',114,890)]:
 source=x.get(donor);main=read(struct.unpack_from('>H',desc,motion*12)[0])
 ss=struct.unpack_from('>I',source,16)[0];ms=struct.unpack_from('>I',main,16)[0]
 for state in states:
  old=bytearray(source[ss+16+state*32:ss+16+(state+1)*32]);old[20:24]=bytes(4)
  assert main[ms+16+state*32:ms+16+(state+1)*32]==old,(key,state,'control mismatch')
 sa=ss+16+290*32;ma=ms+16+290*32
 projectile_map={row['donor']:row['private'] for row in json.loads((ROOT/'tools/offline-xex/gracia/manifest.json').read_text())['projectiles'] if row['private'] is not None} if key=='gracia' else {}
 checked=0
 for i in range(140):
  old=source[sa+i*60:sa+(i+1)*60];state=struct.unpack_from('>H',old,2)[0]
  if state not in states:continue
  new=main[ma+i*48:ma+(i+1)*48]
  assert new[:24]==old[:24] and new[25]==struct.unpack_from('>H',old,28)[0] and new[26:28]==old[33:35] and new[28:36]==old[36:44] and new[36:]==old[48:]
  source_projectile=struct.unpack_from('>H',old,24)[0]
  assert new[24]==projectile_map.get(source_projectile,source_projectile if source_projectile<255 else 255)
  checked+=1
 char_report.append({'character':key,'musou_controls':len(states),'attack_records':checked})
recipes=(mods/'effect-recipes.bin').read_bytes();at=0x8802deb0-x.rbase
source_to_private={}
for i in range(struct.unpack_from('>I',recipes,4)[0]):
 row=recipes[8+i*36:8+(i+1)*36];source,private=struct.unpack_from('>HH',row)
 if source not in range(69,75):continue
 xl_ids=list(struct.unpack_from('>II',x.rdata,at+source*8))+[struct.unpack_from('>I',x.rdata,at+2496+source*4)[0]]
 native_ids=struct.unpack_from('>3I',row,4)
 for xl_id,native_id in zip(xl_ids,native_ids):
  if xl_id==433:assert native_id==395
  else:source_to_private[xl_id]=native_id
 expected_flags=struct.unpack_from('>II',x.rdata,at+1248+source*8)+(struct.unpack_from('>I',x.rdata,at+3120+source*4)[0],)
 assert struct.unpack_from('>3I',row,16)==expected_flags
 assert list(row[28:34])==[x.rdata[at+k+source] for k in [3744,3904,4064,4544,4224,4384]]
startup=(mods/'musou-effect-ids.bin').read_bytes()
from stage_xl_musou import MAPPING
for i in range(8):
 native,private=struct.unpack_from('>II',startup,8+i*8);source_to_private[MAPPING[native]]=private
source=records(x.get(x.names.index('/effect/EFFECT_DEF_ALL_ORIG_1P.BIN')))
banks=0
for i,name in enumerate(e.names):
 if not name.startswith('/effect/EFFECT_DEF_') or not name.endswith('.BIN'):continue
 rows=records(read(i));assert len(rows)==445
 for xl_id,private in source_to_private.items():assert rows[private]==source[xl_id],(name,xl_id,private)
 banks+=1
report={'status':'PASS: XL Musou asset parity; runtime visual confirmation pending','characters':char_report,
 'effect_banks':banks,'exact_XL_effect_definitions':len(source_to_private),'exact_level_recipes':6,
 'shared_state_table_matches_XL':x.data[0x1ac8:0x1ae6]==e.data[0x5234:0x5252],
 'game_launched':False}
out=ROOT/'empires-rex10/captures/2026-12-06/xl-musou';(out/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
