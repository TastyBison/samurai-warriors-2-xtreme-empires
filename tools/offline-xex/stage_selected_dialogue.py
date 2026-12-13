"""Append private spoken-line descriptors; preserve every original audio byte."""
from pathlib import Path
import json,struct,hashlib,shutil,sys
from xl_roster_inventory import ROOT
from inspect_ui_archive import lzp2
SOURCE=ROOT/'Voice Line Mapping/Installed dialogue'
def stage(target=ROOT/'empires-gracia-test'):
 assert target.resolve().is_relative_to(ROOT.resolve())
 assert not (target/'yoshimoto-dialogue-install.json').exists(), 'This build has appended Yoshimoto dialogue; rebuild all four tables together instead of restaging three.'
 data=target/'game_files/data';mods=target/'runtime/mods/xl-roster';mods.mkdir(parents=True,exist_ok=True)
 plan=json.loads((SOURCE/'dialogue-plan.json').read_text());index_path=data/'LINKDATA_BNS.IDX';index=bytearray(index_path.read_bytes());lnk=data/'LINKDATA_BNS.LNK';voices=data/'LINK_VODAT.BDX'
 journal=target/'dialogue-install.json'
 if journal.exists():
  previous=json.loads(journal.read_text())
  # A full Gracia restage resets the LNK/index but leaves the voice file intact.
  # Remove only a hash-verified append that still occupies the exact tail.
  if previous.get('voice_tail_sha256') and voices.stat().st_size==previous['installed_voice_bytes']:
   with voices.open('rb') as f:f.seek(previous['base_voice_bytes']);tail=f.read()
   if hashlib.sha256(tail).hexdigest()==previous['voice_tail_sha256']:
    with voices.open('r+b') as f:f.truncate(previous['base_voice_bytes'])
  # A rerun replaces only our own last append, provided the index is still ours.
  if index_path.read_bytes()==Path(previous['installed_index']).read_bytes():
   index=bytearray(Path(previous['backup_index']).read_bytes())
   with lnk.open('r+b') as f:f.truncate(previous['base_lnk_bytes'])
   with voices.open('r+b') as f:f.truncate(previous['base_voice_bytes'])
 backup=ROOT/'empires-rex10/captures/2026-12-06/dialogue';backup.mkdir(parents=True,exist_ok=True)
 tag=target.name;backup_index=backup/f'{tag}-before-{hashlib.sha256(index).hexdigest()[:12]}.idx';installed_index=backup/f'{tag}-installed.idx'
 if not backup_index.exists():backup_index.write_bytes(index)
 sector,_,size,flags=struct.unpack_from('>4I',index,16+1576*16);assert flags==0
 with lnk.open('rb') as f:f.seek(sector*2048);descriptor=bytearray(lzp2(f.read(size)))
 count,bank=struct.unpack_from('>II',descriptor);assert count==7793 and bank==63 and len(descriptor)==8+count*20
 base_lnk_bytes=lnk.stat().st_size;base_voice_bytes=voices.stat().st_size;assert base_voice_bytes%2048==0
 before=bytes(descriptor);rows=[]
 with voices.open('ab') as f:
  for i,clip in enumerate(plan['clips']):
   audio=(SOURCE/'Audio'/clip['file']).read_bytes();assert hashlib.sha256(audio).hexdigest()==clip['sha256'];assert audio[:4]==b'RIFF'
   offset=f.tell();assert offset%2048==0;blocks=(len(audio)+2047)//2048
   f.write(audio);f.write(bytes(blocks*2048-len(audio)))
   row=(count+i,offset//2048,blocks,len(audio),48000);descriptor+=struct.pack('>5I',*row);rows.append(row)
 assert descriptor[4:len(before)]==before[4:]
 struct.pack_into('>I',descriptor,0,count+len(rows))
 with lnk.open('ab') as f:
  offset=f.tell();assert offset%2048==0;f.write(descriptor);blocks=(len(descriptor)+2047)//2048;f.write(bytes(blocks*2048-len(descriptor)))
 struct.pack_into('>4I',index,16+1576*16,offset//2048,blocks,len(descriptor),0)
 struct.pack_into('>I',index,8,lnk.stat().st_size//2048);index_path.write_bytes(index);installed_index.write_bytes(index)
 shutil.copy2(SOURCE/'dialogue.bin',mods/'dialogue.bin')
 shutil.copy2(SOURCE/'native-comment-slots.bin',mods/'native-comment-slots.bin')
 (mods/'dialogue-voices.bin').write_bytes(b'XLDV'+struct.pack('>III',1,plan['cue_start'],len(rows)))
 report=dict(target=str(target),base_lnk_bytes=base_lnk_bytes,base_voice_bytes=base_voice_bytes,backup_index=str(backup_index),installed_index=str(installed_index),descriptor_count=count+len(rows),voice_count=len(rows),first_cue=plan['cue_start'],rows=rows,game_launched=False)
 report['installed_voice_bytes']=voices.stat().st_size
 with voices.open('rb') as f:f.seek(base_voice_bytes);report['voice_tail_sha256']=hashlib.sha256(f.read()).hexdigest()
 journal.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='rows'}));return report
if __name__=='__main__':stage()
