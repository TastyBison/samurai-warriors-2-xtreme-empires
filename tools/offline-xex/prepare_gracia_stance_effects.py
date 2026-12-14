"""Stage original XL EFB217/241 without rewriting existing game archive bytes."""
import hashlib,json,struct
from pathlib import Path
from xl_roster_inventory import ROOT,Archive
from inspect_ui_archive import lzp2
from prepare_xl_buff_effects import records
OUT=ROOT/'empires-rex10/captures/2026-12-14/gracia-stance-audit'

def stage():
    OUT.mkdir(parents=True,exist_ok=True)
    package=ROOT/'empires-xl';data=package/'game_files/data'
    original=(data/'LINKDATA_BNS.IDX').read_bytes();index=bytearray(original)
    lnk=data/'LINKDATA_BNS.LNK';base=lnk.stat().st_size
    donor=Archive('xl');emp=Archive('empires')
    effects=records(donor.get(donor.names.index('/effect/EFFECT_DEF_ALL_ORIG_1P.BIN')))
    appended=bytearray();changed=[]
    with lnk.open('rb') as f:
        for i,name in enumerate(emp.names):
            if not name.startswith('/effect/EFFECT_DEF_') or not name.endswith('.BIN'):continue
            sector,_,size,flags=struct.unpack_from('>4I',original,16+i*16);assert not flags
            f.seek(sector*2048);old=records(lzp2(f.read(size)));assert len(old)==451
            rows=old+[effects[217],effects[241]]
            blob=bytearray(struct.pack('>I',len(rows))+bytes(8*len(rows)));blob.extend(bytes(-len(blob)%16))
            for j,row in enumerate(rows):
                struct.pack_into('>II',blob,4+j*8,len(blob),len(row));blob.extend(row);blob.extend(bytes(-len(blob)%16))
            assert records(blob)[:451]==old and records(blob)[451:]==[effects[217],effects[241]]
            offset=base+len(appended);assert offset%2048==0
            sectors=(len(blob)+2047)//2048;appended+=blob+bytes(sectors*2048-len(blob))
            struct.pack_into('>4I',index,16+i*16,offset//2048,sectors,len(blob),0)
            changed.append(dict(entry=i,name=name,bytes=len(blob)))
    struct.pack_into('>I',index,8,(base+len(appended))//2048)
    # No descriptor/resource IDs shift and all non-effect index rows stay exact.
    changed_ids={r['entry'] for r in changed}
    for i in range(struct.unpack_from('>I',original,4)[0]):
        if i not in changed_ids:assert index[16+i*16:32+i*16]==original[16+i*16:32+i*16]
    (OUT/'effect-append.bin').write_bytes(appended);(OUT/'effect-index.bin').write_bytes(index)
    report=dict(base_lnk_bytes=base,base_index_sha256=hashlib.sha256(original).hexdigest(),
                added_bytes=len(appended),effect_count=453,donor_to_private={217:451,241:452},banks=changed)
    (OUT/'effect-stage.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(banks=len(changed),effects=453,added_bytes=len(appended),donor_to_private=report['donor_to_private'])))
if __name__=='__main__':stage()
