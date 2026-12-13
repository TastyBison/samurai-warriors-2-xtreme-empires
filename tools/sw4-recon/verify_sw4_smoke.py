"""Check staged native EFB structure, source pixels and archive preservation."""
import hashlib,json,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'offline-xex'))
from prepare_xl_buff_effects import records
from xl_roster_inventory import Archive
from prepare_sw4_smoke import ROOT,OUT
from convert_ujiyasu_textures import word_swap
from g1t_textures import textures
from PIL import Image

folder=ROOT/'empires-sw4-ujiyasu-data/data'
index=(folder/'LINKDATA_BNS.IDX').read_bytes()
baseline=OUT/'smoke-refinement-baseline-index.bin'
if not baseline.exists():baseline=OUT/'smoke-baseline-index.bin'
old=baseline.read_bytes()
expected=(OUT/'sw4-smoke.efb').read_bytes();emp=Archive('empires');banks=0
with (folder/'LINKDATA_BNS.LNK').open('rb') as f:
    for i in range(struct.unpack_from('>I',index,4)[0]):
        if i<len(emp.names) and emp.names[i].startswith('/effect/EFFECT_DEF_') and emp.names[i].endswith('.BIN'):
            sector,_,size,flags=struct.unpack_from('>4I',index,16+i*16);assert not flags
            f.seek(sector*2048);rows=records(f.read(size));assert len(rows)==419 and rows[418]==expected
            sector,_,size,_=struct.unpack_from('>4I',old,16+i*16)
            f.seek(sector*2048);assert records(f.read(size))[:418]==rows[:418];banks+=1
        else:assert index[16+i*16:32+i*16]==old[16+i*16:32+i*16]
assert banks==58
header=struct.unpack_from('>6I',expected)
assert header[:4]==(0x00424645,2,0,0) and header[5]==24
assert struct.unpack_from('>f',expected,16)[0]==struct.unpack_from('>f',records(emp.get(2413))[224],16)[0]
for i in range(2):
    kind,offset=struct.unpack_from('>II',expected,24+i*8)
    assert kind==0 and offset+336<=len(expected)
    assert struct.unpack_from('>3I',expected,offset+16)==(112,1,1)
runtime=ROOT/'empires-sw4-ujiyasu/runtime'
t=(runtime/'mods/xl-roster/sw4-smoke.g1t').read_bytes()
assert t==(OUT/'sw4-smoke.g1t').read_bytes()
size,table,count,platform,offset=struct.unpack_from('>5I',t,8)
assert (size,table,count,platform,offset)==(len(t),24,1,2,4)
mips,fmt,dim=t[28:31];assert fmt==8
w,h=1<<(dim>>4),1<<(dim&15)
raw=word_swap(t[36:]);source=(OUT/'source-1ST-2317.bin')
# Preparation keeps the full source bank locally; use it as a pixel oracle.
if not source.exists():
    from sw4_archive import Archive as SW4Archive,SOURCE
    b=SW4Archive(SOURCE/'LINKDATA_1ST.BIN').get(2317)
else:b=source.read_bytes()
donor=textures(b)[121]['image']
decoded=Image.frombytes('RGBA',(w,h),raw[:w*h],'bcn',3)
assert donor.tobytes()==decoded.tobytes()
exe=runtime/'samurai_warriors_2_empires.exe'
assert exe.read_bytes()==(ROOT/'empires-sw4-ujiyasu/out/build/win-amd64-release'/exe.name).read_bytes()
report=dict(effect_banks_verified=banks,all_previous_effects_and_other_archive_rows_preserved=True,
            source_pixels_identical=True,efb_module_bounds_valid=True,game_launched=False,
            runtime_exe_sha256=hashlib.sha256(exe.read_bytes()).hexdigest())
(OUT/'smoke-verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
