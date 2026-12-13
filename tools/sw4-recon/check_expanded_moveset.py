"""Audit every new reference and the native reverse-scan growth/input graph."""
import struct,json
from animation_curves import bundle_clips,G1A
from convert_ujiyasu_body import OUT


def main():
    original=bundle_clips((OUT/'full-moveset-baseline.pac').read_bytes(),'>')
    sections=bundle_clips((OUT/'ujiyasu-expanded-moveset.pac').read_bytes(),'>')
    clips=bundle_clips(sections[0],'>');bank=sections[3]
    ns,na=struct.unpack_from('>2I',bank,8)
    rows=[bank[16+i*32:48+i*32] for i in range(ns)]
    attacks=[bank[16+ns*32+i*48:16+ns*32+(i+1)*48] for i in range(na)]
    auxiliary=bundle_clips((OUT/'ujiyasu-expanded-auxiliary.pac').read_bytes(),'>')
    auxiliary_clips=bundle_clips(auxiliary[0],'>')
    assert len(auxiliary_clips)==16
    def in_motion_bank(animation,flags,auxiliary_count):
        return animation < (auxiliary_count if flags&0x80000000 else len(clips))
    # Regression: the old horse reference was accepted by a made-up129 limit
    # even though motion114's actual auxiliary bank had only15 entries.
    assert not in_motion_bank(18,0x80400004,15)
    assert in_motion_bank(15,0x80400004,16)
    assert len(bank)==16+ns*32+na*48
    for i,r in enumerate(rows):
        assert struct.unpack_from('>H',r)[0]==i
        animation=struct.unpack_from('>H',r,2)[0]
        flags=struct.unpack_from('>I',r,28)[0]
        if animation!=65535:
            # bit30 uses the separately loaded global bank; bit31 selects
            # this motion's own auxiliary bank. Never assume a common size.
            if not flags&0x40000000:
                assert in_motion_bank(animation,flags,len(auxiliary_clips)),(i,animation,hex(flags))
    assert struct.unpack_from('>H',rows[204],2)[0]==15
    assert struct.unpack_from('>I',rows[204],28)[0]&0x80000000
    from stage_ujiyasu_body import DATA,read_entry
    index=(DATA/'LINKDATA_BNS.IDX').read_bytes()
    old_aux=bundle_clips(read_entry(index,1317),'>')
    assert auxiliary_clips[:15]==bundle_clips(old_aux[0],'>')
    assert auxiliary_clips[15]==bundle_clips(bundle_clips(read_entry(index,3560),'>')[0],'>')[18]
    assert auxiliary[1:]==old_aux[1:]
    for i,c in enumerate(clips):
        a=G1A(c);assert 0<a.duration<20
        for bone in a.channels:assert bone<103
    def choose(state,growth,kind):
        # 82127B00 scans backwards, 82127A10 gates bits13..19 by growth+11.
        for a in reversed(attacks):
            input_,prev=struct.unpack_from('>2H',a,36)
            flags,requirements=struct.unpack_from('>2I',a,40)
            if input_!=kind or prev!=state or flags&0x800:continue
            if requirements&0x7f000 and (growth<=0 or not requirements&(1<<(growth+11))):continue
            return struct.unpack_from('>H',a,2)[0]
        return None
    graphs={}
    for growth in range(7):
        chain=[];state=0
        while (target:=choose(state,growth,1)) is not None:
            assert target not in chain,(growth,chain,target)
            assert struct.unpack_from('>H',rows[target],2)[0]!=65535
            chain.append(target);state=target
        expected=4 if growth==0 else 6 if growth<4 else 12
        assert len(chain)==expected,(growth,chain)
        graphs[growth]=chain
    charge=[]
    for state in [0,150,151,152,154,155,160,169,170]:
        selected=choose(state,6,2);assert selected is not None
        charge.append((state,selected))
        if state:
            r=rows[selected]
            a=next(a for a in attacks if struct.unpack_from('>H',a,2)[0]==selected)
            assert struct.unpack_from('>I',r,24)[0]==0x00400004
            assert not struct.unpack_from('>I',a,40)[0]&0x00800000
            assert a[5]<a[6]<254
    for state in (157,158,159,225,226,227,228):assert struct.unpack_from('>H',rows[state],2)[0]==65535
    # The requested normal ring ending is byte-identical, including its attack.
    old=original[3][16+198*32:48+198*32]
    assert rows[198][:2]+rows[198][4:6]+rows[198][8:]==old[:2]+old[4:6]+old[8:]
    assert struct.unpack_from('>H',rows[198],6)[0]==6
    assert attacks[48]==original[3][16+290*32+48*48:16+290*32+49*48]
    # Verify semantic input families as well as slot continuity.175/178 are
    # family1/2 from jump11;197/199 are Musou family4 from ground0.
    for state,kind,previous in [(175,1,11),(178,2,11),(197,4,0),(199,4,0)]:
        a=next(a for a in attacks if struct.unpack_from('>H',a,2)[0]==state)
        assert struct.unpack_from('>2H',a,36)==(kind,previous)
    for state in (197,199,201):assert struct.unpack_from('>H',rows[state],4)[0]==216
    for state in (280,281,282,283,284,285):
        assert struct.unpack_from('>H',rows[state],2)[0]==struct.unpack_from('>H',rows[197],2)[0]
        assert rows[state][4:8]==original[3][20+state*32:24+state*32]
    for state in (175,176,178,179):assert struct.unpack_from('>H',rows[state],4)[0]==(176 if state<178 else 179)
    for state,next_state in [(164,231),(231,232),(232,0),(192,233),(233,234),(234,87)]:
        assert struct.unpack_from('>H',rows[state],4)[0]==next_state
    # Only native True/ultimate ending states have the SW4 finisher.
    report=json.loads((OUT/'expanded-moveset.json').read_text(encoding='utf-8'))
    for state in (200,202):assert next(r for r in report['actions'] if r['state']==state)['sources']==[540,544]
    assert next(r for r in report['actions'] if r['state']==175)['sources']==[349]
    assert next(r for r in report['actions'] if r['state']==203)['sources']==[299]
    assert next(r for r in report['actions'] if r['state']==203)['travel']
    assert all(449 not in r['sources'] for r in report['actions'])
    for state in (216,217,218):
        assert next(r for r in report['actions'] if r['state']==state)['sources']==[509]
        a=next(a for a in attacks if struct.unpack_from('>H',a,2)[0]==state)
        assert a[5:7]==bytes([255,255])
    for state,source_id in [(211,509),(212,510),(213,511)]:
        assert next(r for r in report['actions'] if r['state']==state)['sources']==[source_id]
        assert next(r for r in report['actions'] if r['state']==state)['segment']==[0,35]
        assert struct.unpack_from('>H',rows[state],6)[0]==4
        a=next(a for a in attacks if struct.unpack_from('>H',a,2)[0]==state)
        assert a[5:7]==bytes([255,255]) and a[22:25]==bytes([255,255,255])
        if state in (212,213):
            assert struct.unpack_from('>2H',a,32)==(34,34)
    # Numerical seam test on actual converted clips: detect the original
    #~100-unit hand/cane jump, not merely presence of the chosen clip IDs.
    import numpy as np
    from retarget_ujiyasu_locomotion import target_rig,native_pose
    rig,_=target_rig();seams=[]
    def frame(state,end):
        clip=G1A(clips[struct.unpack_from('>H',rows[state],2)[0]])
        return native_pose(rig,clip,clip.duration if end else 0)
    for left,right in [(211,212),(212,213),(213,212),(212,198)]:
        a,b=frame(left,True),frame(right,False)
        displacement=np.linalg.norm(a[:26,:3,3]-b[:26,:3,3],axis=1)
        assert displacement.max()<5,(left,right,displacement.max())
        seams.append(dict(source=left,target=right,max_joint_jump=float(displacement.max())))
    report['converted_musou_seams']=seams
    assert report['musou_shot_events']==[[212,18],[213,28],[200,120],[202,120]]
    assert report['true_musou_release_frame']==120 and report['dash_travel_scale']==.5
    # Regression: the identified finisher may never leak into a normal loop.
    for action in report['actions']:
        if action['state'] not in (200,202):assert not set(action['sources'])&{539,540}
    dash=next(r for r in report['actions'] if r['state']==174)
    assert dash['sources']==[799] and dash['next']==0 and dash['travel']
    head=next(a for a in attacks if struct.unpack_from('>H',a,2)[0]==163)
    assert head[5:7]==bytes([22,35]) and head[22:25]==bytes([255,255,255])
    assert struct.unpack_from('>H',head,18)[0]==0x0800
    first=next(a for a in attacks if struct.unpack_from('>H',a,2)[0]==164)
    assert first[5:7]==bytes([28,40])
    assert all(not any(s>=799 for s in r['sources']) for r in report['actions'] if r['state']!=174)
    result=dict(growth_chains=graphs,charges=charge,ring_ending='Native event byte-identical; shot recovery and crossfade',musou_seams=seams,
                animations=len(clips),auxiliary_animations=len(auxiliary_clips),states=ns,attacks=na,
                reference_bounds='PASS',horse_bank_regression='PASS',hyper='First animation799 only, isolated dash174')
    (OUT/'expanded-moveset-checks.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
