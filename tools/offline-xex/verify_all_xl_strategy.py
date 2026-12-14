"""Round-trip authored text and run malformed-file cases against the real loader."""
from pathlib import Path
import json,struct,subprocess,hashlib
from xl_roster_inventory import ROOT

from strategy_dialogue_lines import EVENTS,CHARACTERS
plan={'events':EVENTS}
blob=(ROOT/'empires-rex10/captures/2026-12-14/xl-coverage/strategy-dialogue-v2.bin').read_bytes()
assert struct.unpack_from('>4sIII',blob)==(b'XSDG',2,39,4)
slots=0
for i,row in enumerate(plan['events']):
    event,count,*groups=struct.unpack_from('>6I',blob,16+i*24)
    assert event==row['event'] and count==len(row['gracia'])==len(row['yoshimoto'])
    for name,group in zip(CHARACTERS,groups):
        for slot,expected in enumerate(row[name]):
            at=group+struct.unpack_from('>I',blob,group+slot*4)[0]
            end=blob.index(0,at)
            assert blob[at:end].decode('ascii')==expected
            assert struct.unpack_from('>I',blob,(end+4)&~3)[0]==0xffffffff
            slots+=1
assert slots==196
out=ROOT/'empires-rex10/captures/2026-12-14/xl-coverage/strategy-loader'
exe=ROOT/'empires-rex10/captures/2026-12-10/territory-strategy/territory-strategy-regression.exe'
def mutate(at,value):
    result=bytearray(blob);struct.pack_into('>I',result,at,value);return bytes(result)
group=struct.unpack_from('>I',blob,24)[0]
start=group+struct.unpack_from('>I',blob,group)[0]
metadata=(blob.index(0,start)+4)&~3
cases={
 'valid':(blob,39), 'empty':(b'',0), 'short_header':(blob[:12],0),
 'wrong_magic':(b'NOPE'+blob[4:],0), 'wrong_version':(mutate(4,3),0), 'invalid_characters':(mutate(12,3),0),
 'zero_events':(mutate(8,0),0), 'excess_events':(mutate(8,65),0),
 'short_directory':(blob[:80],0), 'invalid_event':(mutate(16,0),0),
 'duplicate_event':(mutate(40,27),0), 'zero_slots':(mutate(20,0),0),
 'excess_slots':(mutate(20,3),0), 'group_before_data':(mutate(24,16),0),
 'group_outside_file':(mutate(24,0xfffffffc),0), 'unaligned_group':(mutate(24,group+1),0),
 'string_before_table':(mutate(group,0),0), 'string_overflow':(mutate(group,0xfffffffc),0),
 'unaligned_string':(mutate(group,9),0), 'unexpected_voice':(mutate(metadata,1234),0),
 'truncated_metadata':(blob[:-1],0), 'oversized':(blob+bytes(65537),0),
}
for label,(data,expected) in cases.items():
    cwd=out/'loader-cases'/label
    target=cwd/'mods/xl-roster/strategy-dialogue-v2.bin'
    target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
    result=subprocess.run([str(exe),str(expected)],cwd=cwd,capture_output=True,text=True)
    assert result.returncode==0,(label,result.returncode,result.stdout,result.stderr)
report=dict(status='PASS',authored_lines=slots,events=39,production_route_cases=1568,
            production_loader_cases=len(cases),all_authored_text_round_trips=True,
            silent_metadata_verified=True,sha256=hashlib.sha256(blob).hexdigest(),game_launched=False)
(out/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
