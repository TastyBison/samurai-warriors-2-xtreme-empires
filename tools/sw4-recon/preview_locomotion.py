"""Inspect source clips on Ujiyasu's donor rig before selecting locomotion."""
from pathlib import Path
import struct
import numpy as np
from PIL import Image,ImageDraw
from animation_curves import G2A,bundle_clips,quaternion_from_vector
from convert_ujiyasu_body import DONOR
from sw4_archive import Archive,SOURCE,summarize


def rotation(q):
    x,y,z,w=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                     [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                     [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])


def skeleton():
    data=(DONOR/'source-body.bundle').read_bytes()
    chunk=next(c for c in summarize(data)['models'][0]['chunks'] if c['tag']=='G1MS')
    begin=chunk['offset'];offset,=struct.unpack_from('<I',data,begin+12)
    count,=struct.unpack_from('<H',data,begin+20)
    result=[]
    for i in range(count):
        at=begin+offset+i*48
        scale=struct.unpack_from('<3f',data,at)
        parent,=struct.unpack_from('<I',data,at+12)
        q=struct.unpack_from('<4f',data,at+16)
        pos=struct.unpack_from('<3f',data,at+32)
        result.append(dict(parent=parent,scale=np.array(scale),q=np.array(q),pos=np.array(pos)))
    return result


def pose(rig,clip,frame):
    local=[]
    for i,bone in enumerate(rig):
        r=clip.sample(i,0,frame);p=clip.sample(i,1,frame);s=clip.sample(i,2,frame)
        q=quaternion_from_vector(r) if r is not None else bone['q']
        matrix=np.eye(4);matrix[:3,:3]=rotation(q)@np.diag(s if s is not None else bone['scale'])
        matrix[:3,3]=p if p is not None else bone['pos'];local.append(matrix)
    world={}
    def get(i):
        if i not in world:
            parent=rig[i]['parent'];world[i]=local[i] if parent==0xffffffff else get(parent)@local[i]
        return world[i]
    return np.array([get(i) for i in range(len(rig))])


def sticks(world,width=240,height=260):
    im=Image.new('RGB',(width,height),(226,230,234));d=ImageDraw.Draw(im)
    points=world[:,:3,3]
    # Front and slightly oblique side components expose asymmetric weapon poses.
    def xy(p):return (width/2+(p[0]+p[2]*.4)*.9,height-15-p[1]*1.05)
    chains=[[12,11,10,9,2],[19,17,15,13,11,14,16,18,20],[2,3,5,7,25],[2,4,6,8,26]]
    for chain in chains:
        d.line([xy(points[i]) for i in chain],fill=(40,60,90),width=3)
    for i in [12,19,20,7,8]:
        x,y=xy(points[i]);d.ellipse((x-3,y-3,x+3,y+3),fill=(180,50,30))
    return im


def main():
    archive=Archive(SOURCE/'LINKDATA_1ST.BIN');rig=skeleton()
    for page,begin in enumerate(range(1632,1695,36)):
        ids=list(range(begin,min(begin+36,1695)))
        out=Image.new('RGB',(1440,((len(ids)+5)//6)*285),'white');d=ImageDraw.Draw(out)
        for n,entry in enumerate(ids):
            clip=G2A(bundle_clips(archive.get(entry))[0])
            out.paste(sticks(pose(rig,clip,0)),(n%6*240,n//6*285))
            d.text((n%6*240+5,n//6*285+263),f'{entry}: clip0 {clip.frames} frames',fill='black')
        out.save(Path(__file__).parent/f'idle-pose-candidates-{page}.png')
        print('page',page,flush=True)


if __name__=='__main__':main()
