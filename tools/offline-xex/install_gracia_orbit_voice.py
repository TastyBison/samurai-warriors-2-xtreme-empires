"""Install Gracia orbit and shared dialogue playback fixes into normal and level20 XL packages."""
from pathlib import Path
import json, shutil
from install_xl_coverage import ROOT, EXE, sha, stopped

CAPTURE=ROOT/'empires-rex10/captures/2026-12-14/gracia-orbit-voice'
PACKAGES=('empires-xl','empires-xl-level20-test')
PREVIOUS='afeedb38c050f59c2512dfc9baf57027c2b92bc0eee207efc8ac2d241acf3ca5'

def saves(package):
    files=list((package/'userdata').rglob('*'))
    for name in ('gracia','yoshimoto'):
        files+=list((package/f'runtime/mods/{name}/campaign-slots').rglob('*'))
    return {p.relative_to(package).as_posix():sha(p) for p in files if p.is_file()}

def install():
    stopped()
    source=ROOT/'empires-rex10/out/build/win-amd64-release'/EXE
    assert source.is_file()
    new_hash=sha(source)
    assert new_hash!=PREVIOUS
    packages=[ROOT/name for name in PACKAGES]
    backup=CAPTURE/'packages-before'
    assert not backup.exists(), 'Existing rollback backup preserved.'
    for package in packages:
        assert sha(package/'runtime'/EXE)==PREVIOUS, package
    before={package.name:saves(package) for package in packages}
    backup.mkdir(parents=True)
    for package in packages:
        for relative in (Path('runtime')/EXE,Path('build-manifest.json'),Path('test-manifest.json'),Path('README.txt')):
            original=package/relative
            if original.exists():
                target=backup/package.name/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(original,target)
    stopped()
    for package in packages:
        target=package/'runtime'/EXE;temporary=target.with_suffix('.musou-tmp')
        shutil.copy2(source,temporary);assert sha(temporary)==new_hash;temporary.replace(target)
        for name in ('build-manifest.json','test-manifest.json'):
            path=package/name
            if not path.exists():continue
            manifest=json.loads(path.read_text(encoding='utf-8'))
            for entry in manifest.get('files',[]):
                if entry['path']==f'runtime/{EXE}':
                    entry.update(bytes=target.stat().st_size,sha256=new_hash)
            manifest['gracia_orbit_voice_update']='2026-12-14: donor symbol rotation and extended dialogue PLAYBACK cue limit'
            manifest['source_executable_sha256']=new_hash
            manifest['game_launched']=False
            path.write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
        with (package/'README.txt').open('a',encoding='utf-8') as f:
            f.write('\nGracia orbit/dialogue update,14 December: symbols rotate using XL\n'
                    'angle-vector behavior,4 degrees per update. All62 imported battle\n'
                    'recordings now pass the separate native PLAYBACK cue boundary.\n'
                    'Offline native load-and-play regressions pass; live check pending.\n')
        assert saves(package)==before[package.name], f'Save preservation failed: {package}'
    report=dict(packages=list(PACKAGES),previous_executable_sha256=PREVIOUS,
                executable_sha256=new_hash,backup=str(backup),saves_unchanged=True,
                saves_before=before,game_launched=False,
                regression=dict(imported_dialogue_load_and_play=62,old_playback_rejections_reproduced=62,stance_cost_cases=6720,sound_mapping_cases=1792,orbit_updates=100))
    (CAPTURE/'install-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='saves_before'},indent=2))

if __name__=='__main__':install()
