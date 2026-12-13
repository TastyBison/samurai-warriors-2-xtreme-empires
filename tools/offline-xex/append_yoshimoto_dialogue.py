"""Preserve installed dialogue and append Yoshimoto's local XL recordings."""
import hashlib,json,struct
from xl_roster_inventory import Archive,ROOT
from export_voice_text_review import groups,sections,caption
from inspect_ui_archive import lzp2


def build():
    target=ROOT/'empires-gracia-test';data=target/'game_files/data';mods=target/'runtime/mods/xl-roster'
    out=ROOT/'Voice Line Mapping/Installed Yoshimoto dialogue';out.mkdir(exist_ok=True)
    assert not (target/'yoshimoto-dialogue-install.json').exists()
    old=(mods/'dialogue.bin').read_bytes();assert struct.unpack_from('>III',old,4)==(1,3,92)
    strings=[]
    for i in range(276):
        at=struct.unpack_from('>I',old,16+i*4)[0];strings.append(old[at:old.index(0,at)+1])
    first,old_count=struct.unpack_from('>II',(mods/'dialogue-voices.bin').read_bytes(),8);assert first==7384
    idx_path=data/'LINKDATA_BNS.IDX';idx=bytearray(idx_path.read_bytes());lnk=data/'LINKDATA_BNS.LNK'
    sector,_,size,flags=struct.unpack_from('>4I',idx,16+1576*16);assert not flags
    with lnk.open('rb') as f:f.seek(sector*2048);descriptors=bytearray(lzp2(f.read(size)))
    count,bank=struct.unpack_from('>II',descriptors);assert count==7793+old_count and bank==63
    x=Archive('xl');clips={}

    def clip(label):
        if label in clips:return clips[label]
        logical=label-1+2182;value=struct.unpack_from('>h',x.rdata,0x88031B58-x.rbase+logical*2)[0]
        assert value>=0;index=value-10000 if value>=10000 else value
        desc=x.get(360 if value>=10000 else 359);row=struct.unpack_from('>5I',desc,8+index*20);assert row[0]==index
        path=x.path.parent/'VO_DATXL.BIN' if value>=10000 else ROOT/'Samurai Warriors 2 (USA, Europe)/data/sw2_us/LINK_VODAT.BDX'
        with path.open('rb') as f:f.seek(row[1]*2048);audio=f.read(row[3])
        assert audio[:4]==b'RIFF'
        name=f'X{label}.xma';(out/name).write_bytes(audio)
        item=dict(label=label,cue=first+old_count+len(clips),file=name,sha256=hashlib.sha256(audio).hexdigest())
        clips[label]=item;return item

    # Slots26..91 follow the exact installed native-comment mapping.
    authored=[
      "A splendid advantage! Let us finish this pleasantly, shall we?",
      "An even contest? How very sporting!",
      "My, what a troublesome number of opponents...",
      "Let us withdraw with a little dignity, shall we?",
      "Forward, everyone! Do try to make a fine showing!",
      "Hold your positions! I should hate an untidy defense.",
      "Gather about me, everyone!",
      "You may arrange matters as you see fit.",
      "Come back at once! There is no need to be so reckless!",
      "There! That should teach you some manners.",
      "This base is mine. How delightful!",
      "Well, well! You have rather distinguished yourself!",
      "A splendid performance! Quite worthy of applause!",
      "Oh dear... This was not at all what I had intended.",
      "Unhand me! Do you know who I am?",
      "How very humiliating...",
      "I fear I must leave the rest to you...",
      "Such a dreadful loss. We must compose ourselves.",
      "Come, lend me your strength!",
      "Let us give their defenses a proper demonstration!",
      "Have you missed me? I am ready for another game!",
      "I trust you will treat me with the respect I deserve.",
      "So you are their ruler? Let us settle this elegantly!",
      "A little assistance would be most welcome!",
      "Do be careful! They are coming around behind us!",
      "Leave this position in my capable hands!",
      "I shall see that no harm comes to you.",
      "Now, now! Let us not become discouraged!",
      "Allow me to show you a truly noble performance!",
      "Oh, this is becoming most uncomfortable...",
      "All alone? How terribly rash of you!",
      "I cannot possibly allow you through here!",
      "You look rather formidable. This may prove troublesome...",
      "Now, everyone! Let us bring this to a splendid conclusion!",
      "There is still time for a graceful recovery!",
      "Shall we give them something to remember?",
      "What an excellent opportunity! Forward!",
      "You are being much too enthusiastic. Fall back!",
      "One splendid effort, everyone!",
      "You have my gratitude. Such excellent timing!",
      "How very kind of you!",
      "I shall take that base, if you please!",
      "That opponent is mine to entertain!",
      "Keep our bases in proper order!",
      "I cannot abandon those who depend upon me!",
      "Keep a careful watch, everyone!",
      "Make your preparations. We shall be leaving shortly!",
      "Stay together! There is no need for such a fuss!",
      "Together, everyone! A most splendid advance!",
      "I trust your defense will be as elegant as your appearance!",
      "My, how very vexing!",
      "That base is of some importance. Do take care of it!",
      "Perhaps you would care to surrender?",
      "Come along! We cannot have you spoiling everything!",
      "Let us improve our position, shall we?",
      "We must not allow their plans to proceed!",
      "I have a little surprise prepared for you!",
      "My, what a relief!",
      "A most agreeable result!",
      "You are being remarkably impolite!",
      "I shall not be drawn into such a vulgar display!",
      "Oh, this is intolerable! I shall deal with you myself!",
      "I suppose that was rather a good performance...",
      "I will not be made a fool of!",
      "A splendid occasion! Let us enjoy it properly!",
      "Come now! We still have a battle to win!",
    ]
    assert len(authored)==66
    rows=[dict(slot=i,text='',voice=-1) for i in range(92)]
    for i,text in enumerate(authored,26):rows[i]['text']=text
    for i,raw in enumerate(groups(sections(x.get(65))[2])[29]):
        text,tag=caption(raw)
        if i<=13 and text and tag.isdigit():
            c=clip(int(tag));rows[i].update(text=text,voice=c['cue'],xl_label=c['label'])
    c=clip(5672)
    text="Now, let's get this silly little battle over with as quickly as possible, shall we?"
    for i in [26,27]:rows[i].update(text=text,voice=c['cue'],xl_label=5672)
    for row in rows:
        strings.append(('00'+row['text']+('@'+str(row['voice']+1) if row['voice']>=0 else '')).encode('cp1252')+b'\0')
    blob=bytearray(b'XLDG'+struct.pack('>III',1,4,92));offset=16+4*len(strings)
    for s in strings:blob.extend(struct.pack('>I',offset));offset+=len(s)
    blob.extend(b''.join(strings));assert len(strings)==368
    original_voice_bytes=(data/'LINK_VODAT.BDX').stat().st_size
    original_lnk_bytes=lnk.stat().st_size
    (out/'before.idx').write_bytes(idx)
    with (data/'LINK_VODAT.BDX').open('ab') as f:
        for i,c in enumerate(clips.values()):
            audio=(out/c['file']).read_bytes();offset=f.tell();assert offset%2048==0
            blocks=(len(audio)+2047)//2048;f.write(audio);f.write(bytes(blocks*2048-len(audio)))
            descriptors.extend(struct.pack('>5I',count+i,offset//2048,blocks,len(audio),48000))
    struct.pack_into('>I',descriptors,0,count+len(clips))
    with lnk.open('ab') as f:
        offset=f.tell();assert offset%2048==0;f.write(descriptors);blocks=(len(descriptors)+2047)//2048;f.write(bytes(blocks*2048-len(descriptors)))
    struct.pack_into('>4I',idx,16+1576*16,offset//2048,blocks,len(descriptors),0)
    struct.pack_into('>I',idx,8,lnk.stat().st_size//2048);idx_path.write_bytes(idx)
    (mods/'dialogue.bin').write_bytes(blob)
    (mods/'dialogue-voices.bin').write_bytes(b'XLDV'+struct.pack('>III',1,first,old_count+len(clips)))
    report=dict(character='Yoshimoto Imagawa',rows=rows,clips=list(clips.values()),
                original_voice_bytes=original_voice_bytes,original_lnk_bytes=original_lnk_bytes,
                previous_voice_count=old_count,total_voice_count=old_count+len(clips),game_launched=False)
    (target/'yoshimoto-dialogue-install.json').write_text(json.dumps(report,indent=2))
    (out/'dialogue-plan.json').write_text(json.dumps(report,indent=2))
    note=ROOT/'Voice Line Mapping/Yoshimoto - selected dialogue.json'
    plan=json.loads(note.read_text());plan['replacements'][0].update(xl_voice_label=5672,status='Installed in private Yoshimoto build: favourable/even openings26/27')
    note.write_text(json.dumps(plan,indent=2))
    print(f'Appended {len(clips)} XL recordings; four dialogue tables; prior three preserved.')


if __name__=='__main__':
    build()
    from update_yoshimoto_selected_lines import update
    update()
    from finish_yoshimoto_dialogue import finish
    finish()
    from stage_strategy_dialogue import stage as stage_strategy
    stage_strategy()
