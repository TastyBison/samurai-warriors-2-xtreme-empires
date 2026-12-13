"""Promote the owner's current XL build into an independent regular-play copy.

Never launches the game, edits save contents, or links mutable files to tests.
Only changes the normal launcher after the complete copied package verifies.
"""
from pathlib import Path
import hashlib,json,shutil,subprocess,time,configparser

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'empires-gracia-test'
TARGET=ROOT/'empires-xl'
STAGE=ROOT/'empires-xl-packaging'
CAPTURE=ROOT/'empires-rex10/captures/2026-12-13/xl-release'
EXE='samurai_warriors_2_empires.exe'

def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(4*1024*1024),b''):h.update(block)
 return h.hexdigest()

def stopped():
 r=subprocess.run(['powershell','-NoProfile','-Command',
  'if(Get-Process samurai_warriors_2_empires -ErrorAction SilentlyContinue){exit 2}'],capture_output=True)
 assert r.returncode==0,'Close Empires before packaging its mutable saves and progression.'

def package():
 stopped()
 assert not TARGET.exists() and not STAGE.exists(),'Release/staging already exists; refusing to overwrite.'
 assert not (ROOT/'Play Empires - Previous Build.cmd').exists()
 expected=json.loads((ROOT/'empires-rex10/captures/2026-12-13/extended-scenes/install-report.json').read_text(encoding='utf-8-sig'))
 assert sha(SOURCE/'runtime'/EXE)==expected['installed_sha256'].lower()
 assert (SOURCE/'runtime/mods/xl-roster/body-descriptors.bin').stat().st_size==70*16
 assert (SOURCE/'runtime/mods/xl-roster/motion-descriptors.bin').stat().st_size==116*12
 files=[]
 for section in ['runtime','game_files','userdata']:
  for p in sorted((SOURCE/section).rglob('*')):
   if not p.is_file() or p.suffix.lower()=='.log' or p.suffix.lower()=='.toml' and section=='runtime':continue
   rel=p.relative_to(SOURCE)
   assert not p.is_symlink() and not any(t in str(rel).lower() for t in ['ujiyasu','sw4-'])
   files.append((p,rel))
 total=sum(p.stat().st_size for p,_ in files)
 assert shutil.disk_usage(ROOT).free>total+2*1024**3,'Insufficient room for independent package.'
 CAPTURE.mkdir(parents=True,exist_ok=True)
 shutil.copy2(ROOT/'Play-Empires.cmd',CAPTURE/'Play-Empires.before.cmd')
 rows=[];copied=0;last=time.monotonic()
 for source,rel in files:
  dest=STAGE/rel;dest.parent.mkdir(parents=True,exist_ok=True)
  shutil.copy2(source,dest)
  a,b=sha(source),sha(dest);assert a==b,rel
  rows.append(dict(path=rel.as_posix(),bytes=source.stat().st_size,sha256=a))
  copied+=source.stat().st_size
  if time.monotonic()-last>10:print(f'Copied and verified {copied/1024**3:.2f}/{total/1024**3:.2f} GiB',flush=True);last=time.monotonic()
 config=f'''# Empires XL regular-play build. Separate files and saves from test builds.
user_data_root = "{(TARGET/'userdata').as_posix()}"
game_data_root = "{(TARGET/'game_files').as_posix()}"
sw2e_xl_target_hp_colours = true
sw2e_xl_roster = true
sw2e_xl_projectiles = true
sw2e_xl_extended = true
sw2e_gracia_slot = true
sw2e_yoshimoto_slot = true
sw2e_all_new_officer_weapons = true
sw2e_heap_failure_snapshot = false
sw2e_heap_trace_continuous = false
sw2e_log_battle_stats = false
sw2e_xl_asset_probe = false
sw2e_auto_boot_input = false
sw2e_auto_probe_input = false

[log.levels]
core = "warn"
gpu = "warn"
'''
 (STAGE/'runtime/samurai_warriors_2_empires.toml').write_text(config,encoding='utf-8')
 parsed=configparser.ConfigParser();parsed.read_string('[build]\n'+config)
 assert parsed.getboolean('build','sw2e_gracia_slot') and parsed.getboolean('build','sw2e_yoshimoto_slot')
 assert not any(parsed.getboolean('build',k) for k in ['sw2e_heap_failure_snapshot','sw2e_heap_trace_continuous','sw2e_log_battle_stats','sw2e_xl_asset_probe','sw2e_auto_boot_input','sw2e_auto_probe_input'])
 manifest=dict(build='Empires XL',date='2026-12-13',characters=['Toshiie Maeda','Motochika Chosokabe','Gracia','Yoshimoto Imagawa','Kojiro Sasaki','Katsuie Shibata'],
  source_executable_sha256=sha(SOURCE/'runtime'/EXE),source_user_data=str(SOURCE/'userdata'),
  independent_game_files=True,independent_runtime_mods=True,independent_copied_saves=True,
  ujiyasu_included=False,diagnostic_modes_enabled=False,game_launched=False,files=rows)
 (STAGE/'build-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
 (STAGE/'README.txt').write_text('''Empires XL — current regular-play build, 13 December 2026

Start with Play-Empires.cmd / the existing Play Empires shortcut, or
Play Empires - XL.cmd in the main folder.

Includes all six XL characters: Toshiie, Motochika, Gracia, Yoshimoto,
Kojiro and Katsuie, with their current models, movesets, weapons,
portraits, dialogue and Musou support. Gracia/Yoshimoto have additional
officer slots, start unlocked, and support the current campaign/cutscene fixes.
All six are generals only. Ujiyasu is excluded and stays in his own build.

This folder has independent game files, runtime mods/progression and saves.
Initial saves were copied without modification from the XL Characters Test;
they matched the previous normal build's save when this package was made.
Subsequent progress here is separate. Shader caches and achievements copied too.
Diagnostic modes and automated game input are disabled.

The previous normal build is available through
Play Empires - Previous Build.cmd; its original files and saves are preserved.
Test launchers continue to use their separate folders.

Known verification limits: the latest additional inline rally cutscenes have
offline checks but still need in-game confirmation. The historical narrow-defeat
crash has not been confirmed resolved. This package is not a claim of crash-free
campaign completion. No game was launched during packaging.
''',encoding='utf-8')
 stopped()
 STAGE.rename(TARGET)
 launcher=r'''@echo off
setlocal
set "ROOT=%~dp0"
set "BUILD=%ROOT%empires-xl"
powershell -NoProfile -Command "if(Get-Process samurai_warriors_2_empires -ErrorAction SilentlyContinue){Write-Host 'Close the running Empires game before starting another build.';exit 1}"
if errorlevel 1 (
  pause
  exit /b 1
)
if not exist "%BUILD%\runtime\samurai_warriors_2_empires.exe" (
  echo Empires XL is missing from empires-xl\runtime.
  pause
  exit /b 1
)
if not exist "%BUILD%\game_files\default.xex" (
  echo Empires XL game files are missing.
  pause
  exit /b 1
)
pushd "%BUILD%\runtime"
start "" "%BUILD%\runtime\samurai_warriors_2_empires.exe" --gpu_plugin=xenos --input_backend=xinput --render_target_path_d3d12=rtv --mnk_mode --no-fullscreen --sw2e_xl_target_hp_colours=true --sw2e_all_new_officer_weapons=true --sw2e_xl_roster=true --sw2e_xl_projectiles=true --sw2e_xl_extended=true --sw2e_gracia_slot=true --sw2e_yoshimoto_slot=true --sw2e_heap_failure_snapshot=false --sw2e_heap_trace_continuous=false --sw2e_log_battle_stats=false --sw2e_xl_asset_probe=false --sw2e_auto_boot_input=false --sw2e_auto_probe_input=false "--game_data_root=%BUILD%\game_files" "--user_data_root=%BUILD%\userdata" "--log_file=%BUILD%\runtime.log" %*
set "RESULT=%ERRORLEVEL%"
popd
exit /b %RESULT%
'''
 (ROOT/'Play Empires - XL.cmd').write_text(launcher,encoding='ascii')
 shutil.copy2(CAPTURE/'Play-Empires.before.cmd',ROOT/'Play Empires - Previous Build.cmd')
 (ROOT/'Play-Empires.cmd').write_text('@echo off\ncall "%~dp0Play Empires - XL.cmd" %*\nexit /b %ERRORLEVEL%\n',encoding='ascii')
 report=dict(path=str(TARGET),executable_sha256=manifest['source_executable_sha256'],copied_files=len(rows),verified_bytes=total,main_launcher_promoted=True,
  previous_launcher=str(ROOT/'Play Empires - Previous Build.cmd'),source_saves_unchanged=True,game_launched=False)
 (CAPTURE/'install-report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(report),flush=True)

if __name__=='__main__':package()
