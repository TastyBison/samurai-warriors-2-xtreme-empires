"""Convert spear-era transitions and export donor attack travel separately."""
import json,struct
import numpy as np
from retarget_ujiyasu_locomotion import *
from stage_ujiyasu_body import DATA,read_entry


def main():
    index=(DATA/'LINKDATA_BNS.IDX').read_bytes();backup=OUT/'movement-baseline-motion.pac'
    if not backup.exists():backup.write_bytes(read_entry(index,3633))
    original=backup.read_bytes();sections=bundle_clips(original,'>');clips=bundle_clips(sections[0],'>');before=list(clips)
    sourceclips=bundle_clips((OUT/'source-motion1670.bundle').read_bytes())
    rig,tbind=target_rig();sourcebody=(OUT.parent/'source-body.bundle').read_bytes()
    skel=next(c for c in summarize(sourcebody)['models'][0]['chunks'] if c['tag']=='G1MS')
    sbind=bind_worlds(sourcebody,skel,'<',False)
    ground=json.loads((OUT/'locomotion-conversion.json').read_text(encoding='utf-8'))['clips']['0']['ground_correction']
    for i in range(1,5):
        host=G1A(before[i]);source=G2A(sourceclips[i]);samples={k:[] for k in MAP}
        for f in np.linspace(0,source.frames,source.frames+1):
            local,_=retarget(rig,tbind,sbind,source,f)
            for k in MAP:
                q=matrix_quaternion(local[k,:3,:3])
                if samples[k] and np.dot(samples[k][-1][:4],q)<0:q=-q
                v=np.r_[q,local[k,:3,3]] if k in (0,20) else q
                if k==0:v[5]+=ground
                samples[k].append(v)
        clips[i]=write_g1a(before[i],samples,host.duration)
        decoded=G1A(clips[i])
        for k,values in samples.items():
            for j in range(len(values)):
                t=j/(len(values)-1)*host.duration;actual=decoded.sample(k,t)
                assert np.max(abs(actual['rotation']-values[j][:4]))<.0001
                if k in (0,20):assert np.max(abs(actual['translation']-values[j][4:]))<.0001
    assert [i for i in range(len(clips)) if clips[i]!=before[i]]==[1,2,3,4]
    sections[0]=pack_bundle(clips);result=pack_bundle(sections)
    assert bundle_clips(result,'>')[1:]==bundle_clips(original,'>')[1:]
    (OUT/'ujiyasu-motion-fixes.pac').write_bytes(result)
    # Retain exactly the same time warp as the confirmed attack animation.
    report=json.loads((OUT/'normal-attacks-conversion.json').read_text(encoding='utf-8'))
    travel=bytearray(b'SWRM'+struct.pack('>2I',1,4));audit=[]
    scale=tbind[0,1,3]/sbind[1,1,3]
    for row in report['attacks']:
        source=G2A(sourceclips[row['source_clip']]);duration=row['native_duration'];n=round(duration*60)+1
        contact=sum(row['native_contact_window'])/2/60
        times=np.linspace(0,duration,n)
        frames=np.interp(times,[0,contact,duration],[0,row['estimated_donor_strike_frame'],source.frames])
        positions=np.array([source.sample(1,1,f)[[0,2]] for f in frames])*scale
        positions-=positions[0]
        assert np.isfinite(positions).all() and np.max(np.linalg.norm(np.diff(positions,axis=0),axis=1))<30
        travel+=struct.pack('>2Hf',row['state'],n,duration)+positions.astype('>f4').tobytes()
        audit.append(dict(state=row['state'],samples=n,total_xz=positions[-1].tolist(),
                          max_step=float(np.linalg.norm(np.diff(positions,axis=0),axis=1).max())))
    (OUT/'sw4-root-motion.bin').write_bytes(travel)
    (OUT/'movement-fixes.json').write_text(json.dumps(dict(transitions=[1,2,3,4],travel=audit),indent=2),encoding='utf-8')
    print(json.dumps(audit,indent=2))


if __name__=='__main__':main()
