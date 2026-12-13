"""Update only private motion3633; keep current cane/body data and EXE."""
import json
import struct
import hashlib
from convert_ujiyasu_body import ROOT,OUT
from stage_ujiyasu_body import DATA,MODS,read_entry
from animation_curves import bundle_clips,G1A


def main():
    index_path=DATA/'LINKDATA_BNS.IDX';index=bytearray(index_path.read_bytes());before=bytes(index)
    backup=OUT/'attacks-baseline-index.bin'
    if not backup.exists():backup.write_bytes(before)
    entry=struct.unpack_from('>H',(MODS/'motion-descriptors.bin').read_bytes(),114*12)[0]
    assert entry==3633
    original=(OUT/'attacks-baseline-motion.pac').read_bytes()
    converted=(OUT/'ujiyasu-normal-attacks.pac').read_bytes()
    a=bundle_clips(original,'>');b=bundle_clips(converted,'>');assert a[1:]==b[1:]
    ac=bundle_clips(a[0],'>');bc=bundle_clips(b[0],'>')
    assert len(ac)==len(bc)==175
    assert [i for i in range(175) if ac[i]!=bc[i]]==[129,130,131,132]
    for i in range(129,133):assert G1A(ac[i]).duration==G1A(bc[i]).duration
    archive=DATA/'LINKDATA_BNS.LNK'
    assert archive.resolve().parent==(ROOT/'empires-sw4-ujiyasu-data/data').resolve()
    assert not archive.samefile(ROOT/'empires-xl-test-data/data/LINKDATA_BNS.LNK')
    with archive.open('ab') as stream:
        aligned=(stream.tell()+2047)&~2047;stream.write(bytes(aligned-stream.tell()))
        stream.write(converted);sectors=(len(converted)+2047)//2048
        stream.write(bytes(aligned+sectors*2048-stream.tell()))
    struct.pack_into('>4I',index,16+entry*16,aligned//2048,sectors,len(converted),0)
    struct.pack_into('>I',index,8,archive.stat().st_size//2048)
    count=struct.unpack_from('>I',index,4)[0]
    assert all(index[16+i*16:32+i*16]==before[16+i*16:32+i*16] for i in range(count) if i!=entry)
    assert read_entry(index,entry)==converted
    assert read_entry(index,1316)==read_entry(before,1316)
    index_path.write_bytes(index)
    report=dict(private_motion=114,archive_entry=entry,changed_clips=[129,130,131,132],
                source_clips=[149,150,151,152],controls_and_attack_records='byte-identical',
                all_other_index_rows='byte-identical',game_launched=False,
                sha256=hashlib.sha256(converted).hexdigest())
    (OUT/'normal-attacks-staging.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
