"""Stage a private motion114 in the SW4 copy, retaining native87 for generics."""
import hashlib
import json
import struct
from convert_ujiyasu_body import ROOT,OUT
from stage_ujiyasu_body import DATA,MODS,read_entry
from animation_curves import bundle_clips


def main():
    index_path=DATA/'LINKDATA_BNS.IDX';baseline=OUT/'locomotion-baseline-index.bin'
    desc_path=MODS/'motion-descriptors.bin';desc_backup=OUT/'locomotion-baseline-motion-descriptors.bin'
    if not baseline.exists():baseline.write_bytes(index_path.read_bytes())
    if not desc_backup.exists():desc_backup.write_bytes(desc_path.read_bytes())
    before=baseline.read_bytes();index=bytearray(before);desc=bytearray(desc_backup.read_bytes())
    assert len(desc)==114*12
    count,=struct.unpack_from('>I',index,4);assert len(index)==16+count*16
    unit=bytearray(read_entry(index,66));old=bytes(unit);row=4+358*44
    assert unit[row+6:row+8]==bytes([65,87]);unit[row+7]=114
    motion=(OUT/'ujiyasu-locomotion.pac').read_bytes()
    original=read_entry(index,1316)
    a=bundle_clips(original,'>');b=bundle_clips(motion,'>')
    assert a[1:]==b[1:]
    ac=bundle_clips(a[0],'>');bc=bundle_clips(b[0],'>')
    assert len(ac)==len(bc)==175
    assert [i for i in range(175) if ac[i]!=bc[i]]==[0,5]
    native_desc=desc[87*12:88*12];assert struct.unpack_from('>2H',native_desc)==(1316,1317)
    desc.extend(native_desc);struct.pack_into('>H',desc,114*12,count)
    index.extend(bytes(16));struct.pack_into('>I',index,4,count+1)
    archive=DATA/'LINKDATA_BNS.LNK'
    assert archive.resolve().parent==(ROOT/'empires-sw4-ujiyasu-data/data').resolve()
    assert not archive.samefile(ROOT/'empires-xl-test-data/data/LINKDATA_BNS.LNK')
    with archive.open('ab') as stream:
        for entry,payload in ((66,bytes(unit)),(count,motion)):
            aligned=(stream.tell()+2047)&~2047;stream.write(bytes(aligned-stream.tell()))
            stream.write(payload);sectors=(len(payload)+2047)//2048
            stream.write(bytes(aligned+sectors*2048-stream.tell()))
            struct.pack_into('>4I',index,16+entry*16,aligned//2048,sectors,len(payload),0)
    struct.pack_into('>I',index,8,archive.stat().st_size//2048)
    assert [(i,a,b) for i,(a,b) in enumerate(zip(old,unit)) if a!=b]==[(row+7,87,114)]
    assert read_entry(index,1316)==original and read_entry(index,count)==motion
    assert all(index[16+i*16:32+i*16]==before[16+i*16:32+i*16] for i in range(count) if i!=66)
    assert desc[:114*12]==desc_backup.read_bytes()
    index_path.write_bytes(index);desc_path.write_bytes(desc)
    report=dict(officer=358,private_motion=114,private_resource=count,changed_clips=[0,5],
                native_motion87='unchanged',weapon_and_combat='unchanged',
                source_identity='Motion1670/body2859 ordinal38 match; live confirmation pending',
                sha256=hashlib.sha256(motion).hexdigest(),game_launched=False)
    (OUT/'locomotion-staging.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
