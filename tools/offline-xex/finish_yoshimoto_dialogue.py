"""Finish Yoshimoto's subtitle coverage; unmatched recordings remain silent.

Preserves all existing recorded crossover lines and user selections, every other
character's serialized strings, combat audio, executables and saves.
"""
import hashlib,json,struct
from pathlib import Path
from xl_roster_inventory import ROOT

SILENT_ENEMY_LINES={
    11:"Do try to give me a worthy performance!",
    12:"Do not mistake refinement for weakness!",
    13:"Come now! Surely you can manage a little game?",
}


def finish():
    target=ROOT/'empires-gracia-test';mods=target/'runtime/mods/xl-roster'
    journal_path=target/'yoshimoto-dialogue-install.json'
    journal=json.loads(journal_path.read_text())
    asset=mods/'dialogue.bin';before=asset.read_bytes()
    assert struct.unpack_from('>III',before,4)==(1,4,92)
    def unpack(blob):
        return [blob[p:blob.index(0,p)+1] for p in struct.unpack_from('>368I',blob,16)]
    original=unpack(before);strings=list(original)
    old_rows=json.loads(json.dumps(journal['rows']))
    assert len(old_rows)==92 and [r['slot'] for r in old_rows]==list(range(92))
    for slot,text in SILENT_ENEMY_LINES.items():
        row=journal['rows'][slot]
        if row['voice']<0 and not row['text']:
            row.update(text=text,voice=-1,origin='Custom Yoshimoto subtitle; silent until a matching recording is selected')
    for row in journal['rows']:
        text=row['text'];voice=row['voice']
        assert len(text.encode('cp1252'))<256 and '@' not in text
        if voice>=0:
            assert any(c['cue']==voice and c['label']==row['xl_label'] for c in journal['clips'])
        else:
            assert voice==-1
        strings[276+row['slot']]=('00'+text+('@'+str(voice+1) if voice>=0 else '')).encode('cp1252')+b'\0'
    assert strings[:276]==original[:276]
    for row in old_rows:
        if row['voice']>=0:assert strings[276+row['slot']]==original[276+row['slot']]
    assert all(not journal['rows'][i]['text'] and journal['rows'][i]['voice']==-1 for i in range(14,26))
    assert all(journal['rows'][i]['text'] for i in list(range(14))+list(range(26,92)))
    result=bytearray(b'XLDG'+struct.pack('>III',1,4,92));at=16+4*len(strings)
    for s in strings:result.extend(struct.pack('>I',at));at+=len(s)
    result.extend(b''.join(strings));assert unpack(result)==strings
    backup=ROOT/'empires-rex10/captures/2026-12-10/yoshimoto-dialogue'
    backup.mkdir(parents=True,exist_ok=True)
    if not (backup/'before-dialogue.bin').exists():
        (backup/'before-dialogue.bin').write_bytes(before)
        (backup/'before-journal.json').write_text(journal_path.read_text())
    asset.write_bytes(result)
    journal['voice_policy']='Use matched XL crossover recordings and user-selected lines; all other subtitles are silent. Applies to allies, enemies and copied player templates.'
    journal_path.write_text(json.dumps(journal,indent=2)+'\n')
    (ROOT/'Voice Line Mapping/Installed Yoshimoto dialogue/dialogue-plan.json').write_text(json.dumps(journal,indent=2)+'\n')
    report=dict(voiced_slots=sum(r['voice']>=0 for r in journal['rows']),
                silent_subtitle_slots=sum(r['voice']<0 and bool(r['text']) for r in journal['rows']),
                reserved_blank_slots=sum(not r['text'] for r in journal['rows']),
                matched_recordings_preserved=True,other_character_strings_preserved=True,
                changed_slots=[i for i in range(92) if strings[276+i]!=original[276+i]],
                asset_sha256=hashlib.sha256(result).hexdigest(),game_launched=False)
    (backup/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))
    return report


if __name__=='__main__':finish()
