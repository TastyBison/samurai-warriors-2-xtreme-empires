"""Create an independent SW4 research fork; never overwrite an existing fork."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[2]


def digest(path):
    return hashlib.file_digest(path.open('rb'), 'sha256').hexdigest()


def main():
    source = ROOT / 'empires-rex10'
    target = ROOT / 'empires-sw4-ujiyasu'
    data = ROOT / 'empires-sw4-ujiyasu-data'
    if (target / 'EXPERIMENT.json').exists():
        raise SystemExit('Experiment already exists; refusing to overwrite it.')
    baseline = source / 'gpu-xl-roster/samurai_warriors_2_empires.exe'
    before = digest(baseline)
    target.mkdir(exist_ok=True)
    for name in ['src', 'generated']:
        shutil.copytree(source / name, target / name, dirs_exist_ok=True)
    for name in ['CMakeLists.txt', 'CMakePresets.json',
                 'samurai_warriors_2_empires_manifest.toml']:
        shutil.copy2(source / name, target / name)
    shutil.copytree(source / 'gpu-xl-roster', target / 'runtime',
                    ignore=shutil.ignore_patterns('heap-defeat-diagnostic.txt'), dirs_exist_ok=True)
    shutil.copytree(source / 'xl-roster-userdata', target / 'userdata',
                    ignore=shutil.ignore_patterns('cache'), dirs_exist_ok=True)
    shutil.copytree(ROOT / 'empires-xl-test-data', data, dirs_exist_ok=True)
    report = {
        'purpose': 'SW4 DX Ujiyasu Hojo import experiment',
        'status': 'Isolated baseline only; SW4 assets not installed yet',
        'baseline_executable': str(baseline),
        'baseline_sha256': before,
        'source': str(target), 'runtime': str(target / 'runtime'),
        'game_data': str(data), 'saves': str(target / 'userdata'),
        'source_game': r'D:\SteamLibrary\steamapps\common\SAMURAI WARRIORS 4 DX',
        'copy_method': 'Independent file copies, no hard links or junctions',
    }
    assert digest(baseline) == before
    (target / 'EXPERIMENT.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
