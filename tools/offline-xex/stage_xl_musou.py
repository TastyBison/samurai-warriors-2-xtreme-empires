"""Append exact XL Musou startup definitions to the private Gracia test only."""
import hashlib,json,struct
from xl_roster_inventory import ROOT,Archive
from inspect_ui_archive import lzp2
from prepare_xl_buff_effects import records

MAPPING={326:362,327:363,330:366,331:367,334:370,335:371,359:393,360:394}

def stage():
    target=ROOT/'empires-gracia-test'; data=target/'game_files/data';mods=target/'runtime/mods/xl-roster'
    out=ROOT/'empires-rex10/captures/2026-12-06/xl-musou';out.mkdir(parents=True,exist_ok=True)
    x,e=Archive('xl'),Archive('empires')
    source=records(x.get(x.names.index('/effect/EFFECT_DEF_ALL_ORIG_1P.BIN')))
    idxpath=data/'LINKDATA_BNS.IDX';lnk=data/'LINKDATA_BNS.LNK';idx=bytearray(idxpath.read_bytes())
    def read(i):
        sector,_,size,flags=struct.unpack_from('>4I',idx,16+i*16);assert flags==0
        with lnk.open('rb') as f:f.seek(sector*2048);return lzp2(f.read(size))
    ids=sorted(MAPPING.values());newmap={old:437+ids.index(xl) for old,xl in MAPPING.items()}
    meta=b'XLMF'+struct.pack('>I',8)+b''.join(struct.pack('>II',k,v) for k,v in newmap.items())
    entries=[i for i,n in enumerate(e.names) if n.startswith('/effect/EFFECT_DEF_') and n.endswith('.BIN')]
    original_size=lnk.stat().st_size
    first=records(read(entries[0]));assert len(first) in (437,445)
    if len(first)==437:
        assert not (out/'before.idx').exists(), 'Existing rollback journal: inspect before staging again'
        (out/'before.idx').write_bytes(idx)
        (out/'rollback.json').write_text(json.dumps({'lnk_bytes':original_size,'index_sha256':hashlib.sha256(idx).hexdigest()},indent=2))
        with lnk.open('ab') as f:
            for entry in entries:
                old=records(read(entry));assert len(old)==437
                rows=old+[source[i] for i in ids]
                blob=bytearray(struct.pack('>I',len(rows))+bytes(len(rows)*8));blob.extend(bytes(-len(blob)%16))
                for i,row in enumerate(rows):
                    struct.pack_into('>II',blob,4+i*8,len(blob),len(row));blob.extend(row);blob.extend(bytes(-len(blob)%16))
                assert records(blob)[:437]==old
                sector=(f.tell()+2047)//2048;f.write(bytes(sector*2048-f.tell()));f.write(blob)
                sectors=(len(blob)+2047)//2048;f.write(bytes(sectors*2048-len(blob)))
                struct.pack_into('>4I',idx,16+entry*16,sector,sectors,len(blob),0)
        struct.pack_into('>I',idx,8,lnk.stat().st_size//2048);idxpath.write_bytes(idx)
    (mods/'musou-effect-ids.bin').write_bytes(meta)
    for entry in entries:
        rows=records(read(entry));assert len(rows)==445
        assert rows[437:]==[source[i] for i in ids]
    manifest_path=target/'asset-manifest.json';manifest=json.loads(manifest_path.read_text())
    manifest['effects']['effect_count']=445
    manifest['effects']['musou_startup']={str(k):{'xl':v,'private':newmap[k]} for k,v in MAPPING.items()}
    manifest_path.write_text(json.dumps(manifest,indent=2)+'\n')
    (ROOT/'empires-rex10/src/recomp/GraciaEffectLayout.h').write_text(
        '#pragma once\nnamespace sw2e::xl {\ninline constexpr unsigned kGraciaEffectCount=445;\ninline constexpr unsigned kGraciaRecipeCount=35;\n}\n')
    report={'status':'PASS: exact XL startup effects staged; in-game validation pending','banks':len(entries),
        'source_effects':ids,'existing_effect_rows_preserved':437,'game_launched':False,
        'startup_mapping':manifest['effects']['musou_startup']}
    (out/'assets.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))

if __name__=='__main__':stage()
