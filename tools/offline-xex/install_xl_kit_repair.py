"""Install verified kit-data/root-height repairs into the isolated Level20 test."""
from pathlib import Path
import json,struct,shutil,hashlib
from install_xl_coverage import ROOT,EXE,stopped
from install_gracia_orbit_voice import saves
from make_xl_level20_test import sha
from prepare_xl_element_repair import OUT,PACKAGE,read_entry

PREVIOUS='9607bc0485341199398df8085446b3e5da789891179bd1a0054be7451cca4d53'


def install():
    stopped()
    backup=OUT/'before';assert not backup.exists()
    audit=json.loads((OUT/'element-audit.json').read_text())
    source=ROOT/'empires-rex10/out/build/win-amd64-release'/EXE
    target=PACKAGE/'runtime'/EXE
    assert sha(target)==PREVIOUS and sha(source)!=PREVIOUS
    normal=ROOT/'empires-xl';normal_before=sha(normal/'runtime'/EXE)
    save_before=saves(PACKAGE);normal_saves=saves(normal)
    folder=PACKAGE/'game_files/data';idx_path=folder/'LINKDATA_BNS.IDX';lnk=folder/'LINKDATA_BNS.LNK'
    index_before=idx_path.read_bytes();index=bytearray(index_before)
    originals={}
    for row in audit:
        key=row['character'];entry=row['main_entry']
        assert hashlib.sha256(read_entry(PACKAGE,entry)).hexdigest()==row['main_before_sha256']
        path=PACKAGE/f'runtime/mods/xl-roster/{key}-projectile-bank.bin'
        assert sha(path)==row['bank_before_sha256']
        if row['corrected_projectiles']:originals[path.relative_to(PACKAGE)]=path
    backup.mkdir(parents=True)
    for relative in [Path('runtime')/EXE,Path('game_files/data/LINKDATA_BNS.IDX'),
                     Path('test-manifest.json'),Path('build-manifest.json'),Path('README.txt'),*originals]:
        path=PACKAGE/relative
        if path.exists():
            saved=backup/relative;saved.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,saved)
    old_size=lnk.stat().st_size
    (backup/'archive-before.json').write_text(json.dumps(dict(original_bytes=old_size,
        rollback='Restore backed-up IDX to ignore appended data; original LNK prefix is untouched.'),indent=2)+'\n')
    stopped()
    with lnk.open('ab') as f:
        for row in audit:
            if not row['corrected_attacks']:continue
            blob=(OUT/f"{row['character']}-element-main.bin").read_bytes()
            f.write(bytes(-f.tell()%2048));sector=f.tell()//2048
            f.write(blob);f.write(bytes(-f.tell()%2048))
            struct.pack_into('>4I',index,16+row['main_entry']*16,sector,(len(blob)+2047)//2048,len(blob),0)
    temporary=idx_path.with_suffix('.kit-tmp');temporary.write_bytes(index);temporary.replace(idx_path)
    changed_files=[Path('game_files/data/LINKDATA_BNS.IDX'),Path('game_files/data/LINKDATA_BNS.LNK'),Path('runtime')/EXE]
    for row in audit:
        key=row['character']
        assert read_entry(PACKAGE,row['main_entry'])==(OUT/f'{key}-element-main.bin').read_bytes()
        if row['corrected_projectiles']:
            relative=Path(f'runtime/mods/xl-roster/{key}-projectile-bank.bin');path=PACKAGE/relative
            temporary=path.with_suffix('.kit-tmp');shutil.copy2(OUT/f'{key}-element-projectiles.bin',temporary);temporary.replace(path)
            changed_files.append(relative)
    temporary=target.with_suffix('.kit-tmp');shutil.copy2(source,temporary);assert sha(temporary)==sha(source);temporary.replace(target)
    hashes={p.as_posix():dict(bytes=(PACKAGE/p).stat().st_size,sha256=sha(PACKAGE/p)) for p in changed_files}
    for name in ('test-manifest.json','build-manifest.json'):
        path=PACKAGE/name
        if not path.exists():continue
        manifest=json.loads(path.read_text(encoding='utf-8'))
        for entry in manifest.get('files',[]):
            if entry['path'] in hashes:entry.update(hashes[entry['path']])
        manifest['kit_repair']=dict(date='2026-12-17',named_root_policy=True,element_fields=True,
            animations_and_damage_preserved=True,live_verified=False,
            unresolved=['Kojiro grab healing','Kojiro final charge behavior','three-bar effect sound routing'])
        manifest['source_executable_sha256']=sha(source)
        path.write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    with (PACKAGE/'README.txt').open('a',encoding='utf-8') as f:
        f.write('\n17 December kit audit: scoped XL root-height handling for named\n'
                'Kojiro/Katsuie; corrected widened element-field conversion for all\n'
                'six private kits. Animations/damage/effect IDs preserved.\n'
                'Offline root-height tests and full attack-field audit pass.\n'
                'Grab healing, C9 behavior and three-bar sounds need further\n'
                'verification; this update does not claim complete kit parity.\n')
    assert saves(PACKAGE)==save_before and saves(normal)==normal_saves
    assert sha(normal/'runtime'/EXE)==normal_before
    report=dict(executable_sha256=sha(source),backup=str(backup),original_archive_bytes=old_size,
        installed_hashes=hashes,saves_unchanged=True,normal_build_unchanged=True,game_launched=False)
    (OUT/'install-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='installed_hashes'},indent=2))


if __name__=='__main__':install()
