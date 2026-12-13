"""Stage expanded motion114 only; never alter shared roster/body/weapon rows."""
import hashlib,json,struct
from convert_ujiyasu_body import ROOT,OUT
from stage_ujiyasu_body import DATA,MODS,read_entry
from check_expanded_moveset import main as verify


def main():
    verify()
    index_path=DATA/'LINKDATA_BNS.IDX';index=bytearray(index_path.read_bytes());before=bytes(index)
    baseline=OUT/'full-moveset-baseline-index.bin'
    if not baseline.exists():baseline.write_bytes(before)
    root_backup=OUT/'full-moveset-baseline-root-motion.bin'
    if not root_backup.exists():root_backup.write_bytes((MODS/'sw4-root-motion.bin').read_bytes())
    payload=(OUT/'ujiyasu-expanded-moveset.pac').read_bytes()
    descriptors_path=MODS/'motion-descriptors.bin'
    descriptors=bytearray(descriptors_path.read_bytes())
    descriptor_backup=OUT/'stance-fix-baseline-motion-descriptors.bin'
    if not descriptor_backup.exists():descriptor_backup.write_bytes(descriptors)
    entry=struct.unpack_from('>H',descriptors,114*12)[0]
    assert entry==3633
    auxiliary_entry=3636
    auxiliary=(OUT/'ujiyasu-expanded-auxiliary.pac').read_bytes()
    count=struct.unpack_from('>I',index,4)[0]
    assert count in (auxiliary_entry,auxiliary_entry+1)
    if count==auxiliary_entry:
        index.extend(bytes(16));struct.pack_into('>I',index,4,count+1)
    archive=DATA/'LINKDATA_BNS.LNK'
    assert archive.resolve().parent==(ROOT/'empires-sw4-ujiyasu-data/data').resolve()
    assert not archive.samefile(ROOT/'empires-xl-test-data/data/LINKDATA_BNS.LNK')
    with archive.open('ab') as f:
        aligned=(f.tell()+2047)&~2047;f.write(bytes(aligned-f.tell()));f.write(payload)
        sectors=(len(payload)+2047)//2048;f.write(bytes(aligned+sectors*2048-f.tell()))
        aux_aligned=f.tell();f.write(auxiliary)
        aux_sectors=(len(auxiliary)+2047)//2048;f.write(bytes(aux_aligned+aux_sectors*2048-f.tell()))
    struct.pack_into('>4I',index,16+entry*16,aligned//2048,sectors,len(payload),0)
    struct.pack_into('>4I',index,16+auxiliary_entry*16,aux_aligned//2048,aux_sectors,len(auxiliary),0)
    struct.pack_into('>I',index,8,archive.stat().st_size//2048)
    assert all(index[16+i*16:32+i*16]==before[16+i*16:32+i*16] for i in range(count) if i not in (entry,auxiliary_entry))
    assert read_entry(index,entry)==payload
    assert read_entry(index,auxiliary_entry)==auxiliary
    struct.pack_into('>H',descriptors,114*12+2,auxiliary_entry)
    assert descriptors[:114*12]==descriptors_path.read_bytes()[:114*12]
    index_path.write_bytes(index)
    descriptors_path.write_bytes(descriptors)
    (MODS/'sw4-root-motion.bin').write_bytes((OUT/'sw4-expanded-root-motion.bin').read_bytes())
    report=dict(private_motion=114,resource=entry,auxiliary_resource=auxiliary_entry,unchanged_other_index_rows=count-1-(count>auxiliary_entry),
                game_launched=False,sha256=hashlib.sha256(payload).hexdigest())
    (OUT/'expanded-moveset-staging.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
