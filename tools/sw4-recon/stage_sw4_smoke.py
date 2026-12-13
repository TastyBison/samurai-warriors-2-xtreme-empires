"""Append the smoke EFB only to the isolated SW4 fork. Never launch it."""
import hashlib,json,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'offline-xex'))
from xl_roster_inventory import Archive
from prepare_xl_buff_effects import records
from prepare_sw4_smoke import ROOT,OUT

def stage():
    folder=ROOT/'empires-sw4-ujiyasu-data/data'
    ip=folder/'LINKDATA_BNS.IDX';lp=folder/'LINKDATA_BNS.LNK'
    index=bytearray(ip.read_bytes());before=bytes(index)
    backup=OUT/'smoke-baseline-index.bin'
    if not backup.exists():backup.write_bytes(index)
    refinement_backup=OUT/'smoke-refinement-baseline-index.bin'
    if not refinement_backup.exists():refinement_backup.write_bytes(index)
    effect=(OUT/'sw4-smoke.efb').read_bytes();emp=Archive('empires');changes=[]
    assert lp.resolve()!=emp.path.resolve()
    with lp.open('r+b') as f:
        for entry,name in enumerate(emp.names):
            if not name.startswith('/effect/EFFECT_DEF_') or not name.endswith('.BIN'):continue
            sector,_,size,flags=struct.unpack_from('>4I',index,16+entry*16);assert not flags
            f.seek(sector*2048);old=records(f.read(size));assert len(old) in (418,419)
            assert old[:395]==records(emp.get(entry))
            if len(old)==419:
                if old[418]==effect:continue
            rows=old[:418]+[effect];b=bytearray(struct.pack('>I',len(rows))+bytes(len(rows)*8));b+=bytes(-len(b)%16)
            for i,row in enumerate(rows):
                struct.pack_into('>II',b,4+i*8,len(b),len(row));b+=row;b+=bytes(-len(b)%16)
            assert records(b)[:418]==old[:418]
            f.seek(0,2);start=(f.tell()+2047)&~2047;f.write(bytes(start-f.tell()));f.write(b)
            sectors=(len(b)+2047)//2048;f.write(bytes(sectors*2048-len(b)))
            struct.pack_into('>4I',index,16+entry*16,start//2048,sectors,len(b),0);changes.append(entry)
        struct.pack_into('>I',index,8,f.seek(0,2)//2048)
    for i in range(struct.unpack_from('>I',index,4)[0]):
        if i not in changes:assert index[16+i*16:32+i*16]==before[16+i*16:32+i*16]
    ip.write_bytes(index)
    runtime=ROOT/'empires-sw4-ujiyasu/runtime'
    (runtime/'mods/xl-roster/sw4-smoke.g1t').write_bytes((OUT/'sw4-smoke.g1t').read_bytes())
    exe=ROOT/'empires-sw4-ujiyasu/out/build/win-amd64-release/samurai_warriors_2_empires.exe'
    target=runtime/exe.name
    saved=OUT/'pre-smoke.exe'
    if not saved.exists():saved.write_bytes(target.read_bytes())
    target.write_bytes(exe.read_bytes())
    report=dict(updated_effect_banks=len(changes),all_prior_418_effects_preserved=True,
                other_archive_rows_unchanged=True,exe_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),game_launched=False)
    (OUT/'smoke-install.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
    manifest=json.loads((OUT/'smoke-adaptation.json').read_text())
    manifest.update(installed=True,runtime_validation='Pending manual R1+X visual test')
    (OUT/'smoke-adaptation.json').write_text(json.dumps(manifest,indent=2))
if __name__=='__main__':stage()
