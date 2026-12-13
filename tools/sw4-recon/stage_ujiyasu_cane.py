"""Append a private rigid cane246 / equipment149 in the separate SW4 copy."""
import hashlib
import json
import struct
import numpy as np
from convert_ujiyasu_body import ROOT,OUT,DONOR
from stage_ujiyasu_body import DATA,MODS,read_entry


def main():
    baseline=OUT/'cane-baseline-index.bin';desc_backup=OUT/'cane-baseline-weapon-descriptors.bin'
    index_path=DATA/'LINKDATA_BNS.IDX';desc_path=MODS/'weapon-descriptors.bin'
    if not baseline.exists():baseline.write_bytes(index_path.read_bytes())
    if not desc_backup.exists():desc_backup.write_bytes(desc_path.read_bytes())
    old=baseline.read_bytes();index=bytearray(old);desc=bytearray(desc_backup.read_bytes())
    count,=struct.unpack_from('>I',index,4);assert len(index)==16+count*16 and len(desc)==246*16
    equipment=bytearray(read_entry(index,1578));before_equip=bytes(equipment)
    assert len(equipment)==149*32
    row=bytearray(equipment[112*32:113*32]);row[3]=row[11]=246
    equipment.extend(row)
    transform=bytearray(read_entry(index,1579));before_transform=bytes(transform)
    assert len(transform)==246*48
    p=np.load(OUT/'fitted-cane.npz')['positions']
    bounds=struct.pack('>6f',*p.min(0),*p.max(0));transform.extend(bounds*2)
    native_motion=struct.unpack_from('>H',(MODS/'motion-descriptors.bin').read_bytes(),114*12)[0]
    motion=(OUT/'ujiyasu-locomotion.pac').read_bytes()
    model=(OUT/'ujiyasu-cane.g1m').read_bytes()
    texture=(DONOR/'weapons/textures-3615-native.g1t').read_bytes()
    assert model[:8]==b'G1M_0030' and texture[:8]==b'G1TG0040'
    desc.extend(bytes(16));struct.pack_into('>4I',desc,246*16,count,count+1,0,0)
    replacements={1578:bytes(equipment),1579:bytes(transform),native_motion:motion,count:texture,count+1:model}
    index.extend(bytes(32));struct.pack_into('>I',index,4,count+2)
    archive=DATA/'LINKDATA_BNS.LNK'
    assert archive.resolve().parent==(ROOT/'empires-sw4-ujiyasu-data/data').resolve()
    assert not archive.samefile(ROOT/'empires-xl-test-data/data/LINKDATA_BNS.LNK')
    with archive.open('ab') as stream:
        for entry,payload in replacements.items():
            aligned=(stream.tell()+2047)&~2047;stream.write(bytes(aligned-stream.tell()))
            stream.write(payload);sectors=(len(payload)+2047)//2048
            stream.write(bytes(aligned+sectors*2048-stream.tell()))
            struct.pack_into('>4I',index,16+entry*16,aligned//2048,sectors,len(payload),0)
    struct.pack_into('>I',index,8,archive.stat().st_size//2048)
    assert equipment[:149*32]==before_equip and transform[:246*48]==before_transform
    assert all(index[16+i*16:32+i*16]==old[16+i*16:32+i*16] for i in range(count) if i not in replacements)
    for entry,blob in replacements.items():assert read_entry(index,entry)==blob
    assert read_entry(index,1316)==read_entry(old,1316)
    index_path.write_bytes(index);desc_path.write_bytes(desc)
    report=dict(model=246,equipment=149,resources=[count,count+1],body=65,motion=114,
                unchanged=['All existing weapon/equipment/transform rows','Generic motion87','XL-only fork'],
                attachment='Retargeted native bone20 to donor weapon21 during idle/run',
                weapon='Normal cane blade and sheath together; extraction animation awaits donor attacks',
                inventory_menu='Existing native inventory remains; private battle equipment is149',
                game_launched=False,model_sha256=hashlib.sha256(model).hexdigest())
    (OUT/'cane-staging.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
