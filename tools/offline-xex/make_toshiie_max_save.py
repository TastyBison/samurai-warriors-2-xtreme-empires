"""Create an isolated, offline max-Toshiie test from the current Gracia build.

Native evidence: 821A7438/821A5FE0 (profile), 821AAFC8/8217DA98
(campaign snapshots), 821621F8 (EXP), 82177490 (skill rank limits).
Never modifies the source build or launches the game.
"""
from pathlib import Path
import hashlib
import json
import shutil
import struct
from xl_roster_inventory import Archive

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'empires-gracia-test'
TARGET = ROOT / 'empires-toshiie-max-test'
REL = Path('B13EBABEBABEBABE/4B4F07D6/00000001/SW2EMPIRES/SW2Empires.dat')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    assert not TARGET.exists(), 'Refusing to replace an existing test or save.'
    original = (SOURCE / 'userdata' / REL).read_bytes()
    assert len(original) == 618496
    archive = Archive('empires')
    politics = archive.get(352)
    officer = 209
    static = politics[3500 + officer * 156:3500 + officer * 156 + 72]
    assert struct.unpack_from('>H', static)[0] == 221
    # These are the character's normal growth ceilings, not arbitrary oversized stats.
    life, musou = struct.unpack_from('>H', static, 2)[0], struct.unpack_from('>H', static, 6)[0]
    stats = bytes(static[i] for i in (23, 25, 27, 29, 31, 33))
    exp = struct.unpack_from('>I', archive.rdata, 0x8202A1A8 - archive.rbase + 19 * 4)[0]
    assert exp == 95000
    # 0..39 are officer skills. 40..52 are weapon attributes and stay intact.
    ranks = bytes(0x80 | (4 if i in (9, 19, 37) else 1 if i == 39 else 3) for i in range(40))
    patched = bytearray(original)
    allowed = set()

    def put(at, value):
        patched[at:at + len(value)] = value
        allowed.update(range(at, at + len(value)))

    profile = 18136 + 804 + officer * 72
    put(profile, struct.pack('>I', exp))
    put(profile + 6, struct.pack('>HH', life, musou))
    put(profile + 10, stats)
    put(profile + 18, ranks)
    snapshots = []
    for slot in range(3):
        at = 502208 + slot * 38060 + 200 + officer * 84
        put(at + 2, struct.pack('>H', 10000))
        put(at + 4, struct.pack('>HH', life, musou))
        put(at + 12, bytes([19]))
        put(at + 17, stats)
        put(at + 23, ranks)
        put(at + 80, struct.pack('>I', exp))
        snapshots.append(at)
    changed = [i for i, (a, b) in enumerate(zip(original, patched)) if a != b]
    assert changed and set(changed) <= allowed
    # Re-read both serialized layouts independently before installing.
    assert struct.unpack_from('>I', patched, profile)[0] == 95000
    assert patched[profile + 18:profile + 58] == ranks
    for at in snapshots:
        assert patched[at + 12] == 19
        assert struct.unpack_from('>H', patched, at + 2)[0] == 10000
        assert patched[at + 23:at + 63] == ranks
        assert struct.unpack_from('>I', patched, at + 80)[0] == 95000
    print('Copying private runtime and game assets...', flush=True)
    TARGET.mkdir()
    shutil.copytree(SOURCE / 'runtime', TARGET / 'runtime')
    shutil.copytree(SOURCE / 'game_files', TARGET / 'game_files')
    shutil.copytree(SOURCE / 'userdata', TARGET / 'userdata', ignore=shutil.ignore_patterns('runtime.log'))
    (TARGET / 'original-save.dat').write_bytes(original)
    (TARGET / 'userdata' / REL).write_bytes(patched)
    # Private inventory: preserve other characters' progress, unlock Toshiie's four tiers.
    mod = TARGET / 'runtime/mods/xl-roster'
    items = (mod / 'weapon-items.bin').read_bytes()
    assert items[:4] == b'XLWI'
    count = items[7]
    progress_path = mod / 'weapon-progress.bin'
    old_progress = progress_path.read_bytes() if progress_path.exists() else b''
    progress = bytearray(b'XLWP\0\0\0\1')
    for i in range(count):
        row = bytearray(items[8 + i * 96 + 12:8 + i * 96 + 32])
        if i % 4:
            row[0] = 127
        if old_progress[:8] == progress[:8] and len(old_progress) >= 8 + (i + 1) * 20:
            row[:] = old_progress[8 + i * 20:8 + (i + 1) * 20]
        if i < 4:
            row[0] = 160 + i
        assert row[0] in (127, 160 + i) and row[18] == 2 * (i % 4 + 1)
        progress.extend(row)
    progress_path.write_bytes(progress)
    config = TARGET / 'runtime/samurai_warriors_2_empires.toml'
    config.write_text(config.read_text().replace('empires-gracia-test', 'empires-toshiie-max-test'))
    launcher = (ROOT / 'Play Empires - Gracia Test.cmd').read_text()
    launcher = launcher.replace('empires-gracia-test', 'empires-toshiie-max-test').replace('Gracia test', 'maxed Toshiie test').replace('runtime-gracia.log', 'runtime-toshiie-max.log')
    (ROOT / 'Play Empires - Max Toshiie Test.cmd').write_text(launcher)
    assert (SOURCE / 'userdata' / REL).read_bytes() == original
    assert (TARGET / 'userdata' / REL).read_bytes() == patched
    report = dict(officer=officer, unitbase=221, displayed_level=20, exp=exp,
                  life=life, musou=musou, raw_stats=list(stats), officer_skill_ranks=[x & 127 for x in ranks],
                  weapon_tiers_unlocked=[1, 2, 3, 4], profile_offset=profile,
                  snapshot_offsets=snapshots, changed_save_bytes=len(changed),
                  source_save_sha256=sha(original), patched_save_sha256=sha(patched),
                  executable_sha256=sha((TARGET / 'runtime/samurai_warriors_2_empires.exe').read_bytes()),
                  source_unchanged=True, game_launched=False)
    (TARGET / 'save-manifest.json').write_text(json.dumps(report, indent=2))
    (TARGET / 'README.txt').write_text(
        'MAX TOSHIIE TEST\nRun ../Play Empires - Max Toshiie Test.cmd.\n'
        'Use Free Mode and select Toshiie Maeda. His global progression and all three copied campaign snapshots are maxed.\n'
        'Level 20, normal character stat ceilings, all officer skills enabled at maximum rank, all four weapon tiers available.\n'
        'Weapon attributes and other officers are preserved. Select the fourth weapon in Equipment if desired.\n'
        'This build, its game assets, runtime mods and saves are separate copies.\n'
        'original-save.dat is the unedited source-save backup. No in-game verification has been performed.\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
