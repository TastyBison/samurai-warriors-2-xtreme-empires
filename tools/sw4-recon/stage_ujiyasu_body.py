"""Validate and stage the body-only trial in the separate SW4 data copy."""
from pathlib import Path
import hashlib
import json
import struct
import sys
import numpy as np
from sw4_archive import g1m_chunks
from convert_ujiyasu_body import ROOT, OUT, native_sections

sys.path.insert(0,str(ROOT/'tools/offline-xex'))
from inspect_ui_archive import lzp2

DATA = ROOT/'empires-sw4-ujiyasu-data/data'
MODS = ROOT/'empires-sw4-ujiyasu/runtime/mods/xl-roster'


def validate_model(data):
    assert data[:8] == b'G1M_0030'
    assert struct.unpack_from('>I',data,8)[0] == len(data)
    chunks = {c['tag']:c for c in g1m_chunks(data)}
    assert set(chunks)=={'G1MF','G1MS','G1MM','G1MG'}
    section = native_sections(data,chunks['G1MG'])
    assert set(section)==set(range(0x10001,0x1000a))
    count = section[0x10008][0]
    assert count==8
    vertices,buffers,palettes = [],[],[]
    at = 0
    for _ in range(count):
        _,stride,n = struct.unpack_from('>3I',section[0x10004][1],at);at += 12
        assert stride==48 and 0<n<65536
        records = section[0x10004][1][at:at+n*stride]
        assert len(records)==n*stride
        p = np.ndarray((n,3),dtype='>f4',buffer=records,strides=(stride,4))
        w = np.ndarray((n,2),dtype='>f4',buffer=records,offset=12,strides=(stride,4))
        joints = np.ndarray((n,4),dtype='u1',buffer=records,offset=20,strides=(stride,1))
        assert np.isfinite(p).all() and np.isfinite(w).all()
        assert w.min()>=0 and w.sum(axis=1).max()<=1.00001
        assert np.all(joints[:,:3]%3==0)
        vertices.append((p,joints));at += n*stride
    assert at==len(section[0x10004][1])
    at = 0
    for _ in range(count):
        n, = struct.unpack_from('>I',section[0x10006][1],at);at+=4
        assert 0<n<=28
        rows=list(struct.iter_unpack('>3I',section[0x10006][1][at:at+n*12]));at+=n*12
        assert all(m<103 and p==0 and j<103 for m,p,j in rows)
        palettes.append(rows)
    assert at==len(section[0x10006][1])
    at = 0
    for _ in range(count):
        n,width = struct.unpack_from('>2I',section[0x10007][1],at);at+=8
        assert width==16 and n%3==0
        indices=np.frombuffer(section[0x10007][1],dtype='>u2',offset=at,count=n)
        buffers.append(indices);at=(at+n*2+3)&~3
    assert at==len(section[0x10007][1])
    triangles=0
    for i,row in enumerate(struct.iter_unpack('>14I',section[0x10008][1])):
        _,layout,palette,_,_,_,material,ib,_,primitive,vo,vn,io,ni=row
        assert layout==palette==ib==i and material==0 and primitive==3 and vo==io==0
        p,joints=vertices[i]
        assert vn==len(p) and ni==len(buffers[ib]) and buffers[ib].max()<vn
        assert joints[:,:3].max()//3<len(palettes[palette])
        triangles += ni//3
    assert triangles==13386
    return dict(meshes=count,triangles=triangles,vertices=sum(len(p) for p,j in vertices),
                palette_and_index_bounds='PASS',finite_positions_and_weights='PASS')


def read_entry(index,entry):
    sector,_,size,flags=struct.unpack_from('>4I',index,16+entry*16)
    assert flags==0
    with (DATA/'LINKDATA_BNS.LNK').open('rb') as stream:
        stream.seek(sector*2048)
        return lzp2(stream.read(size))


def main():
    model=(OUT/'ujiyasu-body.g1m').read_bytes()
    verification=validate_model(model)
    baseline=OUT/'staging-baseline-index.bin'
    descriptors_backup=OUT/'staging-baseline-body-descriptors.bin'
    index_path=DATA/'LINKDATA_BNS.IDX'
    if not baseline.exists():baseline.write_bytes(index_path.read_bytes())
    if not descriptors_backup.exists():descriptors_backup.write_bytes((MODS/'body-descriptors.bin').read_bytes())
    index=bytearray(baseline.read_bytes())
    count,=struct.unpack_from('>I',index,4)
    assert len(index)==16+count*16
    descriptors=bytearray(descriptors_backup.read_bytes())
    assert len(descriptors)==68*16
    assert struct.unpack_from('>H',descriptors,65*16)[0]==65535
    unit=bytearray(read_entry(index,66));before_unit=bytes(unit)
    row=4+358*44
    assert unit[row+6:row+8]==bytes([32,87])
    unit[row+6]=65
    params=bytearray(read_entry(index,1577));before_params=bytes(params)
    assert len(params)==68*160
    params[65*160:66*160]=params[32*160:33*160]
    base=count
    additions=[(OUT/'ujiyasu-textures.g1t').read_bytes(),model,
               read_entry(index,1802),read_entry(index,1803),read_entry(index,1804),
               (OUT/'ujiyasu-textures.g1t').read_bytes()]
    replacements={66:bytes(unit),1577:bytes(params),**{base+i:blob for i,blob in enumerate(additions)}}
    descriptors[65*16:66*16]=descriptors[32*16:33*16]
    struct.pack_into('>HH',descriptors,65*16,base,base)
    index.extend(bytes(len(additions)*16));struct.pack_into('>I',index,4,count+len(additions))
    archive=DATA/'LINKDATA_BNS.LNK'
    assert archive.resolve().parent==(ROOT/'empires-sw4-ujiyasu-data/data').resolve()
    assert not archive.samefile(ROOT/'empires-xl-test-data/data/LINKDATA_BNS.LNK')
    with archive.open('ab') as stream:
        for entry,payload in sorted(replacements.items()):
            aligned=(stream.tell()+2047)&~2047
            stream.write(bytes(aligned-stream.tell()));stream.write(payload)
            sectors=(len(payload)+2047)//2048
            stream.write(bytes(aligned+sectors*2048-stream.tell()))
            struct.pack_into('>4I',index,16+entry*16,aligned//2048,sectors,len(payload),0)
    struct.pack_into('>I',index,8,archive.stat().st_size//2048)
    for entry,payload in replacements.items():assert read_entry(index,entry)==payload
    old=baseline.read_bytes()
    for entry in range(count):
        if entry not in (66,1577):assert index[16+entry*16:32+entry*16]==old[16+entry*16:32+entry*16]
    assert [(i,a,b) for i,(a,b) in enumerate(zip(before_unit,unit)) if a!=b]==[(row+6,32,65)]
    assert before_params[:65*160]==params[:65*160] and before_params[66*160:]==params[66*160:]
    assert descriptors[:65*16]==descriptors_backup.read_bytes()[:65*16]
    assert descriptors[66*16:]==descriptors_backup.read_bytes()[66*16:]
    index_path.write_bytes(index)
    (MODS/'body-descriptors.bin').write_bytes(descriptors)
    report=dict(model=verification,private_body=65,officer=358,motion=87,
                archive_entries=list(range(base,base+6)),
                changed_existing_entries=[66,1577],unit_changes='Only officer358 body32->65',
                weapons='All weapon/equipment/transform/action entries and descriptors unchanged',
                model_sha256=hashlib.sha256(model).hexdigest(),
                runtime_validation='Pending user launch',no_game_launched=True)
    (OUT/'body-staging.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
