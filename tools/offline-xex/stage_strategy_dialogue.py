"""Validate authored event coverage against original STILL_EVENT, then stage it.

Private grouped tables retain native event/line selection and silent metadata.
No archive, save, voice descriptor or original event script is modified.
"""
from pathlib import Path
import json,struct,hashlib
from xl_roster_inventory import Archive,ROOT

SOURCE=ROOT/'Voice Line Mapping/Strategy dialogue - Gracia and Yoshimoto.json'
TARGET=ROOT/'empires-gracia-test/runtime/mods/xl-roster/strategy-dialogue.bin'
EXPECTED=set(range(27,61))-{38,44}|{101,102,103,109,110,111,112}

def native_lines(data,event,group=0):
    start,size=struct.unpack_from('>II',data,4+(event-27)*8)
    block=data[start:start+size]
    table=struct.unpack_from('>I',block,20)[0]
    group=table+struct.unpack_from('>I',block,table+group*4)[0]
    count=struct.unpack_from('>I',block,group)[0]//4
    assert 0<count<=2,(event,count)
    result=[]
    for i in range(count):
        at=group+struct.unpack_from('>I',block,group+4*i)[0]
        result.append(block[at:block.index(0,at)].decode('cp1252'))
    return result

def stage():
    plan=json.loads(SOURCE.read_text(encoding='utf-8'))
    events=plan['events'];assert {r['event'] for r in events}==EXPECTED
    assert len(events)==len(EXPECTED)
    native=Archive('empires').get(364)
    blob=bytearray(struct.pack('>4sIII',b'XSDG',1,len(events),0))
    blob+=bytes(16*len(events))
    review=['Gracia and Yoshimoto: authored strategy/event subtitles','',
            'All lines below are silent. Original event timing and choices are retained.','']
    slots=0
    for number,row in enumerate(events):
        originals=native_lines(native,row['event']);count=len(originals)
        assert len(row['gracia'])==len(row['yoshimoto'])==count,row['event']
        slots+=count;groups=[]
        review+=['Event %d — %s'%(row['event'],row['situation'])]
        for name in ['gracia','yoshimoto']:
            group=len(blob);groups.append(group)
            blob+=bytes(count*4)
            for i,text in enumerate(row[name]):
                encoded=text.encode('ascii')
                assert 0<len(encoded)<=250 and not any(c in text for c in ['\0','%','@','\\']),text
                struct.pack_into('>I',blob,group+i*4,len(blob)-group)
                blob+=encoded+b'\0'
                while len(blob)%4:blob+=b'\0'
                blob+=struct.pack('>I',0xffffffff) # Native voice metadata: silent.
            review+=[name.title()+': '+' / '.join(row[name])]
        struct.pack_into('>4I',blob,16+number*16,row['event'],count,*groups)
        review+=['Original reference: '+' / '.join(originals),'']
    TARGET.parent.mkdir(parents=True,exist_ok=True)
    TARGET.write_bytes(blob)
    (SOURCE.parent/'Strategy dialogue - full review.txt').write_text('\n'.join(review),encoding='utf-8')
    report=dict(events=len(events),lines_per_character=slots,total_lines=slots*2,
                voiced_lines=0,sha256=hashlib.sha256(blob).hexdigest(),
                native_slot_counts_verified=True,original_scripts_unchanged=True,game_launched=False)
    out=ROOT/'empires-rex10/captures/2026-12-10/strategy-dialogue'
    out.mkdir(parents=True,exist_ok=True)
    (out/'asset-verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))

if __name__=='__main__':stage()
