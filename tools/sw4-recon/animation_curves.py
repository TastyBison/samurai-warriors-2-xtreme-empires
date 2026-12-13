"""Bounded G2A0030/G1A0040 curve inspection and evaluation.

Format/evaluation reference: Project-G1M G2A.h, G1A.h and Utils.h.
Returns raw game quaternion convention (column matrix, before Noesis transpose).
"""
import struct
import numpy as np


def quaternion_from_vector(vector):
    vector=np.asarray(vector,dtype=np.float64)
    angle=np.linalg.norm(vector)
    return np.r_[vector*(np.sin(angle/2)/angle if angle>1e-8 else .5),np.cos(angle/2)]


def packed_coefficients(rows):
    rows=np.asarray(rows,dtype=np.uint64)
    exponents=(((rows>>np.uint64(37))&np.uint64(0x7800000))+np.uint64(0x32000000)).astype(np.uint32)
    scales=exponents.view(np.float32).astype(np.float64)
    values=[]
    for shift in (28,8,-12):
        bits=((rows>>np.uint64(shift))&np.uint64(0xfffff000) if shift>=0 else
              (rows<<np.uint64(12))&np.uint64(0xffffffff)).astype(np.uint32)
        values.append(bits.view(np.int32).astype(np.float64)*scales)
    # Source row order: constant, linear, squared, cubed.
    return np.stack(values,axis=-1)


class G2A:
    def __init__(self,data):
        if data[:8]!=b'_A2G0300':raise ValueError('Expected little-endian G2A0030')
        self.data=data
        size,=struct.unpack_from('<I',data,8)
        if size>len(data) or size<28:raise ValueError('Invalid G2A size')
        self.fps,packed,timing_size,entry_count=struct.unpack_from('<f3I',data,12)
        self.frames=packed&0x3fff
        info_size=(packed>>18)&0x3ffc
        if not 1<=self.fps<=240 or not self.frames:raise ValueError('Invalid frame rate/length')
        checkpoint=28
        timing_base=checkpoint+info_size
        values_base=timing_base+timing_size
        if values_base+entry_count*32>size:raise ValueError('Curve values exceed G2A')
        self.channels={}
        last=0;global_offset=0
        for i in range(info_size//4):
            info,=struct.unpack_from('<I',data,checkpoint+i*4)
            n,bone,offset=info&15,(info>>4)&1023,info>>14
            if bone<last:global_offset+=1024
            last=bone;bone+=global_offset
            at=(timing_base+offset)&~3
            for _ in range(n):
                opcode,count,index=struct.unpack_from('<HHI',data,at);at+=8
                if opcode>2 or not count or index+count>entry_count:raise ValueError('Invalid curve descriptor')
                times=np.frombuffer(data,dtype='<u2',count=count,offset=at).astype(int)
                at=(at+count*2+3)&~3
                if np.any(np.diff(times)<0) or times[-1]>self.frames:raise ValueError('Invalid curve timings')
                rows=np.frombuffer(data,dtype='<u8',count=count*4,offset=values_base+index*32).reshape(count,4)
                coefficients=packed_coefficients(rows)
                if not np.isfinite(coefficients).all():raise ValueError('Nonfinite curve')
                self.channels[bone,opcode]=(times,coefficients)

    def sample(self,bone,opcode,frame):
        curve=self.channels.get((bone,opcode))
        if curve is None:return None
        times,coefficients=curve
        if len(times)==1:return coefficients[0,0].copy()
        index=max(0,min(len(times)-1,int(np.searchsorted(times,frame,side='right'))-1))
        end=times[index+1] if index+1<len(times) else self.frames
        ratio=np.clip((frame-times[index])/max(1,end-times[index]),0,1)
        c=coefficients[index]
        return c[0]+c[1]*ratio+c[2]*ratio**2+c[3]*ratio**3


class G1A:
    def __init__(self,data):
        if data[:8]!=b'G1A_0040':raise ValueError('Expected big-endian G1A0040')
        self.duration,=struct.unpack_from('>f',data,16)
        count,self.max_bone=struct.unpack_from('>HH',data,48)
        self.channels={}
        for i in range(count):
            bone,offset=struct.unpack_from('>2I',data,52+i*8)
            base=48+offset*16
            opcode,=struct.unpack_from('>I',data,base)
            components={1:2,2:4,4:7,6:10,8:7}.get(opcode)
            if components is None:raise ValueError(f'Unknown G1A opcode {opcode}')
            curves=[]
            for j in range(components):
                n,offset=struct.unpack_from('>2I',data,base+4+j*8)
                if not 0<n<10000:raise ValueError('Invalid G1A key count')
                at=base+offset*16
                times=np.frombuffer(data,dtype='>f4',count=n,offset=at).astype(np.float64)
                values=np.frombuffer(data,dtype='>f4',count=n*4,offset=at+n*4).reshape(n,4).astype(np.float64)
                if not np.isfinite(times).all() or not np.isfinite(values).all() or np.any(np.diff(times)<0):
                    raise ValueError('Invalid G1A curve values/times')
                curves.append((times,values))
            self.channels[bone]=(opcode,curves)

    def sample(self,bone,time):
        if bone not in self.channels:return None
        opcode,curves=self.channels[bone]
        values=[]
        for times,coefficients in curves:
            index=min(len(times)-1,int(np.searchsorted(times,time,side='right')))
            begin=times[index-1] if index else 0
            ratio=(time-begin)/(times[index]-begin) if times[index]>begin else 0
            a,b,c,d=coefficients[index]
            values.append(((a*ratio+b)*ratio+c)*ratio+d)
        v=np.array(values)
        return dict(rotation=v[:4] if opcode in (2,4) else v[3:7] if opcode in (6,8) else None,
                    translation=v[4:7] if opcode==4 else v[7:10] if opcode==6 else None,
                    scale=v[:3] if opcode in (6,8) else None)


def write_g1a(template, samples, duration):
    """Write native scalar cubic tracks, using linear segments between samples.

    Preserve the original header and non-retargeted bone channel blocks. Each
    spline's timestamp is its segment END, and its polynomial order is a,b,c,d.
    """
    count,max_bone=struct.unpack_from('>HH',template,48)
    rows=list(struct.iter_unpack('>2I',template[52:52+count*8]))
    original=G1A(template)
    result=bytearray(template[:52+count*8])
    def align():result.extend(bytes((-len(result))%16))
    align()
    for i,(bone,old_offset) in enumerate(rows):
        base=len(result);assert (base-48)%16==0
        struct.pack_into('>2I',result,52+i*8,bone,(base-48)//16)
        if bone not in samples:
            opcode,curves=original.channels[bone]
            result.extend(struct.pack('>I',opcode)+bytes(len(curves)*8));align()
            for j,(times,coefficients) in enumerate(curves):
                struct.pack_into('>2I',result,base+4+j*8,len(times),(len(result)-base)//16)
                result.extend(np.asarray(times,dtype='>f4').tobytes())
                result.extend(np.asarray(coefficients,dtype='>f4').tobytes());align()
            continue
        values=np.asarray(samples[bone],dtype=float)
        assert values.ndim==2 and values.shape[1] in (4,7) and len(values)>=2
        components=values.shape[1];opcode=2 if components==4 else 4
        result.extend(struct.pack('>I',opcode)+bytes(components*8));align()
        times=np.linspace(0,duration,len(values))[1:]
        for j in range(components):
            at=len(result);n=len(times)
            struct.pack_into('>2I',result,base+4+j*8,n,(at-base)//16)
            result.extend(np.asarray(times,dtype='>f4').tobytes())
            coefficients=np.zeros((n,4));coefficients[:,2]=np.diff(values[:,j]);coefficients[:,3]=values[:-1,j]
            result.extend(np.asarray(coefficients,dtype='>f4').tobytes());align()
    struct.pack_into('>I',result,8,len(result)//16)
    struct.pack_into('>f',result,16,duration)
    return bytes(result)


def bundle_clips(data,endian='<',offset=0,end=None):
    count,=struct.unpack_from(endian+'I',data,offset)
    if not 1<=count<4000:raise ValueError('Invalid clip bundle count')
    starts=list(struct.unpack_from(endian+str(count)+'I',data,offset+4))
    end=len(data)-offset if end is None else end-offset
    present=sorted(set(s for s in starts if s))
    if not present or present[0]<(count+1)*4 or present[-1]>end:
        raise ValueError('Invalid clip table')
    stops=dict(zip(present,present[1:]+[end]))
    return [data[offset+a:offset+stops[a]] if a else b'' for a in starts]
