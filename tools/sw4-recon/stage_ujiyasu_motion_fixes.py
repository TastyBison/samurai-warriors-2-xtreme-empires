"""Stage transition PAC and donor travel curves only in the SW4 experiment."""
import struct,json,hashlib
from convert_ujiyasu_body import ROOT,OUT
from stage_ujiyasu_body import DATA,MODS,read_entry
from animation_curves import bundle_clips


def main():
    index_path=DATA/'LINKDATA_BNS.IDX';index=bytearray(index_path.read_bytes());before=bytes(index)
    backup=OUT/'movement-baseline-index.bin'
    if not backup.exists():backup.write_bytes(before)
    payload=(OUT/'ujiyasu-motion-fixes.pac').read_bytes();original=(OUT/'movement-baseline-motion.pac').read_bytes()
    a=bundle_clips(original,'>');b=bundle_clips(payload,'>');assert a[1:]==b[1:]
    ac=bundle_clips(a[0],'>');bc=bundle_clips(b[0],'>')
    assert [i for i in range(175) if ac[i]!=bc[i]]==[1,2,3,4]
    entry=struct.unpack_from('>H',(MODS/'motion-descriptors.bin').read_bytes(),114*12)[0];assert entry==3633
    archive=DATA/'LINKDATA_BNS.LNK'
    assert archive.resolve().parent==(ROOT/'empires-sw4-ujiyasu-data/data').resolve()
    assert not archive.samefile(ROOT/'empires-xl-test-data/data/LINKDATA_BNS.LNK')
    with archive.open('ab') as f:
        aligned=(f.tell()+2047)&~2047;f.write(bytes(aligned-f.tell()));f.write(payload)
        sectors=(len(payload)+2047)//2048;f.write(bytes(aligned+sectors*2048-f.tell()))
    struct.pack_into('>4I',index,16+entry*16,aligned//2048,sectors,len(payload),0)
    struct.pack_into('>I',index,8,archive.stat().st_size//2048)
    count=struct.unpack_from('>I',index,4)[0]
    assert all(index[16+i*16:32+i*16]==before[16+i*16:32+i*16] for i in range(count) if i!=entry)
    assert read_entry(index,entry)==payload
    index_path.write_bytes(index)
    (MODS/'sw4-root-motion.bin').write_bytes((OUT/'sw4-root-motion.bin').read_bytes())
    print(json.dumps(dict(entry=entry,changed_clips=[1,2,3,4],root_states=[150,151,152,153],
                          sha256=hashlib.sha256(payload).hexdigest(),game_launched=False),indent=2))


if __name__=='__main__':main()
