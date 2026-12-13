"""Replace only the private body mesh, preserving later motion/weapon stages."""
import hashlib,json,struct
from stage_ujiyasu_body import DATA,MODS,read_entry,validate_model
from convert_ujiyasu_body import OUT


def main():
    path=DATA/'LINKDATA_BNS.IDX';index=bytearray(path.read_bytes());before=bytes(index)
    backup=OUT/'fixed-hands-baseline-index.bin'
    if not backup.exists():backup.write_bytes(before)
    descriptors=(MODS/'body-descriptors.bin').read_bytes()
    entry=struct.unpack_from('>H',descriptors,65*16)[0]+1
    assert entry==3628
    payload=(OUT/'ujiyasu-body.g1m').read_bytes();validate_model(payload)
    old=OUT/'fixed-hands-baseline-body.g1m'
    if not old.exists():old.write_bytes(read_entry(index,entry))
    report=json.loads((OUT/'body-conversion.json').read_text())
    assert len(report['fixed_hand_bones'])>=30
    assert set(report['fixed_hand_bones'].values())=={18,19}
    archive=DATA/'LINKDATA_BNS.LNK'
    with archive.open('ab') as f:
        aligned=(f.tell()+2047)&~2047;f.write(bytes(aligned-f.tell()));f.write(payload)
        sectors=(len(payload)+2047)//2048;f.write(bytes(aligned+sectors*2048-f.tell()))
    struct.pack_into('>4I',index,16+entry*16,aligned//2048,sectors,len(payload),0)
    struct.pack_into('>I',index,8,archive.stat().st_size//2048)
    count=struct.unpack_from('>I',index,4)[0]
    assert all(index[16+i*16:32+i*16]==before[16+i*16:32+i*16] for i in range(count) if i!=entry)
    assert read_entry(index,entry)==payload
    path.write_bytes(index)
    print('Fixed-hand body installed:',len(report['fixed_hand_bones']),'donor bones rigid to wrists; SHA256',hashlib.sha256(payload).hexdigest())


if __name__=='__main__':main()
