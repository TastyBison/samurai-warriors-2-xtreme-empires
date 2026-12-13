"""Broader native combat adaptation, excluding SW4 hyper actions.

Keep confirmed first attacks/movement. Build growth branches, donor charges,
air/mounted actions, smoke stance, and a repeatable Musou chain. Source event
and projectile formats are not compatible: native physical records are used.
"""
import hashlib,json,struct,sys
import numpy as np
from retarget_ujiyasu_locomotion import *
from stage_ujiyasu_body import DATA,read_entry
from ujiyasu_dash_settings import DASH_TRAVEL_SCALE
sys.path.insert(0,str(ROOT/'tools/offline-xex'))
from xl_roster_inventory import Archive as NativeArchive


def main():
    baseline=OUT/'full-moveset-baseline.pac'
    if not baseline.exists():baseline.write_bytes(read_entry((DATA/'LINKDATA_BNS.IDX').read_bytes(),3633))
    original=baseline.read_bytes();sections=bundle_clips(original,'>');clips=bundle_clips(sections[0],'>')
    control=bytearray(sections[3]);states,na=struct.unpack_from('>2I',control,8);assert (states,na)==(290,140)
    rows=[bytearray(control[16+i*32:48+i*32]) for i in range(states)]
    attacks=[bytearray(control[16+states*32+i*48:16+states*32+(i+1)*48]) for i in range(na)]
    source=bundle_clips((OUT/'source-motion1670.bundle').read_bytes())
    rig,tbind=target_rig();body=(OUT.parent/'source-body.bundle').read_bytes()
    skel=next(c for c in summarize(body)['models'][0]['chunks'] if c['tag']=='G1MS')
    sbind=bind_worlds(body,skel,'<',False);scale=tbind[0,1,3]/sbind[1,1,3]
    ground=json.loads((OUT/'locomotion-conversion.json').read_text(encoding='utf-8'))['clips']['0']['ground_correction']
    report=[];travel={};native=NativeArchive('empires')
    sword=bundle_clips(native.get(1312),'>');swordclips=bundle_clips(sword[0],'>')
    cached={}
    def convert(source_ids,template=129,moving=True,segment=None,duration_override=None):
        key=(tuple(source_ids),template,segment,duration_override)
        if key in cached:return cached[key]
        parts=[G2A(source[i]) for i in source_ids];samples={i:[] for i in MAP};positions=[];boundary=0
        if segment is not None:
            assert len(parts)==1
            class Slice:
                def __init__(self,base,begin,end):self.base,self.begin,self.frames=base,begin,end-begin
                def sample(self,bone,opcode,frame):return self.base.sample(bone,opcode,frame+self.begin)
            parts=[Slice(parts[0],*segment)]
        for part in parts:
            start=part.sample(1,1,0)[[0,2]]*scale
            offset=positions[-1].copy() if positions else np.zeros(2)
            for frame in range(part.frames+1):
                if boundary and frame==0:continue
                local,_=retarget(rig,tbind,sbind,part,frame)
                for i in MAP:
                    q=matrix_quaternion(local[i,:3,:3])
                    if samples[i] and np.dot(samples[i][-1][:4],q)<0:q=-q
                    v=np.r_[q,local[i,:3,3]] if i in (0,20) else q
                    if i==0:v[5]+=ground
                    samples[i].append(v)
                p=part.sample(1,1,frame)[[0,2]]*scale
                positions.append(p-start+offset)
            boundary+=part.frames
        duration=boundary/60 if duration_override is None else duration_override
        blob=write_g1a(clips[template],samples,duration);index=len(clips);clips.append(blob)
        decoded=G1A(blob);assert set(decoded.channels)==set(G1A(clips[template]).channels)
        for i,values in samples.items():
            for j in np.linspace(0,len(values)-1,17).round().astype(int):
                actual=decoded.sample(i,j/(len(values)-1)*duration)
                assert np.max(abs(actual['rotation']-values[j][:4]))<.001
                if i in (0,20):assert np.max(abs(actual['translation']-values[j][4:]))<.001
        positions=np.array(positions)
        # Locate the main swing, excluding startup and the final recovery.
        speed=np.linalg.norm(np.diff(positions,axis=0),axis=1)
        peak=int(np.argmax(speed[:max(2,int(len(speed)*.7))])) if len(speed) else 10
        # A motion's weapon swing can be faster than its hip. Use cane tip too.
        tip=[]
        if len(parts)==1:
            sr=skeleton()
            for f in range(parts[0].frames+1):tip.append(pose(sr,parts[0],f)[21]@np.array([11.6,0,110,1]))
            velocity=np.linalg.norm(np.diff(np.array(tip)[:,:3],axis=0),axis=1)
            if len(velocity)>4:
                lo=max(2,int(len(velocity)*.08));hi=max(lo+1,int(len(velocity)*.65))
                peak=int(np.argmax(velocity[lo:hi])+lo)
            else:peak=0
        active=(max(1,peak-4),min(boundary-1,peak+5))
        value=(index,duration,positions,active);cached[key]=value;return value
    def attack_for(state):
        found=[i for i,a in enumerate(attacks) if struct.unpack_from('>H',a,2)[0]==state]
        if found:return found[-1]
        a=bytearray(attacks[0]);i=len(attacks);attacks.append(a)
        struct.pack_into('>2H',a,0,i,state);return i
    def assign(state,ids,previous=None,kind=None,growth=0,ending=False,next_state=None,moving=True,damage=True,template=150,segment=None):
        animation,duration,positions,active=convert(ids,segment=segment)
        row=bytearray(rows[template])
        if next_state is None:next_state=struct.unpack_from('>H',row,4)[0] if previous is None else 0
        blend=struct.unpack_from('>H',row,6)[0] if previous is None else 0
        struct.pack_into('>4H',row,0,state,animation,next_state,blend)
        # Every new clip is in the private bank. Shared/common-bank bit31
        # must not send its appended index into the small common clip table.
        struct.pack_into('>I',row,28,struct.unpack_from('>I',row,28)[0]&0x7fffffff)
        struct.pack_into('>I',row,20,0);row[12:16]=bytes([0,255,0,255])
        rows[state]=row
        if previous is not None:
            struct.pack_into('>I',row,24,0x00500000 if ending else 0x00400004)
            struct.pack_into('>I',row,28,0)
        i=attack_for(state);a=attacks[i]
        if previous is not None:
            a[:]=attacks[3] if kind==2 else attacks[0]
            struct.pack_into('>2H',a,0,i,state)
            struct.pack_into('>2H',a,36,kind,previous)
            struct.pack_into('>I',a,40,0x00800122 if kind==2 else 0x00000202)
            struct.pack_into('>I',a,44,(0x23000000 if kind==2 else 0x22000000 if ending else 0x02000000)|growth)
            if kind==2:
                # Use the real native C2 action contract, not normal-finisher
                # flags. In particular bit0x00800000 terminates at hit-end,
                # which can discard a donor charge before its visible swing.
                a[:]=control[16+states*32+14*48:16+states*32+15*48]
                struct.pack_into('>2H',a,0,i,state)
                struct.pack_into('>2H',a,36,kind,previous)
                struct.pack_into('>I',a,44,0x03000000|growth)
                struct.pack_into('>I',row,24,0x00400004)
                struct.pack_into('>I',row,28,0)
        if damage:
            a[5],a[6]=min(254,active[0]),min(254,active[1]);a[24]=255
            a[22:24]=bytes([255,255]);a[32]=a[6];a[34]=255 if ending else a[6]
        else:a[5:7]=b'\xff\xff';a[24]=255
        if moving:travel[state]=(duration,positions)
        report.append(dict(state=state,sources=list(ids),animation=animation,duration=duration,active=active,
                           input=kind,previous=previous,next=next_state,travel=moving,segment=segment))
        return animation
    # Keep the confirmed opening, and select its regular fourth-hit branch
    # once growth unlocks the longer chain.
    rows[154]=bytearray(rows[153]);struct.pack_into('>H',rows[154],0,154)
    a=attacks[4];a[:]=attacks[3];struct.pack_into('>2H',a,0,4,154)
    struct.pack_into('>I',a,44,0x0203f000)
    struct.pack_into('>I',rows[154],24,0x00400004)
    for state,ids,prev,growth,end in [(155,[153],154,0x3f000,False),(156,[154],155,0x7000,True),
        (160,[154],155,0x38000,False),(169,[155],160,0x38000,False),(170,[156],169,0x38000,False),
        (171,[157],170,0x38000,False),(172,[158],171,0x38000,False),(173,[159],172,0x38000,False),
        (229,[160,161],173,0x38000,True)]:
        assign(state,ids,prev,1,growth,end)
    # Remove obsolete spear-only continuation branches from the scan table.
    for state in (157,158,159,225,226,227,228):
        struct.pack_into('>H',rows[state],2,65535)
        a=attacks[attack_for(state)];struct.pack_into('>2H',a,36,65535,65535)
    # Standalone Y stays a generic sword charge, as requested. It uses a
    # separate clip so it cannot overwrite donor normals sharing old indices.
    swordrow=sword[3][16+161*32:48+161*32];swordanim=struct.unpack_from('>H',swordrow,2)[0]
    index=len(clips);clips.append(swordclips[swordanim]);rows[161]=bytearray(rows[150])
    struct.pack_into('>4H',rows[161],0,161,index,0,0)
    a=attacks[11];a[:]=attacks[3];struct.pack_into('>2H',a,0,11,161)
    struct.pack_into('>2H',a,36,2,0);struct.pack_into('>I',a,44,0x23000000)
    a[5:7]=bytes([8,16]);a[24]=255
    for state,ids,prev,growth in [(162,[209],150,0),(163,[219],151,0),(164,[229,230,231],152,0),
        (165,[239],154,0x3e000),(166,[249],155,0x3c000),(167,[259],160,0x30000),
        (168,[270],169,0x20000),(230,[279],170,0x20000)]:
        assign(state,ids,prev,2,growth,True)
    # Give C4's three motions separate native hit records. A single long
    # record would keep the same per-target hit cache throughout all phases.
    assign(164,[229],152,2,0,False,next_state=231)
    struct.pack_into('>I',attacks[14],44,0x03000000)
    assign(231,[230],164,0,0,False,next_state=232)
    assign(232,[231],231,0,0,True)
    # C3 is a headbutt: retain the body-impact damage profile, but enable
    # only native head contact (mask bit11 -> bone11). XL285/254 proved to
    # launch a visible travelling effect, so it is not suitable here.
    live_index=(DATA/'LINKDATA_BNS.IDX').read_bytes()
    katsuie=bundle_clips(read_entry(live_index,1384),'>')[3]
    kn,ka=struct.unpack_from('>2I',katsuie,8)
    head=next(katsuie[16+kn*32+i*48:16+kn*32+(i+1)*48] for i in range(ka)
              if katsuie[16+kn*32+i*48+24]==254)
    a=attacks[attack_for(163)];a[4:36]=head[4:36]
    a[5:7]=bytes([22,35]);a[22:25]=bytes([255,255,255]);a[32]=35;a[34]=255
    struct.pack_into('>H',a,18,0x0800)
    # C4's first swing happens late in its41-frame source clip. The generic
    # cane-tip peak heuristic selected startup; later two phases were correct.
    a=attacks[attack_for(164)];a[5:7]=bytes([28,40]);a[32]=40;a[34]=40
    # SW4 has no separate sprint attack. User selected its first hyper clip
    # (source action440/animation799) as a single native dash attack.
    assign(174,[799],moving=True,template=174,next_state=0)
    dash_duration,dash_points=travel[174]
    travel[174]=(dash_duration,dash_points*DASH_TRAVEL_SCALE)
    # States175..180 are AIR attack / fall / landing phases (input from11),
    # not Musou. Preserve their existing physics and loop/landing routing.
    for state,ids,segment in [(175,[349],(0,45)),(176,[349],(45,46)),(177,[349],(46,71)),
                              (178,[359],(0,10)),(179,[359],(10,11)),(180,[359],(11,24))]:
        assign(state,ids,moving=False,damage=state in (175,180),template=state,segment=segment)
    # Retain the native landing impact/projectile semantics for air charge.
    attacks[30][:]=control[16+states*32+30*48:16+states*32+31*48]
    # Actual Musou entries use input family4 from ground0; the attack loops
    #216..218 are native continuations of197/199/201. Normal ending198 stays.
    for state in (197,199,201,280,281,282,283,284,285):
        assign(state,[499],moving=False,damage=False,template=state)
        i=attack_for(state);attacks[i][:]=control[16+states*32+i*48:16+states*32+(i+1)*48]
    for state in (216,217,218):
        assign(state,[509],moving=True,template=state,segment=(0,35))
        i=attack_for(state);a=attacks[i]
        a[:]=control[16+states*32+i*48:16+states*32+(i+1)*48]
        # Gunfire uses explicit owned explosion pulses in the runtime, rather
        # than applying a sword-shaped contact volume throughout the pose.
        a[5:7]=bytes([255,255]);a[22:24]=bytes([255,255]);a[24]=255
    # Live trace:197 ->216 (3 frames) ->211 ->212 <->213 ->198.
    #216..218 are short bridges; the sustained native Musou runs in211..213.
    # SW4's repeatable chain is509/510/511 (source242..258). The user
    # identified539/540 as the finisher; do not use those for these loops.
    for state,source_id in [(211,509),(212,510),(213,511)]:
        assign(state,[source_id],moving=True,damage=False,template=state,segment=(0,35))
        struct.pack_into('>H',rows[state],6,4) # native crossfade duration,8211AEC8
        i=attack_for(state);a=attacks[i]
        a[:]=control[16+states*32+i*48:16+states*32+(i+1)*48]
        a[5:7]=bytes([255,255]);a[22:24]=bytes([255,255]);a[24]=255
        if state in (212,213):
            # Native821368F0 reads a HALFWORD at34 as the Musou exit/loop
            # boundary. The authored shot joins the next clip at35; the full
            #71/76-frame files include a return-to-ready tail, causing snaps.
            last=34
            struct.pack_into('>2H',a,32,last,last)
    for state in (200,202):
        # Already in the active Musou pose: omit539's135-frame setup so the
        # finishing attack540 starts directly, followed by recovery544.
        assign(state,[540,544],moving=True,damage=False,template=state)
        struct.pack_into('>H',rows[state],6,6)
        i=attack_for(state);a=attacks[i]
        a[:]=control[16+states*32+i*48:16+states*32+(i+1)*48]
        a[5:7]=bytes([255,255]);a[22:24]=bytes([255,255]);a[24]=255
    # Keep normal ending198's ring projectile15 and all state behavior, but
    # Recover from the repeating shot using its own authored tail, rather
    # than544's kneeling finisher recovery. Keep the native ring event.
    animation=assign(198,[510],moving=False,damage=False,template=198,segment=(35,71))
    rows[198]=bytearray(control[16+198*32:48+198*32])
    struct.pack_into('>H',rows[198],2,animation)
    struct.pack_into('>H',rows[198],6,6)
    attacks[48][:]=control[16+states*32+48*48:16+states*32+49*48]
    for state,ids in [(181,[399]),(182,[400]),(183,[401]),(184,[402]),(185,[402]),
        (190,[409]),(191,[419]),(192,[429,430,431]),(186,[402]),(187,[402]),(188,[402]),(189,[402])]:
        assign(state,ids,moving=False,template=state)
    assign(192,[429],moving=False,template=192,next_state=233)
    for state,source_id,previous,next_state in [(233,430,192,234),(234,431,233,87)]:
        assign(state,[source_id],moving=False,template=192,next_state=next_state)
        i=attack_for(state);a=attacks[i];a[:]=attacks[42]
        struct.pack_into('>2H',a,0,i,state);struct.pack_into('>2H',a,36,0,previous)
        row=report[-1];a[5]=min(254,row['active'][0]);a[6]=min(254,row['active'][1])
    for state,ids in [(193,[529]),(195,[529]),(214,[534]),(215,[534])]:
        assign(state,ids,moving=False,template=state)
    # Known native air controls177? Actual air attacks are187? Use native
    # attack records whose required previous state is11 (jump), avoiding guesses.
    for i,a in enumerate(attacks[:140]):
        state=struct.unpack_from('>H',a,2)[0];kind,prev=struct.unpack_from('>2H',a,36)
        if prev==11 and kind in (1,2) and state not in (175,178):
            assign(state,[349 if kind==1 else 359],moving=False,template=state)
    #449 is the deadlock victory animation (user-confirmed), not his special.
    #299 is the standalone unique action adjacent to the charge bank.
    #Its smoke/element effect is still a separate port and needs live checking.
    assign(203,[299],moving=True,damage=False,template=203)
    # R1+Y uses the proven imported native Call Horse record from Toshiie.
    idx=(DATA/'LINKDATA_BNS.IDX').read_bytes();horse=bundle_clips(read_entry(idx,3559),'>')[3]
    horsecount,=struct.unpack_from('>I',horse,8)
    rows[204]=bytearray(horse[16+204*32:48+204*32])
    # This is Toshiie's AUXILIARY clip18, not a global common clip. Ujiyasu's
    # native auxiliary1317 has only15 clips: inheriting index18 reads beyond
    # its runtime descriptor allocation. Give114 a private auxiliary bank.
    assert struct.unpack_from('>H',rows[204],2)[0]==18
    assert struct.unpack_from('>I',rows[204],28)[0]&0x80000000
    auxiliary=bundle_clips(read_entry(idx,1317),'>')
    auxiliary_clips=bundle_clips(auxiliary[0],'>')
    assert len(auxiliary_clips)==15
    toshiie_auxiliary=bundle_clips(read_entry(idx,3560),'>')
    horse_clip=bundle_clips(toshiie_auxiliary[0],'>')[18]
    struct.pack_into('>H',rows[204],2,len(auxiliary_clips))
    auxiliary_clips.append(horse_clip)
    auxiliary[0]=pack_bundle(auxiliary_clips)
    (OUT/'ujiyasu-expanded-auxiliary.pac').write_bytes(pack_bundle(auxiliary))
    attacks[54]=bytearray(horse[16+horsecount*32+54*48:16+horsecount*32+55*48])
    # Finish the shared movement/defence poses without changing their native
    # durations. Otherwise guarding or jumping can reintroduce spear handling.
    for i in range(6,23):
        if source[i]:
            duration=G1A(clips[i]).duration
            new_index,_,_,_=convert([i],duration_override=duration)
            clips[i]=clips[new_index]
    # All private/custom state and animation references must be valid.
    for i,row in enumerate(rows):
        clip=struct.unpack_from('>H',row,2)[0]
        assert clip==65535 or clip<len(clips)
    for i,a in enumerate(attacks):
        assert struct.unpack_from('>H',a)[0]==i
        assert struct.unpack_from('>H',a,2)[0]<states
    header=bytearray(control[:16]);struct.pack_into('>I',header,12,len(attacks))
    sections[3]=bytes(header)+b''.join(rows)+b''.join(attacks)
    sections[1]=sections[2]=sections[3]
    sections[0]=pack_bundle(clips);result=pack_bundle(sections)
    check=bundle_clips(result,'>');assert len(bundle_clips(check[0],'>'))==len(clips)
    original_ring=control[16+198*32:48+198*32]
    assert rows[198][:2]+rows[198][4:6]+rows[198][8:]==original_ring[:2]+original_ring[4:6]+original_ring[8:]
    assert all(clips[i]==bundle_clips(bundle_clips(original,'>')[0],'>')[i] for i in [0,1,2,3,4,5,129,130,131,132])
    (OUT/'ujiyasu-expanded-moveset.pac').write_bytes(result)
    # Preserve the four confirmed time-warped travel curves, and clone N4's
    # curve for its growth branch154. Then append the new donor-timed curves.
    prior=(OUT/'sw4-root-motion.bin').read_bytes();at=12;oldtravel={}
    for _ in range(4):
        state,n,d=struct.unpack_from('>2Hf',prior,at);at+=8
        oldtravel[state]=(d,np.frombuffer(prior,dtype='>f4',count=n*2,offset=at).reshape(n,2));at+=n*8
    oldtravel[154]=oldtravel[153];travel={**oldtravel,**travel}
    output=bytearray(b'SWRM'+struct.pack('>2I',2,len(travel)))
    for state,(duration,points) in sorted(travel.items()):
        output+=struct.pack('>2Hf',state,len(points),duration)+np.asarray(points,dtype='>f4').tobytes()
    (OUT/'sw4-expanded-root-motion.bin').write_bytes(output)
    result_report=dict(actions=report,animations=len(clips),states=states,attack_records=len(attacks),
                       normal_ring_state198='Native ring event unchanged; shot510 recovery35..71, six-frame crossfade',true_finisher_states=[200,202],
                       musou_loop_segment=[0,35],
                       musou_loop=[509,510,511],musou_sustained_states=[211,212,213],
                       true_musou_finisher=[540,544],true_musou_release_frame=120,
                       musou_shot_events=[[212,18],[213,28],[200,120],[202,120]],
                       hyper='First animation799 only, isolated dash174',
                       dash_travel_scale=DASH_TRAVEL_SCALE,
                       limitations=['Native physical damage/effects adapted; SW4 projectile/effect records are not yet converted',
                                    'R1 smoke animation only: persistent cloud and elemental zone pending',
                                    'Blade/sheath remain together; independent weapon rig animation pending',
                                    'Normal menu chart retains native dimensions; extended inputs need live checking'],
                       sha256=hashlib.sha256(result).hexdigest())
    (OUT/'expanded-moveset.json').write_text(json.dumps(result_report,indent=2),encoding='utf-8')
    print('Converted actions',len(report),'animations',len(clips),'attacks',len(attacks),'travel',len(travel),flush=True)


if __name__=='__main__':main()
