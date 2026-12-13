"""Isolated idle/run trial: G2A to native G1A on body32's driver rig.

No combat clips, state records, root travel, weapon or other officers changed.
Source motion1670 follows donor body2859's ordinal38; identity remains a live
test item. Keep all inputs and conversion evidence for an easy rollback.
"""
import json
import struct
import hashlib
import numpy as np
from PIL import Image,ImageDraw
from animation_curves import G1A,G2A,bundle_clips,write_g1a
from preview_locomotion import skeleton,pose,rotation
from convert_ujiyasu_body import ROOT,OUT,bind_worlds
from sw4_archive import Archive,SOURCE,g1m_chunks,summarize

MAP={0:1,1:2,2:4,3:3,4:6,5:5,6:8,7:7,8:9,9:10,10:11,11:12,20:21,
     12:14,13:13,14:16,15:15,16:18,17:17,18:20,19:19,24:26,25:25}


def target_rig():
    data=(ROOT/'tools/sw4-recon/target-reference/1801.bin').read_bytes()
    skel=next(c for c in g1m_chunks(data) if c['tag']=='G1MS')
    begin=skel['offset'];offset,=struct.unpack_from('>I',data,begin+12)
    rig=[]
    for i in range(103):
        at=begin+offset+i*48
        q=np.array(struct.unpack_from('>4f',data,at+16))
        m=np.eye(4);m[:3,:3]=rotation(q);m[:3,3]=struct.unpack_from('>3f',data,at+32)
        rig.append((struct.unpack_from('>I',data,at+12)[0],m))
    return rig,bind_worlds(data,skel,'>',True)


def matrix_quaternion(matrix):
    # Symmetric eigensystem avoids numerical issues at 180 degree rotations.
    u,_,vh=np.linalg.svd(matrix);r=u@vh
    assert np.linalg.det(r)>0 and np.max(abs(r-matrix))<.001
    m00,m01,m02=r[0];m10,m11,m12=r[1];m20,m21,m22=r[2]
    k=np.array([[m00-m11-m22,m01+m10,m02+m20,m21-m12],
                [m01+m10,m11-m00-m22,m12+m21,m02-m20],
                [m02+m20,m12+m21,m22-m00-m11,m10-m01],
                [m21-m12,m02-m20,m10-m01,m00+m11+m22]])/3
    _,v=np.linalg.eigh(k);q=v[:,-1]
    assert np.max(abs(rotation(q)-r))<1e-5
    return q


def worlds(rig,locals_):
    cache={}
    def get(i):
        if i not in cache:
            p=rig[i][0];cache[i]=locals_[i] if p==0xffffffff else get(p)@locals_[i]
        return cache[i]
    return np.array([get(i) for i in range(len(rig))])


def native_pose(rig,clip,t):
    local=[]
    for i,(_,bind) in enumerate(rig):
        m=bind.copy();sample=clip.sample(i,t)
        if sample:
            if sample['rotation'] is not None:m[:3,:3]=rotation(sample['rotation'])
            if sample['translation'] is not None:m[:3,3]=sample['translation']
        local.append(m)
    return worlds(rig,local)


def retarget(rig,tbind,sbind,source,frame):
    sworld=pose(skeleton(),source,frame);desired={};local={};world={}
    for t,s in MAP.items():
        desired[t]=sworld[s,:3,:3]@sbind[s,:3,:3].T@tbind[t,:3,:3]
    from convert_ujiyasu_cane import ROTATION
    # The source weapon uses Z; converted native geometry uses X. Cancel the
    # geometry rotation at the attachment, preserving the donor cane pose.
    desired[20]=sworld[21,:3,:3]@ROTATION.T
    ratio=tbind[0,1,3]/sbind[1,1,3]
    def get(i):
        if i not in world:
            parent,bind=rig[i];pw=np.eye(4) if parent==0xffffffff else get(parent)
            m=bind.copy()
            if i in desired:m[:3,:3]=pw[:3,:3].T@desired[i]
            if i==0:
                # In-place animation: actor movement remains owned by Empires.
                m[:3,3]=[0,sworld[1,1,3]*ratio,0]
            if i==20:
                anchor=get(18)[:3,3]+(sworld[21,:3,3]-sworld[20,:3,3])*ratio
                m[:3,3]=pw[:3,:3].T@(anchor-pw[:3,3])
            local[i]=m;world[i]=pw@m
        return world[i]
    for i in range(len(rig)):get(i)
    return np.array([local[i] for i in range(len(rig))]),np.array([world[i] for i in range(len(rig))])


def pack_bundle(blobs):
    output=bytearray(4+4*len(blobs));struct.pack_into('>I',output,0,len(blobs))
    output.extend(bytes((-len(output))%16))
    # Preserve empty entries; duplicate sections are allowed to be independent.
    for i,blob in enumerate(blobs):
        if blob:
            struct.pack_into('>I',output,4+4*i,len(output));output.extend(blob)
            output.extend(bytes((-len(output))%16))
    return bytes(output)


def main():
    baseline=(ROOT/'tools/sw4-recon/target-reference/1316.bin').read_bytes()
    sections=bundle_clips(baseline,'>');clips=bundle_clips(sections[0],'>');old=list(clips)
    donor=Archive(SOURCE/'LINKDATA_1ST.BIN').get(1670)
    sourceclips=bundle_clips(donor)
    (OUT/'source-motion1670.bundle').write_bytes(donor)
    rig,tbind=target_rig();data=(ROOT/'empires-sw4-ujiyasu/donor/ujiyasu/source-body.bundle').read_bytes()
    skel=next(c for c in summarize(data)['models'][0]['chunks'] if c['tag']=='G1MS')
    sbind=bind_worlds(data,skel,'<',False)
    report={};preview=Image.new('RGB',(1000,560),'white');d=ImageDraw.Draw(preview)
    for row,index in enumerate((0,5)):
        source=G2A(sourceclips[index]);host=G1A(old[index]);n=max(2,source.frames+1)
        samples={i:[] for i in MAP};poses=[]
        for f in np.linspace(0,source.frames,n):
            local,w=retarget(rig,tbind,sbind,source,f);poses.append(w)
            for i in MAP:
                q=matrix_quaternion(local[i,:3,:3])
                if samples[i] and np.dot(samples[i][-1][:4],q)<0:q=-q
                samples[i].append(np.r_[q,local[i,:3,3]] if i in (0,20) else q)
        # Match the lowest native foot joint height at rest, preserving donor
        # bobbing/lift while accounting for the host's different limb lengths.
        native=native_pose(rig,host,0)
        correction=min(native[[6,7,24,25],1,3])-min(poses[0][[6,7,24,25],1,3])
        for sample in samples[0]:sample[5]+=correction
        clips[index]=write_g1a(old[index],samples,host.duration)
        decoded=G1A(clips[index]);error=0
        for f in np.linspace(0,n-1,21):
            frame=int(round(f));t=frame/(n-1)*host.duration
            for i,values in samples.items():
                v=decoded.sample(i,t);expected=values[frame]
                error=max(error,float(np.max(abs(v['rotation']-expected[:4]))))
                if i==0:
                    assert abs(v['translation'][0])+abs(v['translation'][2])<1e-6
                    error=max(error,float(np.max(abs(v['translation']-expected[4:]))))
        assert error<.0001
        assert set(decoded.channels)==set(host.channels)
        # Compare untouched channel values across the whole duration.
        for i in set(host.channels)-set(MAP):
            for t in np.linspace(0,host.duration,5):
                assert np.max(abs(decoded.sample(i,t)['rotation']-host.sample(i,t)['rotation']))<1e-6
        for col,fraction in enumerate((0,.25,.5,.75)):
            w=native_pose(rig,decoded,fraction*host.duration);points=w[:,:3,3]
            chains=[[11,10,9,8,0,1],[19,17,15,13,9,12,14,16,18],[1,3,5,7,25],[1,2,4,6,24]]
            for chain in chains:
                d.line([(col*250+125+(points[i,0]+points[i,2]*.6),row*280+250-points[i,1]*1.1) for i in chain],fill='black',width=3)
            d.text((col*250+10,row*280+260),f'Native rig clip{index} t={fraction}',fill='black')
        report[index]=dict(source_frames=source.frames,native_duration=host.duration,
                           samples=n,ground_correction=float(correction),roundtrip_max_error=error)
    assert all(clips[i]==old[i] for i in range(len(clips)) if i not in (0,5))
    sections[0]=pack_bundle(clips);result=pack_bundle(sections)
    outsections=bundle_clips(result,'>');assert outsections[1:]==bundle_clips(baseline,'>')[1:]
    check=bundle_clips(outsections[0],'>');assert len(check)==175
    assert all(check[i]==old[i] for i in range(175) if i not in (0,5))
    (OUT/'ujiyasu-locomotion.pac').write_bytes(result)
    preview.save(OUT/'retargeted-locomotion.png')
    report=dict(clips=report,source_entry=1670,identity='Ordinal38 matches donor body; live stance confirmation pending',
                changed_clips=[0,5],unchanged_combat_clips=173,root_travel='zero X/Z',
                sha256=hashlib.sha256(result).hexdigest())
    (OUT/'locomotion-conversion.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
