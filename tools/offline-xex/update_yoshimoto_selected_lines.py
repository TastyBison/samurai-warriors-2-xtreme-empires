"""Append the user's selected Yoshimoto recordings and replace only their slots."""
import hashlib,json,struct
from xl_roster_inventory import Archive,ROOT
from inspect_ui_archive import lzp2

SELECTIONS=[
    (88,5535,"Oh, don't be like that! Go on, I'll let you play kemari with me!",'Resist an enemy taunt'),
    (46,6835,'Do not underestimate me... I did not become a leader through kemari alone.',
     'Battle leader entrance; assigned to existing entrance/challenge slot46, leader-only timing unverified'),
]


def update():
    target=ROOT/'empires-gracia-test';mods=target/'runtime/mods/xl-roster';data=target/'game_files/data'
    out=ROOT/'Voice Line Mapping/Installed Yoshimoto dialogue'
    journal_path=target/'yoshimoto-dialogue-install.json'
    journal=json.loads(journal_path.read_text())
    clips={row['label']:row for row in journal['clips']}
    original=(mods/'dialogue.bin').read_bytes()
    assert struct.unpack_from('>III',original,4)==(1,4,92)
    strings=[]
    for i in range(368):
        at=struct.unpack_from('>I',original,16+i*4)[0];strings.append(original[at:original.index(0,at)+1])
    old_strings=list(strings)
    first,count=struct.unpack_from('>II',(mods/'dialogue-voices.bin').read_bytes(),8)
    assert first==7384 and count==journal['total_voice_count']
    index_path=data/'LINKDATA_BNS.IDX';index=bytearray(index_path.read_bytes())
    sector,_,size,flags=struct.unpack_from('>4I',index,16+1576*16);assert not flags
    lnk=data/'LINKDATA_BNS.LNK';voices=data/'LINK_VODAT.BDX'
    with lnk.open('rb') as f:f.seek(sector*2048);descriptors=bytearray(lzp2(f.read(size)))
    descriptor_count,bank=struct.unpack_from('>II',descriptors)
    assert descriptor_count==7793+count and bank==63
    previous_descriptors=bytes(descriptors)
    x=Archive('xl');new=[]
    for slot,label,text,event in SELECTIONS:
        if label in clips:continue
        logical=label-1+2182
        value=struct.unpack_from('>h',x.rdata,0x88031B58-x.rbase+logical*2)[0];assert value>=0
        source_index=value-10000 if value>=10000 else value
        table=x.get(360 if value>=10000 else 359)
        row=struct.unpack_from('>5I',table,8+source_index*20);assert row[0]==source_index
        path=x.path.parent/'VO_DATXL.BIN' if value>=10000 else ROOT/'Samurai Warriors 2 (USA, Europe)/data/sw2_us/LINK_VODAT.BDX'
        with path.open('rb') as f:f.seek(row[1]*2048);audio=f.read(row[3])
        assert audio[:4]==b'RIFF' and len(audio)==row[3]
        item=dict(label=label,cue=first+count+len(new),file=f'X{label}.xma',sha256=hashlib.sha256(audio).hexdigest())
        clips[label]=item;new.append((item,audio))
    for slot,label,text,event in SELECTIONS:
        clip=clips[label]
        journal['rows'][slot].update(text=text,voice=clip['cue'],xl_label=label,event=event)
        strings[3*92+slot]=('00'+text+'@'+str(clip['cue']+1)).encode('cp1252')+b'\0'
    allowed={3*92+slot for slot,_,_,_ in SELECTIONS}
    assert all(a==b for i,(a,b) in enumerate(zip(old_strings,strings)) if i not in allowed)
    blob=bytearray(b'XLDG'+struct.pack('>III',1,4,92));at=16+4*len(strings)
    for s in strings:blob.extend(struct.pack('>I',at));at+=len(s)
    blob.extend(b''.join(strings))
    backup=ROOT/'empires-rex10/captures/2026-12-07/yoshimoto-selected-lines'
    backup.mkdir(parents=True,exist_ok=True)
    if not (backup/'before.idx').exists():
        (backup/'before.idx').write_bytes(index)
        (backup/'before-dialogue.bin').write_bytes(original)
        (backup/'before-voices.bin').write_bytes((mods/'dialogue-voices.bin').read_bytes())
        (backup/'before-journal.json').write_text(journal_path.read_text())
        (backup/'sizes.json').write_text(json.dumps(dict(lnk=lnk.stat().st_size,voices=voices.stat().st_size)))
    if new:
        with voices.open('ab') as f:
            for i,(item,audio) in enumerate(new):
                offset=f.tell();assert offset%2048==0
                blocks=(len(audio)+2047)//2048;f.write(audio);f.write(bytes(blocks*2048-len(audio)))
                descriptors.extend(struct.pack('>5I',descriptor_count+i,offset//2048,blocks,len(audio),48000))
                (out/item['file']).write_bytes(audio)
        assert descriptors[4:len(previous_descriptors)]==previous_descriptors[4:]
        struct.pack_into('>I',descriptors,0,descriptor_count+len(new))
        with lnk.open('ab') as f:
            offset=f.tell();assert offset%2048==0;f.write(descriptors)
            blocks=(len(descriptors)+2047)//2048;f.write(bytes(blocks*2048-len(descriptors)))
        struct.pack_into('>4I',index,16+1576*16,offset//2048,blocks,len(descriptors),0)
        struct.pack_into('>I',index,8,lnk.stat().st_size//2048);index_path.write_bytes(index)
    (mods/'dialogue.bin').write_bytes(blob)
    (mods/'dialogue-voices.bin').write_bytes(b'XLDV'+struct.pack('>III',1,first,count+len(new)))
    journal['clips']=list(clips.values());journal['total_voice_count']=count+len(new)
    journal_path.write_text(json.dumps(journal,indent=2));(out/'dialogue-plan.json').write_text(json.dumps(journal,indent=2))
    selected=ROOT/'Voice Line Mapping/Yoshimoto - selected dialogue.json'
    notes=json.loads(selected.read_text())
    for slot,label,text,event in SELECTIONS:
        entry=dict(source_text=text,replacement_text=text,event=event,candidate_slots=[slot],
                   xl_voice_label=label,status='Installed in private XL character build',private_cue=clips[label]['cue'])
        notes['replacements']=[r for r in notes['replacements'] if r.get('xl_voice_label')!=label]+[entry]
    selected.write_text(json.dumps(notes,indent=2))
    print(json.dumps(dict(appended_recordings=len(new),changed_slots=[r[0] for r in SELECTIONS],
                          total_recordings=journal['total_voice_count'],all_other_strings_preserved=True,game_launched=False)))


if __name__=='__main__':update()
