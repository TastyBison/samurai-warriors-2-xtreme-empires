"""Text-only XL/Empires comment mapping workbook. Never export Empires audio."""
import json
import re
import struct
from pathlib import Path
from xl_roster_inventory import Archive, ROOT

DEST=ROOT/'Voice Line Mapping'
CHARS=[('Toshiie','T',26,30),('Motochika','M',27,31),
       ('Kojiro','KJ',30,26),('Katsuie','KS',31,27)]

def u32(data,at=0): return struct.unpack_from('>I',data,at)[0]

def string_table(data):
    count=u32(data)
    assert 4+count*4<=len(data)
    result=[]
    for i in range(count):
        at=u32(data,4+i*4)
        assert 4+count*4<=at<len(data)
        end=data.find(b'\0',at)
        assert end>=at
        result.append(data[at:end].decode('cp1252',errors='backslashreplace'))
    return result

def sections(data):
    count=u32(data)
    result=[]
    for i in range(count):
        at,size=struct.unpack_from('>II',data,4+i*8)
        assert at+size<=len(data)
        result.append(data[at:at+size])
    return result

def groups(data):
    count=u32(data)//8
    assert count*8==u32(data)
    result=[]
    for i in range(count):
        at,size=struct.unpack_from('>II',data,i*8)
        assert at+size<=len(data)
        result.append(string_table(data[at:at+size]))
    return result

def caption(raw):
    match=re.search(r'@([A-Za-z0-9_]+)\s*$',raw)
    tag=match[1] if match else ''
    text=raw[:match.start()] if match else raw
    text=re.sub(r'^\d\d','',text)
    return text,tag

def write(name,lines):
    p=DEST/name;p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text('\n'.join(lines)+'\n',encoding='utf-8-sig')

HINTS={0:'Officer defeated',1:'Large feat / warrior boast',2:'Praise a great warrior',
 3:'Continuing battle / boast',4:'Challenge / combat boast',5:'Praise an ally',
 6:'Praise an ally',7:'Praise an ally',8:'In danger / needs assistance',
 9:'Thanks for assistance',10:'Thanks for assistance (alternate)',11:'Encouragement / challenge',
 12:'Threat to enemy',13:'Taunt / challenge',26:'Favourable battle situation',
 27:'Even battle situation',28:'Unfavourable battle situation',29:'Order retreat',
 30:'Order advance',31:'Order defend',32:'Order rally',33:'Order independent action',
 34:'Tactical withdrawal',35:'Captured an enemy officer',36:'Captured a base',
 37:'Acknowledge another warrior',38:'Praise / set an example',39:'Defeat reaction',
 40:'Captured reaction',41:'Shame / defeat reaction',42:'Final words / leaving battle',
 43:'Loss / setback',44:'Request cooperation',45:'Break enemy defences',
 46:'Confront an approaching enemy',47:'Switch allegiance',48:'Challenge a valuable target',
 49:'Request help',50:'Rear / defensive warning',51:'Offer cover',52:'Offer protection',
 53:'Encourage an ally',54:'Show of strength',55:'Defeat / death reaction',
 56:'Rebuke a lone attacker',57:'Block an enemy advance',58:'Challenge a skilled enemy',
 59:'Decisive moment',60:'Resolve / perseverance',61:'Attack encouragement',
 62:'Launch a major offensive',63:'Warn an ally to withdraw',64:'Change battle momentum',
 65:'Thanks after a crisis',66:'Thanks for help',67:'Target an enemy base',
 68:'Target an enemy unit',69:'Defend friendly bases',70:'Loyalty / rally troops',
 71:'Watch for enemy raiders',72:'Prepare to attack',73:'Regroup',74:'Cooperative attack',
 75:'Attack encouragement',76:'Keep enemy busy / delegate defence',77:'Delegate defence',
 78:'Join an ally',79:'Defend current base',80:'Announce withdrawal',81:'Pursue an enemy',
 82:'Tactics / show skill',83:'Hold defensive position',84:'Speed up / advance',
 85:'Intimidate the enemy',86:'Enemy frightened',87:'React to provocation',
 88:'Resist provocation',89:'Encourage / inspire',90:'Revive fighting spirit',
 91:'Major battle / anticipation'}
for i in range(14,26): HINTS[i]='Personal relationship slot (reserved/blank in these Empires groups)'

def main():
    emp,xl=Archive('empires'),Archive('xl')
    eg,xg=groups(sections(emp.get(65))[2]),groups(sections(xl.get(65))[2])
    assert len(eg)==42 and len(xg)==38
    table=struct.unpack_from('>9871h',xl.rdata,0x88031B58-xl.rbase)
    descriptor=xl.get(360)
    available=u32(descriptor)
    assert available==2355 and len(descriptor)==8+available*20
    def voice_reference(tag,allow_base=False):
        if not tag.isdigit():return None
        logical=int(tag)-1+2182
        if not 0<=logical<len(table):return None
        value=table[logical]
        if value<0:return None
        if value<10000 and not allow_base:return None
        index=value-10000 if value>=10000 else value
        source=descriptor if value>=10000 else xl.get(359)
        assert 0<=index<u32(source)
        row=struct.unpack_from('>5I',source,8+index*20)
        assert row[0]==index
        return dict(logical_cue=logical,descriptor_index=index,
                    audio_bank='XL expansion' if value>=10000 else 'SW2 base audio reused by XL')

    manifest=dict(characters=[],scenario_lines=[],comment_ids_zero_based=True,
                  audio_exported=False,game_files_modified=False)
    merged=['EMPIRES COMMENT ID CHECKLIST - ALL FOUR CHARACTERS','',
       'E000..E091 are zero-based shared comment slots (decimal).',
       'The @ number is the old audio label, NOT the comment slot.',
       'Choose XL X#### labels from the companion lists. A recording can be reused.',
       'Situation hints are editorial summaries of the text, not proven engine event names.',
       'Slots14..25 are blank in these reference groups: leave them blank unless needed.','']
    known_xl={}
    all_shared=['ALL FOUR CHARACTERS - VERIFIED XL SHARED COMMENTS','',
        'Use X#### labels in replacement requests. Reuse a suitable line for multiple Empires slots.','']
    for name,prefix,xgroup,egroup in CHARS:
        originals=eg[egroup];donors=xg[xgroup]
        assert len(originals)==92 and len(donors)==26
        xl_lines=[f'{name.upper()} - VERIFIED XL SHARED BATTLE COMMENTS','',
            f'Source: XL archive65 sysmes.bin, section2, voice group{xgroup}.',
            'X#### means the original @#### voice label. These recordings exist in your XL data.',
            'Only this shared-comment list has a verified character assignment.',
            'Additional scenario dialogue is in the separate scenario catalogue.','']
        rows=[]
        for slot,raw in enumerate(donors):
            text,tag=caption(raw)
            if not text:continue
            reference=voice_reference(tag,allow_base=True)
            assert reference
            xl_lines += [f'X{tag}  [XL comment slot {slot:02d}]',text,'']
            known_xl[tag]=dict(character=name,text=text,**reference)
            rows.append(dict(xl_slot=slot,xl_voice_label=int(tag),text=text,**reference))
        write(Path('XL Character Lines')/f'{name} - XL lines.txt',xl_lines)
        all_shared += [name.upper(),'='*50]
        for row in rows:
            all_shared += [f"X{row['xl_voice_label']} [shared slot {row['xl_slot']:02d}; {row['audio_bank']}]",
                           row['text'],'']
        lines=[f'{name.upper()} - EMPIRES REPLACEMENT CHECKLIST','',
            f'Reference source: Empires archive65, section2, group{egroup}.',
            'This is text/IDs only; no Empires audio was extracted.',
            'Generic reference wording describes the slot; it need not be the exact line',
            'currently heard when the mod falls back through another voice selector.',
            'Set REPLACE WITH to an XL X#### label. Reuse is allowed.','']
        checklist=[]
        for slot,raw in enumerate(originals):
            text,tag=caption(raw)
            hint=HINTS[slot]
            suggestion=''
            if slot<=10:
                donor_text,donor_tag=caption(donors[slot])
                if donor_text:suggestion=f'X{donor_tag} (matching original shared-comment slot; not applied)'
            block=[f'{prefix}-E{slot:03d}  |  slot {slot} / 0x{slot:02X}  |  {hint}',
                   f'Empires reference: {text or "[EMPTY / UNUSED]"}',
                   f'Old audio label: @{tag}' if tag else 'Old audio label: none',
                   f'Suggested XL: {suggestion or "[choose a suitable line]"}',
                   'REPLACE WITH:','']
            lines+=block
            merged+=block[:1]+[f'{name}: {text or "[EMPTY / UNUSED]"}',
                              f'REPLACE WITH: {suggestion or ""}','']
            checklist.append(dict(comment_id=slot,comment_hex=f'0x{slot:02X}',
                review_id=f'{prefix}-E{slot:03d}',situation_hint=hint,reference_text=text,
                reference_voice_tag=tag,suggested_matching_xl=suggestion,chosen_xl=''))
        write(Path('Empires Comment IDs')/f'{name} - 92 comment slots.txt',lines)
        manifest['characters'].append(dict(name=name,xl_group=xgroup,empires_reference_group=egroup,
            xl_shared_comments=rows,empires_comments=checklist))
    write('Empires - combined 92-slot checklist.txt',merged)
    write('XL - verified character lines.txt',all_shared)

    # All additional XL-owned scenario recordings with embedded subtitle labels.
    # These tables do NOT identify the speaker; do not assign characters by guess.
    scenario={}
    for entry,name in enumerate(xl.names):
        if '/scenario/SC' not in name or not name.endswith('.BIN'):continue
        data=xl.get(entry)
        count=u32(data)
        assert count==4
        offsets=list(struct.unpack_from('>4I',data,4))+[len(data)]
        texts=string_table(data[offsets[3]:offsets[4]])
        stage=Path(name).stem
        for slot,raw in enumerate(texts):
            text,tag=caption(raw)
            ref=voice_reference(tag)
            if not ref or not text:continue
            row=scenario.setdefault(tag,dict(xl_voice_label=int(tag),text=text,text_variants=[],
                speaker='UNVERIFIED',sources=[],**ref))
            if text not in row['text_variants']:row['text_variants'].append(text)
            row['sources'].append(dict(archive_entry=entry,stage=stage,message_slot=slot))
    extra=['XL SCENARIO DIALOGUE - AVAILABLE RECORDINGS WITH TEXT','',
      'Speaker assignments are NOT contained in these subtitle tables.',
      'This list includes other characters. Do not treat every line as Toshiie/Motochika.',
      'The original voice label and XL audio lookup were verified for every entry.',
      'Use the stage and wording to find candidates; verify the speaker before importing.',
      'No audio files were extracted.','']
    for tag,row in sorted(scenario.items(),key=lambda item:int(item[0])):
        owner=known_xl.get(tag,{}).get('character','UNVERIFIED')
        row['speaker']=owner
        extra += [f'X{tag}  |  speaker: {owner}  |  '+', '.join(sorted({s['stage'] for s in row['sources']})),
                  *row['text_variants'],'']
    write('XL - additional scenario dialogue.txt',extra)
    manifest['scenario_lines']=list(scenario.values())
    (DEST/'mapping-data.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding='utf-8')
    write('START HERE.txt',[
      'XL VOICE / EMPIRES COMMENT MAPPING - TEXT REVIEW','',
      '1. Open "XL Character Lines" to read the verified shared lines for each character.',
      '2. Open "Empires Comment IDs" for the complete 92-slot checklist for that character.',
      '3. Tell me matches using IDs, for example: T-E036 -> X7545.',
      '   This is an example of the format, not a recommendation for that line.',
      '4. One XL line may cover several Empire situations. We will reuse suitable recordings',
      '   rather than silence a slot unnecessarily. Blank/unmatched slots stay pending.',
      '5. Additional scenario dialogue is indexed in "XL - additional scenario dialogue.txt".',
      '   Its voice labels are verified, but most speaker assignments need checking.',
      '',
      'ID KEY',
      'T=Toshiie, M=Motochika, KJ=Kojiro, KS=Katsuie.',
      'E000..E091 = zero-based Empires comment slot. Hex value is also listed.',
      'X#### = original XL subtitle @voice label. Keep this label for replacement requests.',
      'The old Empires @voice label is a separate number, not the comment slot.',
      '',
      'SCOPE',
      '92 slots per character, including reserved blanks; 368 checklist rows overall.',
      'No Empires voice recordings were exported. No XL audio exports were needed.',
      'No game files or active voice mappings were changed by this export.',
      'This folder is for private review of text read from your own game files.',
      '',
      'AUDIO LOOKUP PROVENANCE',
      'XL88213F00 adds2182 to subtitle voice labels;88213090 reads the signed16-bit',
      'lookup table88031B58. Values>=10000 select vo_desXL entries(value-10000).',
      'The JSON retains these references so approved text choices can use actual audio.',
      'This export does not assume that the 26 XL shared slots cover 92 Empire situations.'
    ])
    report=dict(folder=str(DEST),characters={r['name']:len(r['xl_shared_comments']) for r in manifest['characters']},
                empires_slots_per_character=92,empires_checklist_rows=368,
                additional_scenario_voice_labels=len(scenario),audio_exported=False,
                game_modified=False,speaker_assignment_for_scenarios='unverified')
    (DEST/'verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report))

if __name__=='__main__':main()
