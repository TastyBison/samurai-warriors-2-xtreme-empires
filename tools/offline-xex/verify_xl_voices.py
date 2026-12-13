"""Offline audit of private voice programs, wave payloads and source dispatch."""
import hashlib
import json
import struct
import subprocess
from xl_roster_inventory import Archive, ROOT

def read_bank(blob,sector,sectors):
    bank=blob[sector*2048:(sector+sectors)*2048]
    assert bank[:8]==b'SDsdVers' and bank[64:72]==b'SDsdProg'
    n=struct.unpack_from('<I',bank,76)[0]
    programs=[]
    for i in range(n):
        off=struct.unpack_from('<I',bank,80+i*4)[0]
        layers=struct.unpack_from('<I',bank,off)[0]
        programs.append(bank[off:off+12+8*layers])
    sm=struct.unpack_from('<I',bank,40)[0]
    assert bank[sm:sm+8]==b'SDsdSmpl'
    n=struct.unpack_from('<I',bank,sm+12)[0]
    samples=[bank[sm+16+i*72:sm+16+(i+1)*72] for i in range(n)]
    for p in programs:
        for layer in range(struct.unpack_from('<I',p)[0]):
            assert struct.unpack_from('<I',p,12+8*layer)[0]<len(samples)
    return programs,samples

emp,xl=Archive('empires'),Archive('xl')
target=ROOT/'empires-xl-test-data/data'
h=(target/'LINK_SEBANK.HDX').read_bytes()
b=(target/'LINK_SEBANK.BDX').read_bytes()
eh=(emp.path.parent/'LINK_SEBANK.HDX').read_bytes()
eb=(emp.path.parent/'LINK_SEBANK.BDX').read_bytes()
xh=next(xl.path.parent.glob('*SEBANK.[hH][dD][xX]')).read_bytes()
xb=next(xl.path.parent.glob('*SEBANK.[bB][dD][xX]')).read_bytes()
meta=(ROOT/'empires-rex10/gpu-xl-roster/mods/xl-roster/voice-bank.bin').read_bytes()
assert meta[:4]==b'XLVB' and len(meta)==36
count,hs,hc,ws,wsize,hsize,bsize,gain=struct.unpack_from('>7If',meta,4)
assert count==128 and gain==5.0 and len(h)==hsize and len(b)==bsize
assert (hs+hc)*2048==hsize and ws*2048+wsize==bsize
assert h[:0x1800]==eh[:0x1800] and h[0x3800:len(eh)]==eh[0x3800:]
assert b[:len(eb)]==eb
p,s=read_bank(h,hs,hc)
oldp,olds=read_bank(h,3,4)
assert len(p)==128 and len(s)==132
assert p[:80]==oldp and s[:84]==olds
assert len(p[60])==44 and len(p[63])==28 # Retain all stock multi-layer SFX.
assert b[ws*2048:ws*2048+0xCB800]==b[len(eb):len(eb)+0xCB800]
units=xl.get(66)
verified=[]
for n,(name,officer,selector) in enumerate([
        ('Toshiie',29,26),('Motochika',30,27),('Kojiro',33,30),('Katsuie',34,31)]):
    assert units[4+officer*44+5]==selector
    row=struct.unpack_from('>13I',xl.data,0xDE90+(41+selector)*52)
    ps,ss=read_bank(xh,row[3],row[4])
    assert len(ps)==len(ss)==12
    for i in range(12):
        program=p[80+n*12+i]
        assert program[:12]==ps[i][:12] and program[16:]==ps[i][16:]
        assert struct.unpack_from('<I',program,12)[0]==84+n*12+i
        sample=s[84+n*12+i]
        assert sample[4:]==ss[i][4:]
        at=struct.unpack_from('<I',sample)[0]
        source=struct.unpack_from('<I',ss[i])[0]
        size=struct.unpack_from('<I',sample,68)[0]
        assert at+size<=wsize and source+size<=row[6]
        assert b[ws*2048+at:ws*2048+at+size]==xb[row[5]*2048+source:row[5]*2048+source+size]
    verified.append(dict(character=name,source_bank=41+selector,exact_voice_programs=12))

def asm(address,directory='empires-rex10/generated/default'):
    return subprocess.check_output(['python','tools/offline-xex/asm_function.py',address,directory],cwd=ROOT,text=True)
native=asm('822743B0')
for text in ['82274690 addi r10,r11,296','8227469C rlwinm r11,r11,6,0,25',
             '822746A4 lbz r11,5(r11)','8227471C bl 0x82272bc0']:
    assert text in native
assert '8227292C bl 0x82272708' in asm('82272890')
message=asm('8225AAF8')
assert '8225ABA8 stw r29,6556(r31)' in message and '8225ABFC bl 0x8225e2f8' in message
fallback=asm('8225E2F8')
assert '8225E33C blt cr6,0x8225e428' in fallback and '8225E42C bl 0x8225dfd8' in fallback
default=ROOT/'empires-rex10/gpu-hp-colour/samurai_warriors_2_empires.exe'
assert hashlib.sha256(default.read_bytes()).hexdigest().upper()=='EDEB42BD4417E434B5CCA078C87AC9570485D093C2839E28064D55F2BEF5CDA9'
report=dict(status='PASS: offline voice bank and dispatch audit',characters=verified,
            voice_wave_payloads_verified=48,stock_programs_preserved=80,stock_samples_preserved=84,
            layered_stock_effects_preserved=True,shamisen_preserved=True,
            generic_officer_banks_preserved=True,missing_empire_lines='native text-only fallback for Toshiie/Motochika',
            default_unchanged=True,game_launched=False,audible_confirmation_pending=True)
(ROOT/'empires-rex10/captures/2026-11-21/xl-voices-verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report))
