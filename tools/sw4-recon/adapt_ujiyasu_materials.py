"""Adapt diffuse alpha for the older STD shader without changing RGB blocks.

Stock generic diffuse has median alpha138; SW4 diffuse is mostly255 and has
separate specular maps. First native material trial caps full alpha at140.
This is an explicit shader adaptation, not a lossless donor texture copy.
"""
import hashlib
import json
import struct
import numpy as np
from PIL import Image
from convert_ujiyasu_textures import DONOR, convert, verify, word_swap


def palette(a,b):
    a,b=a.astype(np.int32),b.astype(np.int32)
    output=np.empty((len(a),8),dtype=np.int32)
    output[:,0]=a;output[:,1]=b
    greater=a>b
    for i in range(1,7):
        output[:,i+1]=((7-i)*a+i*b)//7
    for i in range(1,5):
        output[~greater,i+1]=(((5-i)*a+i*b)//5)[~greater]
    output[~greater,6]=0;output[~greater,7]=255
    return output


def adapt_alpha(raw):
    blocks=np.frombuffer(raw,dtype='u1').reshape(-1,16)
    result=blocks.copy()
    max_error=0
    for start in range(0,len(blocks),16384):
        batch=blocks[start:start+16384]
        packed=(batch[:,2:8].astype(np.uint64)<<np.arange(0,48,8,dtype=np.uint64)).sum(axis=1)
        indices=((packed[:,None]>>np.arange(0,48,3,dtype=np.uint64))&7).astype(int)
        alpha=palette(batch[:,0],batch[:,1])[np.arange(len(batch))[:,None],indices]
        desired=np.rint(alpha*(140/255)).astype(np.int32)
        a,b=desired.max(axis=1),desired.min(axis=1)
        candidates=palette(a,b)
        new_indices=np.abs(desired[:,:,None]-candidates[:,None,:]).argmin(axis=2).astype(np.uint64)
        packed=(new_indices<<np.arange(0,48,3,dtype=np.uint64)).sum(axis=1)
        output=result[start:start+len(batch)]
        output[:,0]=a;output[:,1]=b
        output[:,2:8]=((packed[:,None]>>np.arange(0,48,8,dtype=np.uint64))&255).astype('u1')
        decoded=candidates[np.arange(len(batch))[:,None],new_indices.astype(int)]
        max_error=max(max_error,int(np.abs(decoded-desired).max()))
    assert np.array_equal(result[:,8:16],blocks[:,8:16])
    return result.tobytes(),max_error


def main():
    source=(DONOR/'source-textures.g1t').read_bytes()
    original,metadata=convert(source)
    verify(original,source,metadata)
    native=bytearray(original)
    table,count=struct.unpack_from('>2I',native,12)
    start=table+struct.unpack_from('>I',native,table)[0]+8
    end=table+struct.unpack_from('>I',native,table+4)[0]
    linear=word_swap(native[start:end])
    modified,error=adapt_alpha(linear)
    native[start:end]=word_swap(modified)
    assert original[:start]==native[:start] and original[end:]==native[end:]
    size=2048*2048
    before=Image.frombytes('RGBA',(2048,2048),linear[:size],'bcn',3)
    after=Image.frombytes('RGBA',(2048,2048),modified[:size],'bcn',3)
    assert before.convert('RGB').tobytes()==after.convert('RGB').tobytes()
    alpha=np.asarray(after.getchannel('A'))
    assert alpha.max()<=140
    destination=DONOR/'native-conversion'
    (destination/'ujiyasu-textures.g1t').write_bytes(native)
    report=dict(reason='Adapt SW4 opacity/specular convention to the Empires STD shader',
                native_stock_diffuse_alpha_median=138,full_alpha_target=140,
                adapted_diffuse_alpha_median=float(np.median(alpha)),
                all_diffuse_mip_rgb_blocks_unchanged=True,other_maps_byte_identical=True,
                max_alpha_quantization_error=error,
                input_sha256=hashlib.sha256(original).hexdigest(),
                output_sha256=hashlib.sha256(native).hexdigest(),runtime_validation='Pending user test')
    (destination/'material-adaptation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
