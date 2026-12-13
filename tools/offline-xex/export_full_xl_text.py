"""Full XL subtitle-table export, including base audio and untagged captions.

Does not extract audio or assign unknown speakers by guesswork.
"""
import collections
import json
import re
import struct
from pathlib import Path
from export_voice_text_review import DEST,CHARS,caption,groups,sections,string_table,u32
from xl_roster_inventory import Archive

def write_encounters(rows):
    output=DEST/'Full XL Text'
    combined=['ENCOUNTER SCRIPT CAPTIONS - FOUR IMPORTED CHARACTERS','',
      'Grouped by ENCOUNT filename selector matching XL character/body voice selectors.',
      'Inline S references retain source archive and offset; their numeric audio cues',
      'have not yet been decoded. Do not confuse these S references with X voice labels.','']
    for name,_,group,_ in CHARS:
        selected=[r for r in rows if r['archive_path'].endswith(f'/ENCOUNT_{group:02d}.evt')]
        assert selected
        block=[f'{name.upper()} - ENCOUNT_{group:02d}.evt','']
        for row in selected:block += [f"{row['reference']} | source byte 0x{row['byte_offset']:X}",row['text'],'']
        combined+=block
        file=DEST/'XL Character Lines'/f'{name} - XL lines.txt'
        text=file.read_text(encoding='utf-8-sig')
        marker='ENCOUNTER SCRIPT CAPTIONS'
        if marker in text:text=text[:text.index(marker)].rstrip()+'\n'
        text+='\n'+marker+'\n'+ '\n'.join(block)+'\n'
        text+='These are inline captions. Numeric voice IDs still need resolving from the event program.\n'
        file.write_text(text,encoding='utf-8-sig')
    (output/'Encounters - four characters.txt').write_text('\n'.join(combined)+'\n',encoding='utf-8-sig')

def main():
    xl=Archive('xl')
    output=DEST/'Full XL Text'
    output.mkdir(exist_ok=True)
    rows=[]
    files={}
    skipped=[]
    names={g:n for n,_,g,_ in CHARS}
    mapping=struct.unpack_from('>9871h',xl.rdata,0x88031B58-xl.rbase)
    def add(entry,section,slot,raw,speaker='',group=None,kind='subtitle table',offset=None):
        text,tag=caption(raw)
        if not text.strip():return
        ref=f'X{tag}' if tag.isdigit() else f'S{entry:04d}-{section}-{slot:04d}'
        row=dict(reference=ref,text=text,speaker=speaker or 'UNVERIFIED',archive_entry=entry,
                 archive_path=xl.names[entry],section=section,slot=slot,kind=kind)
        if group is not None:row['group']=group
        if offset is not None:row['byte_offset']=offset
        if tag.isdigit():
            row['xl_voice_label']=int(tag)
            cue=int(tag)-1+2182
            if 0<=cue<len(mapping) and mapping[cue]>=0:
                mapped=mapping[cue]
                row.update(logical_cue=cue,audio_bank='XL expansion' if mapped>=10000 else 'SW2 base audio reused by XL',
                           descriptor_index=mapped-10000 if mapped>=10000 else mapped)
            else:row['audio_bank']='lookup not resolved'
        else:row['audio_bank']='no embedded numeric voice label'
        rows.append(row)

    data=sections(xl.get(65))
    for section in [0,1,4]:
        for slot,raw in enumerate(string_table(data[section])):
            add(65,f'sys{section}',slot,raw,kind='system/comment table')
    for section in [2,3]:
        for group,lines in enumerate(groups(data[section])):
            for slot,raw in enumerate(lines):
                # Section3 is a separate guard/retreat voice grouping; its
                # numbering is not the main playable-character voice selector.
                speaker=names.get(group,'') if section==2 else ''
                add(65,f'sys{section}',slot,raw,speaker,group,kind='shared character comments' if section==2 else 'guard/retreat comments')
    files[65]='all five sysmes sections'
    for entry,path in enumerate(xl.names):
        if '/scenario/SC' in path and path.endswith('.BIN'):
            blob=xl.get(entry)
            assert u32(blob)==4
            off=list(struct.unpack_from('>4I',blob,4))+[len(blob)]
            for section in [2,3]:
                for slot,raw in enumerate(string_table(blob[off[section]:off[section+1]])):
                    add(entry,f'sc{section}',slot,raw,kind='scenario dialogue' if section==3 else 'scenario notification')
            files[entry]='scenario notification and dialogue tables'
        elif path.endswith(('SC90_VMes.bin','SC90_SMes.bin')):
            for slot,raw in enumerate(string_table(xl.get(entry))):
                add(entry,'mercenary',slot,raw,kind='mercenary subtitle table')
            files[entry]='complete mercenary subtitle table'

    # Event/intermission programs can contain inline captions instead of
    # indexed subtitle tables. Keep these separately identifiable by offset.
    # They are text candidates, not automatically assigned voice IDs/speakers.
    inline_count=0
    for entry,path in enumerate(xl.names):
        if '/ScriptData/' not in path or not path.lower().endswith(('.evt','.lzp','.bin')):continue
        blob=xl.get(entry)
        hits=[]
        for match in re.finditer(rb'[\x20-\x7e]{4,}',blob):
            raw=match[0].decode('ascii')
            # Avoid animation floats, asset paths, symbols and command labels.
            raw=re.sub(r'^[^A-Za-z\[]+','',raw).strip()
            words=re.findall(r'[A-Za-z]{2,}',raw)
            if not words or '/' in raw or '\\' in raw or '_' in raw:continue
            # Float bytes commonly resemble "DD?fff?www?". Real short
            # captions need either words separated by spaces or a normal
            # capitalized one-word exclamation, not punctuation-split noise.
            if not re.search(r'[A-Za-z]{2,}\s+[A-Za-z]{2,}',raw):
                if not re.fullmatch(r'[A-Z][a-z]{2,}[.!?]',raw):continue
            if len(words)<3 and not raw.endswith(('!','?','.')):continue
            letters=sum(ch.isalpha() for ch in raw)
            if len(raw)>700 or letters<4 or letters/len(raw)<.60:continue
            hits.append((match.start(),raw))
        for slot,(offset,raw) in enumerate(hits):
            add(entry,'inline',slot,raw,kind='inline caption candidate',offset=offset)
        if hits:files[entry]='inline caption candidates (offsets retained)'
        inline_count+=len(hits)

    tagged=collections.defaultdict(list)
    for row in rows:
        if 'xl_voice_label' in row:tagged[row['xl_voice_label']].append(row)
    master=['FULL XL TEXT CATALOGUE','',
        'All indexed system/comment, scenario and mercenary subtitle tables were exported.',
        'No expansion-only audio filter: base-game recordings reused by XL are included.',
        'Inline event/intermission caption candidates are supplied separately by byte offset.',
        'X#### = original subtitle voice label. S####-... = source text with no voice label.',
        'UNKNOWN SPEAKERS STAY UNVERIFIED. Do not import another actor by assuming a name.',
        'Repeated references may have caption variations or appear in several stages.','']
    for row in rows:
        source=Path(row['archive_path']).name
        master += [f"{row['reference']} | {source} | {row['section']}:{row['slot']} | speaker: {row['speaker']}",
                   row['text'],'']
    (output/'ALL XL lines - complete table export.txt').write_text('\n'.join(master)+'\n',encoding='utf-8-sig')
    dialogue=[r for r in rows if r['kind'] not in ['scenario notification','system/comment table','inline caption candidate']]
    book=['ALL XL SPOKEN-SUBTITLE TABLES','',
          'Includes all speakers, scenario dialogue and shared/guard/mercenary comments.',
          'No expansion-only filter. Voice labels and source locations are retained.','']
    for row in dialogue:
        book += [f"{row['reference']} | {Path(row['archive_path']).name} | speaker: {row['speaker']}",row['text'],'']
    (output/'ALL XL dialogue - all speakers.txt').write_text('\n'.join(book)+'\n',encoding='utf-8-sig')
    per_source=output/'By Scenario and Source';per_source.mkdir(exist_ok=True)
    for entry in files:
        subset=[r for r in rows if r['archive_entry']==entry]
        content=[xl.names[entry],'',files[entry], 'Speakers not identified by the source remain UNVERIFIED.','']
        for row in subset:content += [f"{row['reference']} | {row['section']}:{row['slot']} | {row['speaker']}",row['text'],'']
        (per_source/f'{entry:04d} - {Path(xl.names[entry]).name}.txt').write_text('\n'.join(content)+'\n',encoding='utf-8-sig')

    encounters=[r for r in rows if r['kind']!='inline caption candidate' and
       re.search(r'\b(I am|my name is|face me|face you|fight me|fight you|come at me|prepare to|run away|challenge|opponent|worthy|cross swords)\b',r['text'],re.I)]
    picks=['ENCOUNTER / CHALLENGE CANDIDATES','',
      'Search aid based on wording, not a proven list of encounter event triggers.',
      'Explicit Toshiie self-introduction: X5618.',
      'X5619 ("If you value your life, run away now!") is adjacent in scenario tables;',
      'that adjacency alone does not prove the same speaker.','']
    seen=set()
    for row in encounters:
        key=(row['reference'],row['text'])
        if key in seen:continue
        seen.add(key)
        picks += [f"{row['reference']} | {Path(row['archive_path']).name} | {row['speaker']}",row['text'],'']
    (output/'Encounter and challenge candidates.txt').write_text('\n'.join(picks)+'\n',encoding='utf-8-sig')
    # Put the missed self-introduction where the user originally expected it.
    toshiie=DEST/'XL Character Lines/Toshiie - XL lines.txt'
    old=toshiie.read_text(encoding='utf-8-sig')
    marker='ADDITIONAL SCENARIO ENCOUNTER'
    if marker in old:old=old[:old.index(marker)].rstrip()+'\n'
    old+='\n'+marker+'\nX5618\nI am Toshiie Maeda, loyal to the Devil Shibata!\n'
    old+='Speaker identified by explicit self-introduction; scenario sources SC07_05 and SC10_03.\n'
    old+='See Full XL Text for all scenario dialogue; the original26-slot table was only a subset.\n'
    toshiie.write_text(old,encoding='utf-8-sig')
    write_encounters(rows)
    report=dict(indexed_rows=len(rows)-inline_count,inline_caption_candidates=inline_count,
                all_rows=len(rows),spoken_subtitle_rows=len(dialogue),
                distinct_numeric_voice_labels=len(tagged),source_files=len(files),
                indexed_scenario_files=sum('/scenario/SC' in xl.names[i] for i in files),
                expansion_filter_removed=True,encounter_voice_label=5618,
                all_speakers_identified=False,audio_exported=False,game_modified=False)
    (output/'full-text-data.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False),encoding='utf-8')
    (output/'coverage.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    start=DEST/'START HERE.txt';text=start.read_text(encoding='utf-8-sig')
    marker='EXPANDED FULL XL EXPORT'
    if marker in text:text=text[:text.index(marker)].rstrip()+'\n'
    text+='\n'+marker+'\n'
    text+='The earlier shared-comment/expansion-filtered lists were incomplete.\n'
    text+='Open Full XL Text/ALL XL dialogue - all speakers.txt for the full spoken-subtitle tables.\n'
    text+='Open Full XL Text/ALL XL lines - complete table export.txt for notifications and inline candidates too.\n'
    text+='Per-source files and encounter/challenge candidates are in the same folder.\n'
    text+='No claim is made that every recorded sound has subtitles, or that every speaker is identified.\n'
    text+='Encounter example: X5618 - I am Toshiie Maeda, loyal to the Devil Shibata!\n'
    start.write_text(text,encoding='utf-8-sig')
    print(json.dumps(report))

if __name__=='__main__':main()
