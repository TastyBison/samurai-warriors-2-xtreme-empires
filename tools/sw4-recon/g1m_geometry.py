"""Decode DX11 G1MG0044 triangle meshes for local inspection/export.

Layout reference: Project-G1M (Joschuka), Source/Public/G1M/G1MG/*.h.
This is an inspection/export reader, not an Empires-compatible writer.
"""
import struct
import numpy as np
from sw4_archive import summarize


def sections(data, chunk):
    at = chunk['offset'] + 48
    count, = struct.unpack_from('<I', data, chunk['offset'] + 44)
    out = {}
    for _ in range(count):
        tag, size, rows = struct.unpack_from('<3I', data, at)
        if size < 12 or at+size > chunk['offset']+chunk['size']:
            raise ValueError('Invalid geometry subsection')
        out[tag] = (at+12, size-12, rows)
        at += size
    return out


def meshes(data):
    result = []
    for model in summarize(data)['models']:
        for chunk in model['chunks']:
            if chunk['tag'] != 'G1MG' or chunk['size'] < 256:
                continue
            table = sections(data, chunk)
            # Cloth is identified by the mesh group, not by position width.
            # Rigid meshes may legitimately store homogeneous float4 positions.
            mesh_types = {}
            if 0x10009 in table:
                group_at, _, group_count = table[0x10009]
                for _ in range(group_count):
                    header = struct.unpack_from('<9I', data, group_at)
                    group_at += 36
                    for _ in range(header[3] + header[4]):
                        mesh_type, = struct.unpack_from('<H', data, group_at + 16)
                        index_count, = struct.unpack_from('<I', data, group_at + 24)
                        group_at += 28
                        for index in struct.unpack_from('<'+str(index_count)+'I', data, group_at):
                            mesh_types[index] = mesh_type
                        group_at += max(4, index_count*4)
            vbuffers, attributes, ibuffers = [], [], []
            at, _, count = table[0x10004]
            for _ in range(count):
                flags, stride, n, extra = struct.unpack_from('<4I', data, at)
                at += 16
                if flags != 0 or extra != 0 or not 1 <= stride <= 256:
                    raise ValueError('Unsupported shared vertex buffer')
                vbuffers.append((at, stride, n))
                at += stride*n
            at, _, count = table[0x10005]
            for _ in range(count):
                n, = struct.unpack_from('<I', data, at); at += 4
                refs = struct.unpack_from('<'+str(n)+'I', data, at); at += n*4
                n, = struct.unpack_from('<I', data, at); at += 4
                attrs = []
                for _ in range(n):
                    buffer, offset, dtype, pad, semantic, layer = struct.unpack_from('<HH4B',data,at)
                    attrs.append((refs[buffer], offset, dtype, semantic, layer)); at += 8
                attributes.append(attrs)
            at, _, count = table[0x10007]
            for _ in range(count):
                n, width, extra = struct.unpack_from('<3I', data, at);at += 12
                dtype = {8:'u1',16:'<u2',32:'<u4'}[width]
                indices = np.frombuffer(data, dtype=dtype, count=n, offset=at).astype(np.int64)
                ibuffers.append(indices);at += n*(width//8);at=(at+3)&~3
            at, size, count = table[0x10008]
            if size != count*56: raise ValueError('Unexpected submesh size')
            for i in range(count):
                row = struct.unpack_from('<14I', data, at+i*56)
                kind, va, palette, _, _, _, material, ib, _, primitive, vo, vn, io, ni = row
                attr = next(x for x in attributes[va] if x[3:]==(0,0))
                buffer, offset, dtype, _, _ = attr
                vb, stride, n = vbuffers[buffer]
                if mesh_types.get(i) in (1, 2):
                    # NUNO/NUNV controls require the cloth reconstruction path.
                    continue
                if dtype not in (2, 3): raise ValueError('Position is not float3/float4')
                positions = np.ndarray((n,3), dtype='<f4',buffer=data,offset=vb+offset,
                                       strides=(stride,4)).copy()
                idx=ibuffers[ib][io:io+ni].copy()
                if primitive == 3:
                    faces=idx.reshape(-1,3)
                elif primitive == 4:
                    faces=np.stack((idx[:-2],idx[1:-1],idx[2:]),axis=1)
                    faces[1::2]=faces[1::2,::-1]
                    faces=faces[(faces[:,0]!=faces[:,1])&(faces[:,1]!=faces[:,2])&(faces[:,0]!=faces[:,2])]
                else: raise ValueError(f'Unsupported primitive {primitive}')
                # Indices already address the complete buffer. vo is the
                # submesh's declared vertex range, not an index base.
                if len(faces) and (faces.max() >= n or faces.min() < 0):
                    raise ValueError('Mesh indices outside vertex buffer')
                def read_attribute(semantic, layer=0):
                    match=next((x for x in attributes[va] if x[3:]==(semantic,layer)),None)
                    if match is None:return None
                    buf,ofs,typ,_,_=match;begin,step,total=vbuffers[buf]
                    scalar,components={0:('<f4',1),1:('<f4',2),2:('<f4',3),3:('<f4',4),
                                       5:('u1',4),10:('<f2',2),11:('<f2',4),13:('u1',4)}[typ]
                    return np.ndarray((total,components),dtype=scalar,buffer=data,
                                      offset=begin+ofs,strides=(step,np.dtype(scalar).itemsize)).copy()
                result.append(dict(positions=positions, faces=faces, material=material,
                                   palette=palette, attributes=attributes[va], mesh_type=mesh_types.get(i),
                                   uv=read_attribute(5), normals=read_attribute(3),
                                   weights=read_attribute(1), joints=read_attribute(2)))
    return result


def write_obj(data, path):
    parts=meshes(data);base=1
    with path.open('w',encoding='utf-8') as f:
        f.write('# Private SW4 DX mesh inspection export, bind pose\n')
        for i,part in enumerate(parts):
            f.write(f'o mesh_{i}_material_{part["material"]}\n')
            for p in part['positions']: f.write('v '+' '.join(map(str,p))+'\n')
            for face in part['faces']: f.write('f '+' '.join(str(int(x)+base) for x in face)+'\n')
            base+=len(part['positions'])
    return parts
