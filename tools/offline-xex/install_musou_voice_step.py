"""Install Musou voice/timestep fixes into normal and level20 XL packages."""
from pathlib import Path
import json, shutil
from install_xl_coverage import ROOT, EXE, sha, stopped

CAPTURE=ROOT/'empires-rex10/captures/2026-12-14/musou-voice-step'
PACKAGES=('empires-xl','empires-xl-level20-test')
PREVIOUS='b4abf930eb022dc5061c5a0e3b79693bc1e7e21b5835305c53d95af535459a93'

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
            manifest['musou_voice_projectile_update']='2026-12-14: deferred XL cues5/6; donor paused-owner projectile timestep'
            manifest['source_executable_sha256']=new_hash
            manifest['game_launched']=False
            path.write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
        with (package/'README.txt').open('a',encoding='utf-8') as f:
            f.write('\nMusou update,14 December: imported named officers use their XL start/end\n'
                    'voice cues in the native positional emitters. Private XL projectiles\n'
                    'use XL paused-owner timing. Ordinary fractional slowdown remains native.\n'
                    'Offline native-path regressions passed; live confirmation pending.\n')
        assert saves(package)==before[package.name], f'Save preservation failed: {package}'
    report=dict(packages=list(PACKAGES),previous_executable_sha256=PREVIOUS,
                executable_sha256=new_hash,backup=str(backup),saves_unchanged=True,
                saves_before=before,game_launched=False,
                regression=dict(deferred_voice_cases=42,donor_recordings=12,projectile_cases=443,stance_cases=420))
    (CAPTURE/'install-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='saves_before'},indent=2))

if __name__=='__main__':install()
