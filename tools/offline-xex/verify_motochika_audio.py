"""Verify staged bank preservation, exact XL samples and native mapper checks."""
from pathlib import Path
import json
import struct
import hashlib
from xl_roster_inventory import Archive, OUT

ROOT = Path(__file__).resolve().parents[2]
emp, xl = Archive('empires'), Archive('xl')
target = ROOT/'empires-xl-test-data/data'
eh = (emp.path.parent/'LINK_SEBANK.HDX').read_bytes()
eb = (emp.path.parent/'LINK_SEBANK.BDX').read_bytes()
xh = next(xl.path.parent.glob('*SEBANK.[hH][dD][xX]')).read_bytes()
xb = next(xl.path.parent.glob('*SEBANK.[bB][dD][xX]')).read_bytes()
h = (target/'LINK_SEBANK.HDX').read_bytes()
b = (target/'LINK_SEBANK.BDX').read_bytes()
assert h[:0x1800] == eh[:0x1800] and h[0x3800:len(eh)] == eh[0x3800:]
assert b[:len(eb)] == eb
assert b[len(eb):len(eb)+0xB6000] == eb[0xE3*2048:0xE3*2048+0xB6000]
assert b[len(eb)+0xB6000:len(eb)+0xCB800] == xb[0xE3*2048+0xB6000:0xE3*2048+0xCB800]

def records(blob):
    start = 0x1800
    count = struct.unpack_from('<I', blob, start+64+12)[0]
    programs = []
    for i in range(count):
        offset = start + struct.unpack_from('<I', blob, start+64+16+i*4)[0]
        assert start+64 <= offset < offset+20 <= 0x3800
        programs.append(blob[offset:offset+20])
    smpl = start+struct.unpack_from('<I', blob, start+40)[0]
    count = struct.unpack_from('<I', blob, smpl+12)[0]
    return programs, [blob[smpl+16+i*72:smpl+16+(i+1)*72] for i in range(count)]

ep,es = records(eh)
xp,xs = records(xh)
p,s = records(h)
assert len(p) == 80 and len(s) == 84
assert p[:73] == ep and s[:77] == es
assert p[73:] == xp[73:] and s[77:] == xs[77:]
metadata = (ROOT/'empires-rex10/gpu-xl-roster/mods/xl-roster/motochika-audio-bank.bin').read_bytes()
gain_start = 0x88031818-xl.rbase+73*4
gains = xl.rdata[gain_start:gain_start+7*4]
assert metadata == b'XLAU'+struct.pack('>4I',80,len(eb)//2048,0xCB800,len(eb)+0xCB800)+gains
session = (ROOT/'empires-rex10/runtime-xl-asset-probe.log').read_text()
session = session[session.rfind('Guest memory arena mapped:'):]
assert 'SM2 XL audio mapper probe: PASS 14/14 imported/stock cases' in session
assert 'SM2 XL audio gain probe: PASS 7/7 donor values' in session
assert 'SM2 XL audio bank2: programs=80' in session
assert 'SM2 XL audio bank2: unexpected' not in session
assert 'SM2 XL projectile fault' not in session
default = ROOT/'empires-rex10/gpu-hp-colour/samurai_warriors_2_empires.exe'
assert hashlib.sha256(default.read_bytes()).hexdigest().upper() == 'EDEB42BD4417E434B5CCA078C87AC9570485D093C2839E28064D55F2BEF5CDA9'
report = dict(status='PASS: staged audio preservation and native mapper',
              old_programs_preserved=73, old_sample_descriptors_preserved=77,
              new_xl_programs=7, exact_xl_sample_payloads=7,
              original_bdx_prefix_bytes=len(eb), native_mapper_cases_passed=14,
              native_gain_cases_passed=7,
              audible_gameplay_verified=False)
(ROOT/'empires-rex10/captures/2026-11-20/motochika-audio-verification.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report))
