"""Native-renderer smoke adaptation with real SW4 texture121.

Emitter shape/lifetime are an explicit Empires adaptation, not G1FX conversion.
No archive mutation: stage_sw4_smoke.py installs the reviewed candidate.
"""
import hashlib,json,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'offline-xex'))
from xl_roster_inventory import Archive
from prepare_xl_buff_effects import records

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'empires-sw4-ujiyasu/donor/ujiyasu/effects'

def single_texture(bank,index):
    size,table,count,platform=struct.unpack_from('>4I',bank,8)
    assert bank[:8]==b'G1TG0040' and size==len(bank) and table==24 and platform==2
    assert index<count
    start=table+struct.unpack_from('>I',bank,table+index*4)[0]
    end=table+struct.unpack_from('>I',bank,table+(index+1)*4)[0] if index+1<count else len(bank)
    texture=bank[start:end]
    return b'G1TG0040'+struct.pack('>5I',28+len(texture),24,1,2,4)+texture

def prepare():
    texture=single_texture((OUT/'sw4-effect-textures-2317.g1t').read_bytes(),121)
    (OUT/'sw4-smoke.g1t').write_bytes(texture)
    stock=records(Archive('empires').get(2413));effect=bytearray(stock[224])
    assert len(effect)==720 and struct.unpack_from('>I',effect,4)[0]==2
    for i in range(2):
        kind,offset=struct.unpack_from('>II',effect,24+i*8)
        assert kind==0 and struct.unpack_from('>I',effect,offset+16)[0]==31
        struct.pack_into('>I',effect,offset+16,112)
        # Native821B3E10 consumes sprite info+56/60 as base width/height.
        struct.pack_into('>2f',effect,offset+56,16,16)
        struct.pack_into('>2f',effect,offset+64,3,3)
        # Local position and velocity: world anchor is supplied by runtime.
        struct.pack_into('>3f',effect,offset+96,(-20 if i==0 else 20),i*8,0)
        struct.pack_into('>3f',effect,offset+112,0,.15,0)
        struct.pack_into('>4f',effect,offset+256,.35,.15,.75,.22)
    assert effect[:24]==stock[224][:24]
    (OUT/'sw4-smoke.efb').write_bytes(effect)
    report=dict(source_texture='SW4 1ST2317 texture121',source_event='1ST1916 state370/effect411/frame33',
                native_effect=418,native_texture=112,native_template=224,
                particle_behavior='Reference-informed native adaptation: grey stone/dust127 once, then purple mist after15 ticks; 12 puffs, 195-tick clock',
                exact_g1fx_translation=False,elemental_buff_implemented=False,
                texture_sha256=hashlib.sha256(texture).hexdigest(),effect_sha256=hashlib.sha256(effect).hexdigest(),
                installed=False)
    (OUT/'smoke-adaptation.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report))

if __name__=='__main__':prepare()
