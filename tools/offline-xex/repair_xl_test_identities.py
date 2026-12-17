"""Repair the isolated combat test's motion/unit/officer ID mix-up; no game launch."""
from pathlib import Path
import json, shutil, struct
from xl_roster_inventory import Archive
from install_xl_coverage import ROOT, EXE, sha, stopped
from install_gracia_orbit_voice import saves
from make_xl_level20_test import REL, RANKS, ceilings

PACKAGE = ROOT/'empires-xl-level20-test'
CAPTURE = ROOT/'empires-rex10/captures/2026-12-17/xl-officer-identities'
PREVIOUS = '97d2a1dbd0117c7def0814f5449ac0d325cc156b55f88593971a13c57348cc2a'


def repair_save(current, original, archive):
    assert len(current) == len(original) == 618496
    result = bytearray(current)
    allowed = set()
    def put(at, value):
        result[at:at+len(value)] = value
        allowed.update(range(at, at+len(value)))
    # Restore only fields the original test generator changed on generic92/93.
    profile_fields = ((0,4), (6,10), (18,40))
    snapshot_fields = ((2,6), (12,1), (17,6), (23,40), (80,4))
    for officer in (92,93):
        profile = 18136+804+officer*72
        for offset, size in profile_fields:
            at=profile+offset;put(at,original[at:at+size])
        for slot in range(3):
            snapshot=502208+slot*38060+200+officer*84
            for offset,size in snapshot_fields:
                at=snapshot+offset;put(at,original[at:at+size])
        at=18136+6+officer//8;bit=1<<(officer%8)
        put(at,bytes([(result[at]&~bit)|(original[at]&bit)]))
    units=archive.get(66);politics=archive.get(352)
    assert len(units)==4+struct.unpack_from('>I',units)[0]*44
    corrected=[]
    for officer,unit,body,motion,name in (
        (26,35,26,104,'Kojiro Sasaki'), (27,36,27,105,'Katsuie Shibata')):
        static=politics[3500+officer*156:3500+(officer+1)*156]
        assert struct.unpack_from('>H',static)[0]==unit
        assert units[4+unit*44+6:4+unit*44+8]==bytes((body,motion))
        life,musou,stats=ceilings(static)
        profile=18136+804+officer*72
        put(profile,struct.pack('>I',95000))
        put(profile+6,struct.pack('>HH',life,musou))
        put(profile+10,stats);put(profile+18,RANKS)
        at=18136+6+officer//8;put(at,bytes([result[at]|(1<<(officer%8))]))
        for slot in range(3):
            at=502208+slot*38060+200+officer*84
            put(at+2,struct.pack('>HHH',10000,life,musou))
            put(at+12,b'\x13');put(at+17,stats);put(at+23,RANKS)
            put(at+80,struct.pack('>I',95000))
        assert struct.unpack_from('>I',result,profile)[0]==95000
        assert result[profile+18:profile+58]==RANKS
        corrected.append(dict(name=name,officer=officer,unit=unit,body=body,
                              motion=motion,life=life,musou=musou,stats=list(stats)))
    changed={i for i,(a,b) in enumerate(zip(current,result)) if a!=b}
    assert changed and changed<=allowed
    for officer in (92,93):
        profile=18136+804+officer*72
        for offset,size in profile_fields:
            at=profile+offset;assert result[at:at+size]==original[at:at+size]
    return bytes(result),corrected,sorted(changed)


def install():
    stopped()
    backup=CAPTURE/'before';assert not backup.exists()
    target=PACKAGE/'runtime'/EXE
    assert sha(target)==PREVIOUS
    source=ROOT/'empires-rex10/out/build/win-amd64-release'/EXE
    assert source.is_file() and sha(source)!=PREVIOUS
    save_path=PACKAGE/'userdata'/REL
    current=save_path.read_bytes();original=(PACKAGE/'original-save.dat').read_bytes()
    repaired,characters,changed=repair_save(current,original,Archive('empires'))
    normal=ROOT/'empires-xl'
    normal_before=dict(executable=sha(normal/'runtime'/EXE),saves=saves(normal),
                       launcher=sha(ROOT/'Play-Empires.cmd'))
    before=saves(PACKAGE)
    backup.mkdir(parents=True)
    relative_save=Path('userdata')/REL
    for relative in (Path('runtime')/EXE,relative_save,Path('test-manifest.json'),
                     Path('build-manifest.json'),Path('README.txt')):
        path=PACKAGE/relative
        if path.exists():
            destination=backup/relative;destination.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(path,destination)
    stopped()
    tmp=save_path.with_suffix('.identity-tmp');tmp.write_bytes(repaired);tmp.replace(save_path)
    tmp=target.with_suffix('.identity-tmp');shutil.copy2(source,tmp)
    assert sha(tmp)==sha(source);tmp.replace(target)
    for name in ('test-manifest.json','build-manifest.json'):
        path=PACKAGE/name
        if not path.exists():continue
        manifest=json.loads(path.read_text(encoding='utf-8'))
        for entry in manifest.get('characters',[]):
            if isinstance(entry,dict):
                for c in characters:
                    if entry.get('name')==c['name']:entry.update(c)
        for entry in manifest.get('files',[]):
            if entry['path'] in (f'runtime/{EXE}',relative_save.as_posix()):
                file=PACKAGE/entry['path'];entry.update(bytes=file.stat().st_size,sha256=sha(file))
        manifest['test_only_roster_override']=dict(enabled=True,officers=[26,27],
            units=[35,36],motions=[104,105],regular_unlock_checks_unchanged=True)
        manifest['identity_repair']=dict(date='2026-12-17',restored_generic_officers=[92,93],
            corrected=characters,save_changed_bytes=len(changed),game_launched=False)
        manifest['source_executable_sha256']=sha(source)
        path.write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    with (PACKAGE/'README.txt').open('a',encoding='utf-8') as f:
        f.write('\n17 December identity correction: Kojiro is officer26/unit35,\n'
                'Katsuie officer27/unit36. Motions104/105 are NOT unit IDs.\n'
                'Both named officers now have level20/max-skills test progression.\n'
                'Generic officers92/93 had test-added fields restored from the\n'
                'untouched original test-save backup; other save data preserved.\n')
    after=saves(PACKAGE);save_key=relative_save.as_posix()
    assert before.keys()==after.keys()
    assert all(after[k]==v for k,v in before.items() if k!=save_key)
    assert dict(executable=sha(normal/'runtime'/EXE),saves=saves(normal),
                launcher=sha(ROOT/'Play-Empires.cmd'))==normal_before
    report=dict(executable_sha256=sha(source),normal_package_unchanged=True,
        corrected=characters,restored_generic_officers=[92,93],changed_save_offsets=changed,
        unrelated_save_data_preserved=True,backup=str(backup),game_launched=False)
    (CAPTURE/'install-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='changed_save_offsets'},indent=2))


if __name__=='__main__':install()
