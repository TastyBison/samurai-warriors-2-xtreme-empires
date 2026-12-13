"""Extract the identified SW4 body/texture pair into a private conversion workspace."""
from pathlib import Path
import json
import struct
import hashlib
import numpy as np
from PIL import Image,ImageDraw
from sw4_archive import Archive,SOURCE,summarize
from g1m_geometry import meshes
from g1t_textures import textures

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'empires-sw4-ujiyasu/donor/ujiyasu'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    archive=Archive(SOURCE/'LINKDATA_1ST.BIN')
    body,texture=archive.get(2859),archive.get(3406)
    (OUT/'source-body.bundle').write_bytes(body)
    (OUT/'source-textures.g1t').write_bytes(texture)
    parts=meshes(body);tex=textures(texture)
    for t in tex:t['image'].save(OUT/f'texture-{t["index"]}.png')
    # Keep all original skin channels, including the per-submesh palette ID.
    # Do not imply these are target bone indices until retargeting is done.
    arrays={}
    for i,p in enumerate(parts):
        for k in ['positions','faces','uv','normals','weights','joints']:
            if p[k] is not None:arrays[f'mesh_{i}_{k}']=p[k]
    np.savez_compressed(OUT/'skin-and-geometry.npz',**arrays)
    (OUT/'ujiyasu.mtl').write_text('newmtl body\nKd 1 1 1\nmap_Kd texture-0.png\n',encoding='utf-8')
    vbase=1
    with (OUT/'ujiyasu-textured.obj').open('w',encoding='utf-8') as f:
        f.write('# Private donor conversion intermediate, bind pose\nmtllib ujiyasu.mtl\n')
        for i,p in enumerate(parts):
            f.write(f'o mesh_{i}\nusemtl body\n')
            for v in p['positions']:f.write('v '+' '.join(map(str,v))+'\n')
            for uv in p['uv']:f.write(f'vt {uv[0]} {1-uv[1]}\n')
            for face in p['faces']:f.write('f '+' '.join(f'{int(j)+vbase}/{int(j)+vbase}' for j in face)+'\n')
            vbase+=len(p['positions'])
    # Offline front and rear renders to verify the diffuse atlas matches the mesh.
    out=Image.new('RGB',(1000,820),(226,230,234));texture_pixels=np.asarray(tex[0]['image'])
    for side in range(2):
        angle=side*np.pi;ca,sa=np.cos(angle),np.sin(angle)
        points=np.concatenate([p['positions'][np.unique(p['faces'])] for p in parts])
        center=(points.min(0)+points.max(0))*.5
        scale=min(460/(points[:,0].max()-points[:,0].min()),760/(points[:,1].max()-points[:,1].min()))
        polygons=[]
        for p in parts:
            pos=p['positions']-center;pos=pos@np.array([[ca,0,sa],[0,1,0],[-sa,0,ca]])
            for face in p['faces']:
                tri=pos[face];uv=p['uv'][face].mean(0)%1
                color=texture_pixels[int(uv[1]*(len(texture_pixels)-1)),int(uv[0]*(len(texture_pixels[0])-1)),:3]
                normal=np.cross(tri[1]-tri[0],tri[2]-tri[0]);shade=.60+.40*abs(float(normal[2]))/max(.001,np.linalg.norm(normal))
                color=tuple(int(x) for x in np.clip(color*shade,0,255))
                poly=[(250+side*500+float(v[0])*scale,405-float(v[1])*scale) for v in tri]
                polygons.append((float(tri[:,2].mean()),poly,color))
        draw=ImageDraw.Draw(out)
        for _,poly,color in sorted(polygons,key=lambda x:x[0]):draw.polygon(poly,fill=color)
        draw.text((side*500+20,795),'Ujiyasu SW4 donor / '+('front' if side==0 else 'rear')+' / offline bind pose',fill='black')
    out.save(OUT/'ujiyasu-donor-preview.png')
    report=dict(source_archive=str(archive.path),body_entry=2859,texture_entry=3406,
                target_officer=358,target_identity='Ujiyasu Hojo',
                identity_evidence='Textured model visually verified against official Ujiyasu character reference',
                body_sha256=hashlib.sha256(body).hexdigest(),texture_sha256=hashlib.sha256(texture).hexdigest(),
                exported_meshes=len(parts),exported_triangles=sum(len(p['faces']) for p in parts),
                mesh_palettes=[p['palette'] for p in parts],
                note='Source intermediates only. Cloth-control meshes omitted from OBJ, retained in original bundle. Not yet installed in Empires.')
    (OUT/'extraction.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
