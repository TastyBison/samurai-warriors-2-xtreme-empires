"""Audit all six kits and stage byte-limited XL element-selector repairs."""
from pathlib import Path
import json,struct,hashlib
from xl_roster_inventory import ROOT,Archive
from inspect_ui_archive import lzp2
from prepare_xl_counterparts import verify,convert_main
from prepare_xl_projectiles import convert_record

OUT=ROOT/'empires-rex10/captures/2026-12-17/counterpart-kit'
PACKAGE=ROOT/'empires-xl-level20-test'
CHARACTERS=(('kojiro',104,894),('katsuie',105,896),('toshiie',112,886),
            ('motochika',113,888),('gracia',114,890),('yoshimoto',115,892))


def read_entry(package,index):
    folder=package/'game_files/data'
    idx=(folder/'LINKDATA_BNS.IDX').read_bytes()
    sector,blocks,size,flags=struct.unpack_from('>4I',idx,16+index*16)
    assert flags==0
    with (folder/'LINKDATA_BNS.LNK').open('rb') as f:
        f.seek(sector*2048);return lzp2(f.read(size))


def mapping(key):
    if key in ('gracia','yoshimoto'):
        p=json.loads((ROOT/f'tools/offline-xex/{key}/manifest.json').read_text())['projectiles']
        if isinstance(p,list):return {r['donor']:r['private'] for r in p if r['private'] is not None}
        return {int(k):v for k,v in p.items()}
    p=json.loads((ROOT/'tools/offline-xex/xl-roster/projectile-candidates.json').read_text())
    return {int(k):v for k,v in p[key]['xl_to_private_id'].items()}


def prepare():
    OUT.mkdir(parents=True,exist_ok=True)
    xl=Archive('xl');emp=Archive('empires');bullets=xl.get(454)
    descriptors=(PACKAGE/'runtime/mods/xl-roster/motion-descriptors.bin').read_bytes()
    report=[]
    for key,motion,source_index in CHARACTERS:
        source=xl.get(source_index)
        entry,aux_entry=struct.unpack_from('>HH',descriptors,motion*12)
        before=read_entry(PACKAGE,entry);fixed=bytearray(before)
        source_start=struct.unpack_from('>I',source,16)[0]
        native_start=struct.unpack_from('>I',fixed,16)[0]
        states,attacks=struct.unpack_from('>II',source,source_start+8)
        assert struct.unpack_from('>II',fixed,native_start+8)==(states,attacks)
        source_at=source_start+16+states*32;native_at=native_start+16+states*32
        changed=[]
        for i in range(attacks):
            row=source[source_at+i*60:source_at+(i+1)*60]
            element=struct.unpack_from('>H',row,28)[0];assert element<=255
            at=native_at+i*48+25
            if fixed[at]!=element:
                changed.append(dict(state=struct.unpack_from('>H',row,2)[0],
                                    old_element=fixed[at],xl_element=element,offset=at))
            fixed[at]=element
        ids=mapping(key)
        verify(source,fixed,ids)
        expected,omitted=convert_main(source,ids)
        assert not omitted and fixed==expected
        allowed={r['offset'] for r in changed}
        assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(before,fixed)))
        assert len(before)==len(fixed)
        bank_path=PACKAGE/f'runtime/mods/xl-roster/{key}-projectile-bank.bin'
        bank_before=bank_path.read_bytes();bank=bytearray(bank_before);projectile_changes=[]
        for donor,private in ids.items():
            row=bullets[16+donor*84:16+(donor+1)*84]
            assert len(row)==84
            at=16+private*72
            assert struct.unpack_from('>H',bank,at+2)[0]==private
            element=struct.unpack_from('>H',row,28)[0];assert element<=255
            if bank[at+25]!=element:
                projectile_changes.append(dict(donor=donor,private=private,old_element=bank[at+25],
                                               xl_element=element,offset=at+25))
            bank[at+25]=element
        allowed={r['offset'] for r in projectile_changes}
        assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(bank_before,bank)))
        (OUT/f'{key}-element-main.bin').write_bytes(fixed)
        (OUT/f'{key}-element-projectiles.bin').write_bytes(bank)
        report.append(dict(character=key,motion=motion,main_entry=entry,source_entry=source_index,
            states=states,attacks=attacks,auxiliary_matches_XL=read_entry(PACKAGE,aux_entry)==xl.get(source_index+1),
            corrected_attacks=changed,corrected_projectiles=projectile_changes,
            main_before_sha256=hashlib.sha256(before).hexdigest(),bank_before_sha256=hashlib.sha256(bank_before).hexdigest(),
            animation_and_other_fields_preserved=True,live_verified=False))
    # Independent native parity proves the actual widened-field semantics.
    native_bullets=emp.get(1581)
    for i in (14,15,16,17,18,19,21,209):
        assert convert_record(bullets[16+i*84:16+(i+1)*84])==native_bullets[16+i*72:16+(i+1)*72]
    (OUT/'element-audit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps([dict(character=r['character'],states=r['states'],attacks=r['attacks'],
        attack_elements_fixed=len(r['corrected_attacks']),projectile_elements_fixed=len(r['corrected_projectiles']),
        aux_matches=r['auxiliary_matches_XL']) for r in report],indent=2))


if __name__=='__main__':prepare()
