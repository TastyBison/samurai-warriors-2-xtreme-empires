"""Install verified stance resources into both XL packages; preserve saves."""
import hashlib,json,shutil,struct
from pathlib import Path
from install_xl_coverage import ROOT,EXE,stopped
from install_musou_voice_step import saves
OUT=ROOT/'empires-rex10/captures/2026-12-14/gracia-stance-audit'
PACKAGES=('empires-xl','empires-xl-level20-test')
PREVIOUS='aa0abeacc875e4e9446d014efae19c0a7bfc713fc25ef1952040789581cf7156'

def digest(p,limit=None):
 h=hashlib.sha256()
 with p.open('rb') as f:
  while limit is None or limit:
   b=f.read(8*1024**2 if limit is None else min(limit,8*1024**2))
   if not b:break
   h.update(b)
   if limit is not None:limit-=len(b)
 assert limit in (None,0)
 return h.hexdigest()

def install():
 stopped();stage=json.loads((OUT/'effect-stage.json').read_text());backup=OUT/'packages-before'
 assert not backup.exists(), 'Existing rollback preserved.'
 exe=ROOT/'empires-rex10/out/build/win-amd64-release'/EXE
 packages=[ROOT/name for name in PACKAGES]
 for package in packages:
  assert digest(package/'runtime'/EXE)==PREVIOUS
  assert digest(package/'game_files/data/LINKDATA_BNS.IDX')==stage['base_index_sha256']
  assert (package/'game_files/data/LINKDATA_BNS.LNK').stat().st_size==stage['base_lnk_bytes']
 before={p.name:saves(p) for p in packages};prefixes={p.name:digest(p/'game_files/data/LINKDATA_BNS.LNK') for p in packages}
 backup.mkdir(parents=True)
 for package in packages:
  for relative in (Path('runtime')/EXE,Path('game_files/data/LINKDATA_BNS.IDX'),Path('build-manifest.json'),Path('test-manifest.json'),Path('README.txt')):
   source=package/relative
   if source.is_file():
    target=backup/package.name/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
 stopped();installed=[]
 for package in packages:
  lnk=package/'game_files/data/LINKDATA_BNS.LNK'
  with lnk.open('ab') as f,(OUT/'effect-append.bin').open('rb') as source:shutil.copyfileobj(source,f)
  assert lnk.stat().st_size==stage['base_lnk_bytes']+stage['added_bytes']
  assert digest(lnk,stage['base_lnk_bytes'])==prefixes[package.name]
  for source,relative in [(OUT/'effect-index.bin',Path('game_files/data/LINKDATA_BNS.IDX')),(exe,Path('runtime')/EXE)]:
   target=package/relative;tmp=target.with_suffix(target.suffix+'.stance-tmp');shutil.copy2(source,tmp);assert digest(source)==digest(tmp);tmp.replace(target)
  records=[]
  for relative in (Path('runtime')/EXE,Path('game_files/data/LINKDATA_BNS.IDX'),Path('game_files/data/LINKDATA_BNS.LNK')):
   target=package/relative;records.append(dict(path=relative.as_posix(),bytes=target.stat().st_size,sha256=digest(target)))
  for name in ('build-manifest.json','test-manifest.json'):
   path=package/name
   if not path.exists():continue
   manifest=json.loads(path.read_text(encoding='utf-8'));files={r['path']:r for r in manifest['files']};files.update({r['path']:r for r in records});manifest['files']=list(files.values())
   manifest['source_executable_sha256']=digest(exe)
   manifest['stance_update']='2026-12-14: XL six-character sound/cost audit; Gracia symbols, shield, damage buff'
   manifest['audio_live_checks_pending']=['Musou beam sound','matched battle-message recordings']
   manifest['game_launched']=False;path.write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
  with (package/'README.txt').open('a',encoding='utf-8') as f:
   f.write('\nGracia stance update,14 December: original XL entry symbols/shield;\n'
           'third Y1800-tick buff;40 Musou per X/Y press including follow-ups.\n'
           'XL113..119 sound codes enabled for all six styles. Kojiro/Katsuie\n'
           '70-point special costs and Motochika70/40 match XL. Saves preserved.\n'
           'Beam sound and matched announcement speech need live confirmation;\n'
           'only a few capped playback log rows are enabled, no frame tracing.\n')
  assert saves(package)==before[package.name]
  installed.append(dict(package=package.name,files=records,saves_unchanged=True))
 report=dict(installed=installed,source_executable_sha256=digest(exe),backup=str(backup),
             rollback_lnk_bytes=stage['base_lnk_bytes'],archive_prefixes_unchanged=prefixes,
             saves_before=before,game_launched=False,pending_live=['beam sound','matched announcements'])
 (OUT/'install-report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({k:v for k,v in report.items() if k!='saves_before'},indent=2))
if __name__=='__main__':install()
