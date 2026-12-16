"""Install the opt-in six-character roster in the isolated Level 20 test only."""
from pathlib import Path
import json, shutil
from install_xl_coverage import ROOT, EXE, sha, stopped
from install_gracia_orbit_voice import saves

CAPTURE = ROOT/'empires-rex10/captures/2026-12-16/xl-test-roster-v2'
PREVIOUS = '4e48f6554dbb38b54762983f1fe0f69615ad5f0aa7aafacdb50f34340ca6f608'
FLAG = '--sw2e_xl_test_all_six=true'


def install():
    stopped()
    package = ROOT/'empires-xl-level20-test'
    normal = ROOT/'empires-xl'
    launcher = ROOT/'Play Empires - XL Level 20 Test.cmd'
    source = ROOT/'empires-rex10/out/build/win-amd64-release'/EXE
    target = package/'runtime'/EXE
    backup = CAPTURE/'before'
    assert not backup.exists(), 'Preserve the existing rollback backup.'
    assert sha(target) == PREVIOUS
    before_saves = saves(package)
    normal_before = dict(executable=sha(normal/'runtime'/EXE), saves=saves(normal),
                         launcher=sha(ROOT/'Play-Empires.cmd'))
    backup.mkdir(parents=True)
    config = Path('runtime/samurai_warriors_2_empires.toml')
    relatives = [Path('runtime')/EXE, config, Path('test-manifest.json'),
                 Path('build-manifest.json'), Path('README.txt')]
    for relative in relatives:
        original = package/relative
        if original.exists():
            saved = backup/relative
            saved.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(original, saved)
    shutil.copy2(launcher, backup/launcher.name)
    new_hash = sha(source)
    assert new_hash != PREVIOUS
    stopped()
    temporary = target.with_suffix('.roster-tmp')
    shutil.copy2(source, temporary)
    assert sha(temporary) == new_hash
    temporary.replace(target)
    # The normal launcher never receives this switch; the compiled default is false.
    text = launcher.read_text()
    if FLAG not in text:
        text = text.replace('--sw2e_xl_roster=true', '--sw2e_xl_roster=true '+FLAG, 1)
    launcher.write_text(text)
    text = (package/config).read_text()
    assert 'sw2e_xl_test_all_six' not in text
    text = 'sw2e_xl_test_all_six = true\n'+text
    (package/config).write_text(text)
    for name in ('test-manifest.json', 'build-manifest.json'):
        path = package/name
        if not path.exists():
            continue
        manifest = json.loads(path.read_text(encoding='utf-8'))
        for entry in manifest.get('files', []):
            if entry['path'] == f'runtime/{EXE}':
                entry.update(bytes=target.stat().st_size, sha256=new_hash)
        manifest['test_only_roster_override'] = dict(enabled=True, officers=[92, 93],
            flag=FLAG, regular_unlock_checks_unchanged=True,
            test_native_availability_override=True)
        manifest['source_executable_sha256'] = new_hash
        manifest['game_launched'] = False
        path.write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8')
    with (package/'README.txt').open('a', encoding='utf-8') as f:
        f.write('\n16 December: Level 20 test launcher now includes Kojiro and Katsuie\n'
                'in Select Officer with an explicit test-only roster override.\n'
                'Test native availability now also admits both officers. The test\n'
                'config enables the override independently of the launcher.\n'
                'Profiles and regular-build unlock behavior are unchanged.\n'
                'Native selection regression passed; live menu check pending.\n')
    assert saves(package) == before_saves
    assert dict(executable=sha(normal/'runtime'/EXE), saves=saves(normal),
                launcher=sha(ROOT/'Play-Empires.cmd')) == normal_before
    report = dict(executable_sha256=new_hash, previous_sha256=PREVIOUS,
        test_saves_unchanged=True, normal_package_unchanged=True,
        flag=FLAG, backup=str(backup), game_launched=False)
    (CAPTURE/'install-report.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    install()
