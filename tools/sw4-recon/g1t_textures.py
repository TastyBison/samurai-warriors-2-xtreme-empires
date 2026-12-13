"""Decode linear Windows G1T0060 textures, retaining source metadata."""
import struct
from PIL import Image


def textures(data):
    if data[:8] != b'GT1G0600': raise ValueError('Expected Windows G1T0060')
    table,count,platform=struct.unpack_from('<3I',data,12)
    if platform!=10 or count>1024: raise ValueError('Unsupported texture platform/count')
    result=[]
    for i in range(count):
        at=table+struct.unpack_from('<I',data,table+i*4)[0]
        mip,fmt,dim,_,_,_,_,extra=struct.unpack_from('<8B',data,at)
        width,height=1<<(dim&15),1<<(dim>>4);pos=at+8
        if extra:
            size,=struct.unpack_from('<I',data,pos)
            if size<12:raise ValueError('Invalid extra texture header')
            if size>=16:width,=struct.unpack_from('<I',data,pos+12)
            if size>=20:height,=struct.unpack_from('<I',data,pos+16)
            pos+=size
        if fmt in [6,0x59]:
            size=((width+3)//4)*((height+3)//4)*8;image=Image.frombytes('RGBA',(width,height),data[pos:pos+size],'bcn',1)
        elif fmt in [8,0x5b]:
            size=((width+3)//4)*((height+3)//4)*16;image=Image.frombytes('RGBA',(width,height),data[pos:pos+size],'bcn',3)
        elif fmt==0x5f:
            size=((width+3)//4)*((height+3)//4)*16;image=Image.frombytes('RGBA',(width,height),data[pos:pos+size],'bcn',7)
        elif fmt==1:
            size=width*height*4;image=Image.frombytes('RGBA',(width,height),data[pos:pos+size],'raw','BGRA')
        else:raise ValueError(f'Unsupported G1T format {fmt:#x}')
        result.append(dict(index=i,width=width,height=height,format=fmt,image=image,
                           data_offset=pos,data_size=size))
    return result
