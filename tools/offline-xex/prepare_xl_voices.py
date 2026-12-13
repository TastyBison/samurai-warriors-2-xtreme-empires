"""Add XL battle voices to private resident bank2; preserve every stock bank."""
import json
import struct
from xl_roster_inventory import Archive, ROOT, OUT
from prepare_motochika_audio import build as build_shamisen

def parse(bank):
    assert bank[:8] == b'SDsdVers' and bank[64:72] == b'SDsdProg'
    count = struct.unpack_from('<I', bank, 76)[0]
    programs = []
    for off in struct.unpack_from('<' + 'I'*count, bank, 80):
        # Three header words followed by N eight-byte layers. Stock effects
        # 60/63 have four/two layers; truncating every row to20 loses them.
        layers = struct.unpack_from('<I',bank,off)[0]
        assert 1 <= layers <= 16
        programs.append(bank[off:off+12+8*layers])
    smpl = struct.unpack_from('<I', bank, 40)[0]
    assert bank[smpl:smpl+8] == b'SDsdSmpl'
    count = struct.unpack_from('<I', bank, smpl+12)[0]
    samples = [bank[smpl+16+i*72:smpl+16+(i+1)*72] for i in range(count)]
    return programs, samples

def pack(header, programs, samples):
    bank = bytearray(header[:64])
    bank += b'SDsdProg' + struct.pack('<II', 0, len(programs))
    offsets = len(bank)
    bank += bytes(4*len(programs))
    bank += bytes(-len(bank) % 16)
    for i, row in enumerate(programs):
        struct.pack_into('<I', bank, offsets+i*4, len(bank))
        bank += row
    bank += bytes(-len(bank) % 16)
    smpl = len(bank)
    struct.pack_into('<I', bank, 72, smpl-64)
    bank += b'SDsdSmpl' + struct.pack('<II', 16+72*len(samples), len(samples))
    bank += b''.join(samples)
    struct.pack_into('<I', bank, 28, len(bank)-16)
    struct.pack_into('<I', bank, 40, smpl)
    bank += bytes(-len(bank) % 2048)
    assert parse(bank) == (programs, samples)
    return bank

def build():
    # Deterministically restore the already verified 80-program private SFX bank.
    build_shamisen(stage=True)
    folder = ROOT/'empires-xl-test-data/data'
    hdx = bytearray((folder/'LINK_SEBANK.HDX').read_bytes())
    bdx = bytearray((folder/'LINK_SEBANK.BDX').read_bytes())
    base_hdx, base_bdx = bytes(hdx), bytes(bdx)
    programs, samples = parse(hdx[0x1800:0x3800])
    assert (len(programs),len(samples)) == (80,84)
    meta = (ROOT/'empires-rex10/gpu-xl-roster/mods/xl-roster/motochika-audio-bank.bin').read_bytes()
    wave_sector, wave_size = struct.unpack_from('>II',meta,8)
    waves = bytearray(bdx[wave_sector*2048:wave_sector*2048+wave_size])
    xl = Archive('xl')
    source_hdx = next(xl.path.parent.glob('*SEBANK.[hH][dD][xX]')).read_bytes()
    source_bdx = next(xl.path.parent.glob('*SEBANK.[bB][dD][xX]')).read_bytes()
    characters = []
    for name, selector in [('toshiie',26),('motochika',27),('kojiro',30),('katsuie',31)]:
        # XL unit-base rows29/30/33/34 carry these exact voice5 selectors.
        unit = xl.get(66)
        donor_officer = dict(toshiie=29,motochika=30,kojiro=33,katsuie=34)[name]
        assert unit[4+donor_officer*44+5] == selector
        row = struct.unpack_from('>13I',xl.data,0xDE90+(41+selector)*52)
        header = source_hdx[row[3]*2048:(row[3]+row[4])*2048]
        ps, ss = parse(header)
        assert len(ps) == len(ss) == 12
        start_program, start_sample, start_wave = len(programs),len(samples),len(waves)
        source_wave = source_bdx[row[5]*2048:row[5]*2048+row[6]]
        waves += source_wave
        for p in ps:
            assert struct.unpack_from('<I',p)[0] == 1
            sample = struct.unpack_from('<I',p,12)[0]
            assert sample < len(ss)
            p = bytearray(p)
            struct.pack_into('<I',p,12,sample+start_sample)
            programs.append(bytes(p))
        for s in ss:
            s = bytearray(s)
            offset,size = struct.unpack_from('<I',s)[0],struct.unpack_from('<I',s,68)[0]
            assert offset+size <= len(source_wave)
            struct.pack_into('<I',s,0,offset+start_wave)
            samples.append(bytes(s))
        characters.append(dict(name=name,source_bank=41+selector,first_program=start_program,
                               programs=12,source_wave_bytes=len(source_wave)))
    assert len(programs)==128 and len(samples)==132
    assert parse(hdx[0x1800:0x3800]) == (programs[:80],samples[:84])
    new_header = pack(hdx[0x1800:0x3800],programs,samples)
    head_sector,wave_sector = len(hdx)//2048,len(bdx)//2048
    hdx += new_header
    bdx += waves
    assert bytes(hdx[:len(base_hdx)])==base_hdx and bytes(bdx[:len(base_bdx)])==base_bdx
    gain = struct.unpack_from('>f',xl.rdata,3224-0x600)[0]
    assert gain==5.0
    metadata = b'XLVB'+struct.pack('>7If',128,head_sector,len(new_header)//2048,
            wave_sector,len(waves),len(hdx),len(bdx),gain)
    (folder/'LINK_SEBANK.HDX').write_bytes(hdx)
    (folder/'LINK_SEBANK.BDX').write_bytes(bdx)
    (ROOT/'empires-rex10/gpu-xl-roster/mods/xl-roster/voice-bank.bin').write_bytes(metadata)
    report=dict(characters=characters,programs=128,samples=132,header_sector=head_sector,
                header_sectors=len(new_header)//2048,wave_sector=wave_sector,wave_bytes=len(waves),
                existing_programs_preserved=80,existing_samples_preserved=84,
                stock_audio_unchanged=True,game_launched=False,voice_gain=gain)
    (OUT/'xl-voices-report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report))

if __name__=='__main__':
    build()
