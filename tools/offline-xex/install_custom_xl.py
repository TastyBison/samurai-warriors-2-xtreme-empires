"""Install custom XL movesets into the normal package without touching saves."""
from pathlib import Path
import json, shutil
from install_xl_coverage import ROOT, RELEASE, EXE, sha, stopped, save_hashes

CAPTURE=ROOT/'empires-rex10/captures/2026-12-14/custom-xl'

def install():
    stopped()
    backup=CAPTURE/'release-before'
    assert not backup.exists(), 'Existing backup preserved; update already staged.'
    current=RELEASE/'runtime'/EXE
    assert sha(current)=='4f18cad19768a89a366941095c9a4307893460885ff265d12ac23827775f74ea'
    files=[(ROOT/'empires-rex10/out/build/win-amd64-release'/EXE,Path('runtime')/EXE),
           (CAPTURE/'new-officer-xl-labels.tl',Path('runtime/mods/new-officer-xl-labels.tl'))]
    assert all(source.is_file() for source,_ in files)
    before=save_hashes()
    backup.mkdir(parents=True)
    for _,relative in files:
        destination=RELEASE/relative
        if destination.exists():
            target=backup/relative;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(destination,target)
    for name in ('build-manifest.json','README.txt'):shutil.copy2(RELEASE/name,backup/name)
    stopped()
    records=[]
    for source,relative in files:
        destination=RELEASE/relative
        temporary=destination.with_suffix(destination.suffix+'.custom-xl-tmp')
        shutil.copy2(source,temporary);assert sha(temporary)==sha(source)
        temporary.replace(destination)
        records.append(dict(path=relative.as_posix(),bytes=destination.stat().st_size,sha256=sha(destination)))
    assert before==save_hashes(), 'Save preservation check failed.'
    path=RELEASE/'build-manifest.json';manifest=json.loads(path.read_text(encoding='utf-8'))
    entries={entry['path']:entry for entry in manifest['files']}
    entries.update({entry['path']:entry for entry in records});manifest['files']=list(entries.values())
    manifest['source_executable_sha256']=sha(current)
    manifest['custom_xl_movesets']=['Toshiie','Motochika','Gracia','Yoshimoto','Kojiro','Katsuie']
    manifest['game_launched']=False
    path.write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    with (RELEASE/'README.txt').open('a',encoding='utf-8') as f:
        f.write('\nCustom officers: all six XL movesets are available in the Weapon/style\n'
                'list for male and female characters. Existing five female-only stock\n'
                'styles retain their restrictions. Custom bodies, colours and voices\n'
                'remain their own; equipment matches the selected style. Existing saves\n'
                'are unchanged. Offline save/reload/preview routing tests passed;\n'
                'live editor and combat confirmation remains pending.\n')
    report=dict(installed=records,saves_unchanged=True,saves_before=before,backup=str(backup),game_launched=False)
    (CAPTURE/'install-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))

if __name__=='__main__':install()
