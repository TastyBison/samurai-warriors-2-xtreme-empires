"""Extend private Empires bank2 with XL's seven extra effects, preserving stock audio."""
from pathlib import Path
import struct
import hashlib
import json
import sys
from xl_roster_inventory import Archive, OUT

ROOT = Path(__file__).resolve().parents[2]

def build(stage=False):
    emp, xl = Archive('empires'), Archive('xl')
    def read(a, suffix):
        return next(a.path.parent.glob(f'*SEBANK.[{suffix.lower()}{suffix.upper()}][dD][xX]')).read_bytes()
    eh, eb, xh, xb = read(emp, 'h'), read(emp, 'b'), read(xl, 'h'), read(xl, 'b')
    start, length, bstart, old_size, new_size = 0x1800, 0x2000, 0xE3*2048, 0xB6000, 0xCB800
    # Independent embedded descriptors establish the donor wave-bank extent.
    assert struct.pack('>5I', 80, 3, 4, 0xE3, new_size) in xl.data
    assert len(eb) % 2048 == 0
    def rows(h):
        prog = start + 64
        count = struct.unpack_from('<I', h, prog+12)[0]
        result = []
        for i in range(count):
            offset = start + struct.unpack_from('<I', h, prog+16+i*4)[0]
            result.append((offset, h[offset:offset+20]))
        smpl = start + struct.unpack_from('<I', h, start+40)[0]
        n = struct.unpack_from('<I', h, smpl+12)[0]
        samples = [(smpl+16+i*72, h[smpl+16+i*72:smpl+16+(i+1)*72]) for i in range(n)]
        return result, samples
    ep, es = rows(eh)
    xp, xs = rows(xh)
    assert (len(ep),len(es),len(xp),len(xs)) == (73,77,80,84)
    merged = bytearray(eh)
    merged[start:start+length] = xh[start:start+length]
    # XL changed an existing program/sample58. Preserve Empires' versions,
    # including all original wave offsets, volumes and loop parameters.
    for (_, original), (target, _) in zip(ep, xp):
        merged[target:target+20] = original
    for (_, original), (target, _) in zip(es, xs):
        merged[target:target+72] = original
    mp, ms = rows(merged)
    assert [r for _,r in mp[:73]] == [r for _,r in ep]
    assert [r for _,r in ms[:77]] == [r for _,r in es]
    assert [r for _,r in mp[73:]] == [r for _,r in xp[73:]]
    assert [r for _,r in ms[77:]] == [r for _,r in xs[77:]]
    assert merged[:start] == eh[:start] and merged[start+length:] == eh[start+length:]
    payload = eb[bstart:bstart+old_size] + xb[bstart+old_size:bstart+new_size]
    assert len(payload) == new_size
    for _, record in xs[77:]:
        offset, size = struct.unpack_from('<I', record, 0)[0], struct.unpack_from('<I', record, 68)[0]
        assert old_size <= offset < offset+size <= new_size
        assert payload[offset:offset+size] == xb[bstart+offset:bstart+offset+size]
    # Append a private combined bank; every byte in the original BDX stays put.
    combined = eb + payload
    metadata = b'XLAU' + struct.pack('>4I', 80, len(eb)//2048, new_size, len(combined))
    # XL88210900 bank2 gain table has80 floats; native82272708 only73.
    gains_at = 0x88031818 - xl.rbase
    metadata += xl.rdata[gains_at+73*4:gains_at+80*4]
    assert len(metadata) == 48
    if stage:
        target = ROOT/'empires-xl-test-data/data'
        assert target.resolve().parent == (ROOT/'empires-xl-test-data').resolve()
        for name, data in [('LINK_SEBANK.HDX', merged),('LINK_SEBANK.BDX', combined)]:
            dest = target/name
            assert not dest.samefile(emp.path.parent/name)
            dest.write_bytes(data)
        (ROOT/'empires-rex10/gpu-xl-roster/mods/xl-roster/motochika-audio-bank.bin').write_bytes(metadata)
    report = dict(status='PASS: private bank2 merge', old_programs_preserved=73,
                  old_sample_descriptors_preserved=77, new_programs=list(range(585,592)),
                  new_samples=7, stock_bdx_prefix_bytes=len(eb), combined_bank_sector=len(eb)//2048,
                  combined_bank_bytes=new_size, hdx_sha256=hashlib.sha256(merged).hexdigest(),
                  bdx_sha256=hashlib.sha256(combined).hexdigest(), staged=stage,
                  gameplay_verified=False)
    (OUT/'motochika-audio-report.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report))

if __name__ == '__main__':
    build('--stage' in sys.argv)
