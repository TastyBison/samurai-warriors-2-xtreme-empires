"""Fit the user's actual XL gallery bust artwork into native strategy panels."""
from pathlib import Path
import struct, json, hashlib
import numpy as np
from PIL import Image, ImageOps, ImageDraw
from xl_roster_inventory import Archive, ROOT
from inspect_ui_archive import texture
from prepare_gracia import atlas, extract_texture
OUT=ROOT/'empires-rex10/captures/2026-12-14/xl-coverage'
OUT.mkdir(parents=True,exist_ok=True)

def bc3(image):
    a=np.asarray(image,dtype=np.float32)
    h,w=a.shape[:2]
    b=a.reshape(h//4,4,w//4,4,4).transpose(0,2,1,3,4).reshape(-1,16,4)
    rgb=b[:,:,:3];mask=(b[:,:,3]>0).astype(np.float32)
    mean=(rgb*mask[:,:,None]).sum(1)/np.maximum(mask.sum(1,keepdims=True),1)
    centered=(rgb-mean[:,None,:])*mask[:,:,None]
    cov=np.einsum('bni,bnj->bij',centered,centered)
    axis=np.linalg.eigh(cov)[1][:,:,-1]
    proj=np.einsum('bni,bi->bn',rgb,axis)
    lo=np.where(mask,proj,np.inf).argmin(1);hi=np.where(mask,proj,-np.inf).argmax(1)
    row=np.arange(len(b));c0=rgb[row,hi];c1=rgb[row,lo]
    def pack565(c):
        q=np.rint(c*np.array([31,63,31])/255).astype(np.uint16)
        return (q[:,0]<<11)|(q[:,1]<<5)|q[:,2]
    e0=pack565(c0);e1=pack565(c1)
    e0,e1=np.maximum(e0,e1),np.minimum(e0,e1)
    def unpack565(e):
        r=(e>>11)&31;g=(e>>5)&63;bl=e&31
        return np.stack([(r<<3)|(r>>2),(g<<2)|(g>>4),(bl<<3)|(bl>>2)],1).astype(np.float32)
    c0=unpack565(e0);c1=unpack565(e1)
    colors=np.stack([c0,c1,(2*c0+c1)/3,(c0+2*c1)/3],1)
    ci=((rgb[:,:,None,:]-colors[:,None,:,:])**2).sum(3).argmin(2).astype(np.uint64)
    bits=(ci << (2*np.arange(16,dtype=np.uint64))).sum(1)
    al=b[:,:,3];a0=al.max(1).astype(np.uint8);a1=al.min(1).astype(np.uint8)
    palette=np.stack([a0,a1]+[((7-i)*a0.astype(float)+i*a1)/7 for i in range(1,7)],1)
    ai=np.abs(al[:,:,None]-palette[:,None,:]).argmin(2).astype(np.uint64)
    abits=(ai << (3*np.arange(16,dtype=np.uint64))).sum(1)
    result=bytearray()
    for i in range(len(b)):
        result+=bytes([a0[i],a1[i]])+int(abits[i]).to_bytes(6,'little')+struct.pack('<HHI',e0[i],e1[i],int(bits[i]))
    result[0::2],result[1::2]=result[1::2],result[0::2]
    return bytes(result)

def prepare():
    source=Archive('xl').get(101);tiles=[];report=[];previews=[]
    for name,index in [('Gracia',28),('Yoshimoto',29),('Toshiie',26),('Motochika',27)]:
        im=texture(source,index);box=im.getbbox();x0,y0,x1,y1=box
        crop=im.crop((x0,y0,x1,y1))
        fitted=ImageOps.contain(crop,(280,280),Image.Resampling.LANCZOS)
        canvas=Image.new('RGBA',(512,512));canvas.paste(fitted,((280-fitted.width)//2,280-fitted.height))
        header=bytearray(extract_texture(source,index)[:36]);header[30]=0x99
        struct.pack_into('>I',header,8,36+512*512)
        encoded=bytes(header)+bc3(canvas);tiles.append(encoded)
        decoded=texture(atlas([encoded]),0);decoded.save(OUT/f'{name.lower()}-strategy-decoded.png')
        mask=np.asarray(canvas)[:,:,3]>32
        error=np.abs(np.asarray(decoded,dtype=float)[:,:,:3]-np.asarray(canvas,dtype=float)[:,:,:3])[mask].mean()
        assert error<18,error
        preview=Image.new('RGBA',(280,280),(70,65,55,255));preview.alpha_composite(decoded.crop((0,0,280,280)));previews.append(preview)
        report.append(dict(character=name,source_archive=101,source_tile=index,crop=list(crop.size),mean_rgb_error=float(error)))
    output=atlas(tiles);path=OUT/'strategy-portraits-xl.tl';path.write_bytes(output)
    sheet=Image.new('RGBA',(1120,280))
    for i,preview in enumerate(previews):sheet.paste(preview,(280*i,0))
    sheet.save(OUT/'strategy-final-preview.png')
    (OUT/'strategy-art-report.json').write_text(json.dumps(dict(characters=report,sha256=hashlib.sha256(output).hexdigest()),indent=2)+'\n')
    print(json.dumps(report))
if __name__=='__main__':prepare()
