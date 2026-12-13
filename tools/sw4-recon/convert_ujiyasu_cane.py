"""Convert the confirmed normal cane, including sheath, to native rigid G1M.

Source weapon Z becomes native weapon X. Motion attachment compensates for
this rotation. Preserve the real donor scale relative to the imported body.
"""
import json
import struct
import numpy as np
from convert_ujiyasu_body import ROOT,DONOR,OUT,chunk,subsection,native_sections
from sw4_archive import g1m_chunks

ROTATION=np.array([[0.,0.,1.],[0.,1.,0.],[-1.,0.,0.]])


def main():
    reference=(OUT/'weapon-reference-2295.bin').read_bytes()
    chunks={c['tag']:c for c in g1m_chunks(reference)}
    sections=native_sections(reference,chunks['G1MG'])
    body=json.loads((OUT/'body-conversion.json').read_text(encoding='utf-8'))
    scale=body['scale'];positions=[];normals=[];uvs=[];faces=[];base=0
    for name in ('normal-blade','normal-sheath'):
        data=np.load(DONOR/'weapons'/f'{name}.npz')
        p=data['mesh_0_positions'][:,:3]@ROTATION.T*scale
        n=data['mesh_0_normals'][:,:3]@ROTATION.T
        n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-9)
        positions.append(p);normals.append(n);uvs.append(data['mesh_0_uv'][:,:2])
        faces.append(data['mesh_0_faces']+base);base+=len(p)
    p=np.concatenate(positions);n=np.concatenate(normals);uv=np.concatenate(uvs)
    f=np.concatenate(faces);assert f.max()<len(p)<65536
    vb=b''.join(struct.pack('>6fI2f',*a,*b,0xffffffff,*c) for a,b,c in zip(p,n,uv))
    payload=struct.pack('>2I',f.size,16)+f.astype('>u2').tobytes()
    payload+=bytes((-len(payload))%4)
    replacement={0x10004:(1,struct.pack('>3I',0,36,len(p))+vb),0x10007:(1,payload),
                 0x10008:(1,struct.pack('>14I',0xec000000,0,0,0,0,0,0,0,1,3,0,len(p),0,f.size))}
    sections.update(replacement)
    geom=chunk('G1MG','0030',b'DX9\0'+struct.pack('>I6fI',0,*p.min(0),*p.max(0),9)+
               b''.join(subsection(k,*v) for k,v in sections.items()))
    preceding=b''.join(reference[c['offset']:c['offset']+c['size']] for k,c in chunks.items() if k!='G1MG')
    output=b'G1M_0030'+struct.pack('>4I',24+len(preceding)+len(geom),24,0x56,4)+preceding+geom
    decoded=native_sections(output,next(c for c in g1m_chunks(output) if c['tag']=='G1MG'))
    assert decoded[0x10004][1][12:]==vb and len(vb)==len(p)*36
    assert np.isfinite(p).all() and np.isfinite(n).all() and np.allclose(np.linalg.norm(n,axis=1),1)
    (OUT/'ujiyasu-cane.g1m').write_bytes(output)
    np.savez_compressed(OUT/'fitted-cane.npz',positions=p,normals=n,uv=uv,faces=f)
    report=dict(source_meshes=[3069,3071],source_texture=3615,scale=scale,
                vertices=len(p),triangles=len(f),weapon_model=246,equipment=149,
                bounds=[p.min(0).tolist(),p.max(0).tolist()],
                validation='Native rigid layout, finite vertices/normals, index bounds PASS')
    (OUT/'cane-conversion.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
