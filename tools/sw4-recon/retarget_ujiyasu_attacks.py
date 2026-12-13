"""First donor combat slice: N1..N4 animations on private motion114.

Preserve native combo/state/hit data, resample donor motion around the stock
strike window, and retain host ownership of actor travel. No hyper clips.
"""
import json
import struct
import hashlib
import numpy as np
from PIL import Image,ImageDraw
from animation_curves import G1A,G2A,bundle_clips,write_g1a
from retarget_ujiyasu_locomotion import (
    ROOT,OUT,MAP,target_rig,bind_worlds,summarize,skeleton,pose,retarget,
    matrix_quaternion,native_pose,pack_bundle)
from stage_ujiyasu_body import DATA,read_entry


def main():
    current=(DATA/'LINKDATA_BNS.IDX').read_bytes()
    baseline=OUT/'attacks-baseline-motion.pac'
    if not baseline.exists():baseline.write_bytes(read_entry(current,3633))
    original=baseline.read_bytes();sections=bundle_clips(original,'>')
    clips=bundle_clips(sections[0],'>');before=list(clips)
    sources=bundle_clips((OUT/'source-motion1670.bundle').read_bytes())
    rig,tbind=target_rig();sourcebody=(OUT.parent/'source-body.bundle').read_bytes()
    skel=next(c for c in summarize(sourcebody)['models'][0]['chunks'] if c['tag']=='G1MS')
    sbind=bind_worlds(sourcebody,skel,'<',False);source_rig=skeleton()
    ground=json.loads((OUT/'locomotion-conversion.json').read_text(encoding='utf-8'))['clips']['0']['ground_correction']
    states,attackcount=struct.unpack_from('>2I',sections[3],8)
    assert (states,attackcount)==(290,140)
    report=[];preview=Image.new('RGB',(1200,4*260),'white');draw=ImageDraw.Draw(preview)
    for number,(source_index,target_index) in enumerate(zip(range(149,153),range(129,133))):
        state=150+number;record=sections[3][16+state*32:48+state*32]
        assert struct.unpack_from('>H',record,2)[0]==target_index
        attack=sections[3][16+states*32+number*48:16+states*32+(number+1)*48]
        assert struct.unpack_from('>H',attack,2)[0]==state
        host=G1A(before[target_index]);source=G2A(sources[source_index])
        # Native attack bytes5/6 are the active contact window (60Hz ticks).
        start,end=attack[5:7];assert 0<start<end<host.duration*60
        # Estimate the first committed swing from donor cane-tip velocity.
        tip=np.array([11.6,0,110,1.]);path=[]
        for frame in range(source.frames+1):path.append(pose(source_rig,source,frame)[21]@tip)
        speed=np.linalg.norm(np.diff(np.array(path)[:,:3],axis=0),axis=1)
        lower=max(2,int(source.frames*.08));upper=max(lower+1,int(source.frames*.55))
        strike=int(np.argmax(speed[lower:upper])+lower)+.5
        contact=(start+end)/2/60
        n=int(round(host.duration*60))+1;times=np.linspace(0,host.duration,n)
        frames=np.interp(times,[0,contact,host.duration],[0,strike,source.frames])
        samples={i:[] for i in MAP}
        for frame in frames:
            local,_=retarget(rig,tbind,sbind,source,frame)
            for i in MAP:
                q=matrix_quaternion(local[i,:3,:3])
                if samples[i] and np.dot(samples[i][-1][:4],q)<0:q=-q
                v=np.r_[q,local[i,:3,3]] if i in (0,20) else q
                if i==0:v[5]+=ground
                samples[i].append(v)
        clips[target_index]=write_g1a(before[target_index],samples,host.duration)
        decoded=G1A(clips[target_index]);error=0.
        for f in np.linspace(0,n-1,25):
            j=int(round(f));t=times[j]
            for i,values in samples.items():
                v=decoded.sample(i,t);expected=values[j]
                error=max(error,float(np.max(abs(v['rotation']-expected[:4]))))
                assert .999<np.linalg.norm(v['rotation'])<1.001
                if i in (0,20):error=max(error,float(np.max(abs(v['translation']-expected[4:]))))
                if i==0:assert abs(v['translation'][0])+abs(v['translation'][2])<1e-6
        assert error<.0001
        assert set(decoded.channels)==set(host.channels)
        for col,fraction in enumerate((0,.2,.4,.6,.8)):
            world=native_pose(rig,decoded,fraction*host.duration);points=world[:,:3,3]
            def xy(p):return (col*240+120+(p[0]+p[2]*.4)*.8,number*260+230-p[1])
            for chain in [[11,10,9,8,0,1],[19,17,15,13,9,12,14,16,18],[1,3,5,7,25],[1,2,4,6,24]]:
                draw.line([xy(points[i]) for i in chain],fill='black',width=3)
            cane=np.array([[0,0,0,1],[110,0,0,1]])@world[20].T
            draw.line([xy(p) for p in cane],fill=(160,70,10),width=4)
            draw.text((col*240+5,number*260+238),f'N{number+1} SW4:{source_index} t={fraction}',fill='black')
        report.append(dict(attack=f'N{number+1}',source_clip=source_index,native_clip=target_index,
                           state=state,source_frames=source.frames,native_duration=host.duration,
                           native_contact_window=[start,end],estimated_donor_strike_frame=strike,
                           roundtrip_max_error=error))
    assert [i for i in range(len(clips)) if clips[i]!=before[i]]==list(range(129,133))
    sections[0]=pack_bundle(clips);result=pack_bundle(sections)
    verified=bundle_clips(result,'>');assert verified[1:]==bundle_clips(original,'>')[1:]
    vc=bundle_clips(verified[0],'>')
    assert all(vc[i]==before[i] for i in range(len(vc)) if i not in range(129,133))
    (OUT/'ujiyasu-normal-attacks.pac').write_bytes(result)
    preview.save(OUT/'retargeted-normal-attacks.png')
    result_report=dict(attacks=report,changed_clips=list(range(129,133)),
                       controls='All native state/attack records unchanged',
                       travel='Animation root X/Z zero; existing host movement retained',
                       limitations=['Only opening four normal attacks converted',
                                    'Contact alignment uses donor cane-tip speed; confirm live',
                                    'Native attack damage, effects and recovery timings retained',
                                    'Blade and sheath remain together; charge/special/hyper clips not imported'],
                       sha256=hashlib.sha256(result).hexdigest())
    (OUT/'normal-attacks-conversion.json').write_text(json.dumps(result_report,indent=2),encoding='utf-8')
    print(json.dumps(result_report,indent=2))


if __name__=='__main__':main()
