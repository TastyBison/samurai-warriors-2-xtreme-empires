"""Create a separate six-character XL combat test; never launch a game.

Uses the native profile/snapshot layouts verified by make_toshiie_max_save.py.
Additional characters retain their separate default-record/sidecar format.
"""
from pathlib import Path
import hashlib, json, shutil, struct, subprocess
from xl_roster_inventory import Archive

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'empires-xl'
TARGET=ROOT/'empires-xl-level20-test'
STAGE=ROOT/'empires-xl-level20-staging'
REL=Path('B13EBABEBABEBABE/4B4F07D6/00000001/SW2EMPIRES/SW2Empires.dat')
SNAPSHOT=38060
CAPTURE=ROOT/'empires-rex10/captures/2026-12-14/level20-test'
RANKS=bytes(0x80|(4 if i in (9,19,37) else 1 if i==39 else 3) for i in range(40))

def sha(path):
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(4*1024*1024),b''):digest.update(block)
    return digest.hexdigest()

def stopped():
    result=subprocess.run(['powershell','-NoProfile','-Command',
        'if(Get-Process samurai_warriors_2_empires -ErrorAction SilentlyContinue){exit 2}'])
    assert result.returncode==0,'Close Empires before copying progression.'

def key(native):
    value=14695981039346656037
    for byte in native:value=((value^byte)*1099511628211)&0xffffffffffffffff
    return f'{value:016x}'

def ceilings(record):
    return struct.unpack_from('>H',record,2)[0],struct.unpack_from('>H',record,6)[0],bytes(record[i] for i in (23,25,27,29,31,33))

def max_record(record):
    result=bytearray(record)
    life,musou,stats=ceilings(record)
    struct.pack_into('>HHH',result,74,10000,life,musou)
    result[84]=19;result[89:95]=stats;result[95:135]=RANKS
    struct.pack_into('>I',result,152,95000)
    assert result[80:84]==record[80:84] and result[148:152]==record[148:152]
    assert result[84]==19 and result[95:135]==RANKS
    return bytes(result)

def create():
    stopped()
    assert not TARGET.exists() and not STAGE.exists(),'Refusing to overwrite an existing test.'
    launcher_path=ROOT/'Play Empires - XL Level 20 Test.cmd'
    assert not launcher_path.exists()
    archive=Archive('empires');politics=archive.get(352)
    exp=struct.unpack_from('>I',archive.rdata,0x8202A1A8-archive.rbase+19*4)[0]
    assert exp==95000
    names={221:'Toshiie Maeda',169:'Motochika Chosokabe',104:'Kojiro Sasaki',105:'Katsuie Shibata'}
    characters=[]
    for unit,name in names.items():
        matches=[i for i in range(415) if struct.unpack_from('>H',politics,3500+i*156)[0]==unit]
        assert len(matches)==1
        officer=matches[0];static=politics[3500+officer*156:3500+(officer+1)*156]
        life,musou,stats=ceilings(static)
        characters.append(dict(name=name,officer=officer,unit=unit,life=life,musou=musou,stats=list(stats)))
    original=(SOURCE/'userdata'/REL).read_bytes();assert len(original)==618496
    patched=bytearray(original);allowed=set()
    def put(at,data):
        patched[at:at+len(data)]=data;allowed.update(range(at,at+len(data)))
    for c in characters:
        officer=c['officer'];profile=18136+804+officer*72
        put(profile,struct.pack('>I',exp));put(profile+6,struct.pack('>HH',c['life'],c['musou']))
        put(profile+10,bytes(c['stats']));put(profile+18,RANKS)
        at=18136+6+officer//8;put(at,bytes([patched[at]|(1<<(officer%8))]))
        for slot in range(3):
            at=502208+slot*SNAPSHOT+200+officer*84
            put(at+2,struct.pack('>HHH',10000,c['life'],c['musou']))
            put(at+12,b'\x13');put(at+17,bytes(c['stats']));put(at+23,RANKS);put(at+80,struct.pack('>I',exp))
    changed={i for i,(a,b) in enumerate(zip(original,patched)) if a!=b}
    assert changed and changed<=allowed
    for c in characters:
        officer=c['officer'];at=18136+804+officer*72
        assert struct.unpack_from('>I',patched,at)[0]==95000 and patched[at+18:at+58]==RANKS
        assert patched[18136+6+officer//8]&(1<<(officer%8))
        for slot in range(3):
            at=502208+slot*SNAPSHOT+200+officer*84
            assert patched[at+12]==19 and patched[at+23:at+63]==RANKS
    files=[]
    for section in ('runtime','game_files','userdata'):
        for source in sorted((SOURCE/section).rglob('*')):
            if not source.is_file() or source.suffix.lower()=='.log':continue
            assert not source.is_symlink()
            files.append((source,source.relative_to(SOURCE),sha(source)))
    total=sum(p.stat().st_size for p,_,_ in files)
    assert shutil.disk_usage(ROOT).free>total+2*1024**3
    print(f'Copying {len(files)} files ({total:,} bytes) into the separate test...',flush=True)
    STAGE.mkdir()
    for source,relative,digest in files:
        target=STAGE/relative;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(source,target);assert sha(target)==digest
    (STAGE/'original-save.dat').write_bytes(original)
    (STAGE/'userdata'/REL).write_bytes(patched)
    for name,officer,unit in [('gracia',416,595),('yoshimoto',417,596)]:
        relative=Path(f'runtime/mods/{name}/default-officer.bin')
        data=(STAGE/relative).read_bytes();assert data[:8]==b'XGOD\0\0\0\1' and len(data)==164
        default=data[8:];assert struct.unpack_from('>H',default)[0]==unit
        trained=max_record(default);(STAGE/relative).write_bytes(data[:8]+trained)
        life,musou,stats=ceilings(default)
        characters.append(dict(name=name.title(),officer=officer,unit=unit,life=life,musou=musou,stats=list(stats)))
        folder=STAGE/f'runtime/mods/{name}/campaign-slots';folder.mkdir(parents=True,exist_ok=True)
        for slot in range(3):
            start=502208+slot*SNAPSHOT
            before=original[start:start+SNAPSHOT];after=bytes(patched[start:start+SNAPSHOT])
            old=SOURCE/f'runtime/mods/{name}/campaign-slots/{key(before)}.bin'
            record=default
            if old.exists():
                old_data=old.read_bytes()
                assert len(old_data)==8+SNAPSHOT+156 and old_data[:8]==b'XGS1\0\0\0\1'
                assert old_data[8:8+SNAPSHOT]==before
                record=old_data[-156:]
            payload=b'XGS1\0\0\0\1'+after+max_record(record)
            target=folder/f'{key(after)}.bin';target.write_bytes(payload)
            check=target.read_bytes()
            assert check[8:8+SNAPSHOT]==after and check[-156+84]==19
            assert check[-156+95:-156+135]==RANKS
    mod=STAGE/'runtime/mods/xl-roster';items=(mod/'weapon-items.bin').read_bytes()
    assert items[:4]==b'XLWI' and items[7]==24
    progress_path=mod/'weapon-progress.bin';progress=progress_path.read_bytes() if progress_path.exists() else b''
    out=bytearray(b'XLWP\0\0\0\1')
    for i in range(24):
        row=bytearray(items[8+i*96+12:8+i*96+32])
        if progress[:8]==out[:8] and len(progress)>=8+(i+1)*20:row[:]=progress[8+i*20:8+(i+1)*20]
        row[0]=160+i
        assert row[18]==2*(i%4+1)
        out+=row
    progress_path.write_bytes(out)
    config=STAGE/'runtime/samurai_warriors_2_empires.toml'
    config.write_text(config.read_text(encoding='utf-8').replace('empires-xl','empires-xl-level20-test'),encoding='utf-8')
    launcher=(ROOT/'Play Empires - XL.cmd').read_text().replace('empires-xl','empires-xl-level20-test')
    stopped()
    assert all(sha(source)==digest for source,_,digest in files),'Source changed while copying.'
    final_files=[]
    for section in ('runtime','game_files','userdata'):
        for path in sorted((STAGE/section).rglob('*')):
            if path.is_file():final_files.append(dict(path=path.relative_to(STAGE).as_posix(),bytes=path.stat().st_size,sha256=sha(path)))
    report=dict(build='XL Level 20 Combat Test',date='2026-12-14',characters=characters,
                displayed_level=20,exp=95000,all_officer_skills_max=True,weapon_tiers_unlocked=[1,2,3,4],
                source_save_sha256=hashlib.sha256(original).hexdigest(),patched_save_sha256=hashlib.sha256(patched).hexdigest(),
                changed_native_save_bytes=len(changed),source_unchanged=True,game_launched=False,
                executable_sha256=sha(STAGE/'runtime/samurai_warriors_2_empires.exe'),files=final_files)
    (STAGE/'test-manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    (STAGE/'README.txt').write_text(
        'XL LEVEL 20 COMBAT TEST\nRun ../Play Empires - XL Level 20 Test.cmd.\n'
        'Use Free Mode to choose Toshiie, Motochika, Gracia, Yoshimoto, Kojiro or Katsuie.\n'
        'All six are unlocked at level20, with complete attack growth and maximum\n'
        'officer skills, including Musou capacity/power. All four weapon tiers are\n'
        'available in Equipment. Charge the Musou gauge fully before testing\n'
        'three-bar effects. True Musou still uses the normal low-life trigger.\n'
        'The four stock-slot profiles and three campaign snapshots are trained;\n'
        'Gracia/Yoshimoto defaults and matching campaign sidecars are trained too.\n'
        'This uses separate copied game data, runtime mods, progression and saves.\n'
        'The normal Play Empires build and saves are unchanged. Original native\n'
        'save backup: original-save.dat. No game was launched during preparation.\n',encoding='utf-8')
    STAGE.rename(TARGET)
    launcher_path.write_text(launcher)
    CAPTURE.mkdir(parents=True,exist_ok=True)
    (CAPTURE/'creation-report.json').write_text(json.dumps({k:v for k,v in report.items() if k!='files'},indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='files'},indent=2))

if __name__=='__main__':create()
