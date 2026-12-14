"""Install the verified four-character presentation update; never launch Empires."""
from pathlib import Path
import hashlib, json, shutil, subprocess

ROOT = Path(__file__).resolve().parents[2]
RELEASE = ROOT / 'empires-xl'
CAPTURE = ROOT / 'empires-rex10/captures/2026-12-14/xl-coverage'
EXE = 'samurai_warriors_2_empires.exe'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def stopped():
    result = subprocess.run(['powershell', '-NoProfile', '-Command',
        'if(Get-Process samurai_warriors_2_empires -ErrorAction SilentlyContinue){exit 2}'])
    assert result.returncode == 0, 'Close Empires before installing.'

def save_hashes():
    files = list((RELEASE/'userdata').rglob('*.dat'))
    for name in ('gracia', 'yoshimoto'):
        files += list((RELEASE/f'runtime/mods/{name}/campaign-slots').rglob('*.bin'))
    return {str(p.relative_to(RELEASE)): sha(p) for p in files}

def install():
    stopped()
    backup = CAPTURE/'release-before'
    assert not backup.exists(), 'Backup already exists; refusing to replace it.'
    current = RELEASE/'runtime'/EXE
    assert sha(current) == 'aa6fa4c7316b43cc137735691e5efde556a21c0531be507efbeca10b5970bed2'
    before = save_hashes()
    files = [
        (ROOT/'empires-rex10/out/build/win-amd64-release'/EXE, Path('runtime')/EXE),
        (CAPTURE/'strategy-dialogue-v2.bin', Path('runtime/mods/xl-roster/strategy-dialogue-v2.bin')),
        (CAPTURE/'strategy-portraits-xl.tl', Path('runtime/mods/xl-roster/strategy-portraits-xl.tl')),
    ]
    assert all(source.is_file() for source, _ in files)
    backup.mkdir(parents=True)
    for _, relative in files:
        destination = RELEASE/relative
        if destination.exists():
            target = backup/relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(destination, target)
    for name in ('build-manifest.json', 'README.txt'):
        shutil.copy2(RELEASE/name, backup/name)
    stopped()
    installed = []
    for source, relative in files:
        destination = RELEASE/relative
        temporary = destination.with_suffix(destination.suffix+'.coverage-tmp')
        shutil.copy2(source, temporary)
        assert sha(source) == sha(temporary)
        temporary.replace(destination)
        installed.append(dict(path=relative.as_posix(), bytes=destination.stat().st_size,
                              sha256=sha(destination)))
    assert save_hashes() == before, 'Save preservation check failed.'
    manifest_path = RELEASE/'build-manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    records = {entry['path']: entry for entry in manifest['files']}
    records.update({entry['path']: entry for entry in installed})
    manifest['files'] = list(records.values())
    manifest['date'] = '2026-12-14'
    manifest['source_executable_sha256'] = sha(current)
    manifest['presentation_update'] = 'Toshiie/Motochika scene and strategy coverage'
    manifest['game_launched'] = False
    manifest_path.write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8')
    readme_path = RELEASE/'README.txt'
    readme = readme_path.read_text(encoding='utf-8').replace('13 December 2026', '14 December 2026')
    readme += ('\n14 December update: Toshiie and Motochika now have the same strategy\n'
               'portrait/subtitle and cutscene identity/presentation coverage as Gracia\n'
               'and Yoshimoto. Original XL gallery busts; authored unmatched speech is\n'
               'silent. Toshiie uses spear-compatible scene classification; Motochika\n'
               'has no borrowed event spear. Battle dialogue and saves are preserved.\n'
               'Offline regression checks passed; live scene confirmation remains pending.\n')
    readme_path.write_text(readme, encoding='utf-8')
    report = dict(installed=installed, saves_before=before, saves_unchanged=True,
                  backup=str(backup), game_launched=False)
    (CAPTURE/'install-report.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report))

if __name__ == '__main__':
    install()
