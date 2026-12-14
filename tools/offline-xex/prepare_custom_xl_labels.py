"""Prepare local editor captions for the six XL styles; no game launch."""
from pathlib import Path
import json, struct
import numpy as np
from PIL import Image
from build_new_officer_labels import caption, bc3, NAMES
from inspect_ui_archive import texture

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'empires-rex10/captures/2026-12-14/custom-xl'
NAMES=NAMES+['Toshiie Maeda','Motochika Chosokabe','Gracia','Yoshimoto Imagawa',
             'Kojiro Sasaki','Katsuie Shibata']

def prepare():
    OUT.mkdir(parents=True,exist_ok=True)
    image=Image.new('RGBA',(256,1024),(57,48,49,0))
    for i,name in enumerate(NAMES):image.alpha_composite(caption(name),(0,i*42))
    data=bc3(image)
    g1t=(b'G1TG0040'+struct.pack('>4I',len(data)+36,24,1,2)+
         struct.pack('>I',4)+bytes.fromhex('01 08 8a 00 11 11 10 00')+data)
    tl=struct.pack('>6I',0x33b59,1,16,0,2,len(g1t))+bytes(8)+g1t
    assert len(tl)==262212
    decoded=texture(tl,0)
    assert decoded.size==(256,1024)
    error=float(np.abs(np.asarray(decoded.getchannel('A'),dtype=float)-
                       np.asarray(image.getchannel('A'),dtype=float)).mean())
    assert error<3
    for i in range(14):assert decoded.crop((0,i*42,184,(i+1)*42)).getbbox()
    (OUT/'new-officer-xl-labels.tl').write_bytes(tl)
    decoded.crop((0,0,184,14*42)).save(OUT/'editor-labels.png')
    print(json.dumps(dict(labels=14,alpha_mean_error=error,game_launched=False)))

if __name__=='__main__':prepare()
