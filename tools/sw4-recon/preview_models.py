"""Render rigid/skinned source geometry to an offline identification sheet."""
from pathlib import Path
import argparse
import json
import numpy as np
from PIL import Image, ImageDraw
from sw4_archive import Archive, SOURCE
from g1m_geometry import meshes


def preview(parts, width=180, height=230):
    image=Image.new('RGB',(width,height),(226,230,234));draw=ImageDraw.Draw(image)
    points=np.concatenate([p['positions'][np.unique(p['faces'])] for p in parts if len(p['faces'])])
    bounds=np.array([points.min(0),points.max(0)])
    center=bounds.mean(0)
    scale=min((width-12)/max(1,bounds[1,0]-bounds[0,0]),(height-20)/max(1,bounds[1,1]-bounds[0,1]))
    polygons=[]
    for part in parts:
        pos=(part['positions']-center)
        for face in part['faces']:
            tri=pos[face]
            normal=np.cross(tri[1]-tri[0],tri[2]-tri[0]);length=np.linalg.norm(normal)
            shade=.45+.5*abs(float(normal[2]))/max(.001,length)
            color=tuple(int(x*shade) for x in (135,151,166))
            polygon=[(width/2+float(p[0])*scale,height/2-float(p[1])*scale) for p in tri]
            polygons.append((float(tri[:,2].mean()),polygon,color))
    for _,poly,color in sorted(polygons,key=lambda x:x[0]):draw.polygon(poly,fill=color)
    return image


def main():
    p=argparse.ArgumentParser();p.add_argument('archive');p.add_argument('indices',nargs='+',type=int)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    a=Archive(SOURCE/args.archive);cols=6;w,h=180,250
    sheet=Image.new('RGB',(cols*w,((len(args.indices)+cols-1)//cols)*h),'white');draw=ImageDraw.Draw(sheet)
    for n,index in enumerate(args.indices):
        x,y=n%cols*w,n//cols*h
        try:
            parts=meshes(a.get(index));im=preview(parts,w,h-20);sheet.paste(im,(x,y))
            label=f'{index}: {sum(len(p["faces"]) for p in parts)} tris'
        except Exception as e:label=f'{index}: {str(e)[:22]}'
        draw.text((x+5,y+h-17),label,fill='black')
    args.output.parent.mkdir(parents=True,exist_ok=True);sheet.save(args.output)
    print(args.output)


if __name__=='__main__':main()
