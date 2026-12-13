"""First body-only SW4->Empires slice, fitted to generic Ujiyasu's native rig.

Keep native skeleton, shader contract and face-animation compatibility. No
weapon/motion resource changes. Cloth-control meshes await a separate solver.
"""
from pathlib import Path
import json
import struct
import numpy as np
from sw4_archive import summarize, g1m_chunks

ROOT = Path(__file__).resolve().parents[2]
DONOR = ROOT/'empires-sw4-ujiyasu/donor/ujiyasu'
OUT = DONOR/'native-conversion'


def chunk(tag, version, payload):
    return tag.encode()+version.encode()+struct.pack('>I',len(payload)+12)+payload


def subsection(tag, count, payload):
    return struct.pack('>3I',tag,len(payload)+12,count)+payload


def native_sections(data, geometry):
    at = geometry['offset']+48
    result = {}
    for _ in range(struct.unpack_from('>I',data,geometry['offset']+44)[0]):
        tag,size,count = struct.unpack_from('>3I',data,at)
        assert size >= 12 and at+size <= geometry['offset']+geometry['size']
        result[tag] = (count,data[at+12:at+size])
        at += size
    assert at == geometry['offset']+geometry['size']
    return result


def bind_worlds(data, skeleton, endian, legacy):
    start = skeleton['offset']
    offset, = struct.unpack_from(endian+'I',data,start+12)
    count, = struct.unpack_from(endian+('I' if legacy else 'H'),data,start+20)
    bones = []
    for i in range(count):
        at = start+offset+i*48
        scale = struct.unpack_from(endian+'3f',data,at)
        parent, = struct.unpack_from(endian+'I',data,at+12)
        x,y,z,w = struct.unpack_from(endian+'4f',data,at+16)
        rotation = np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                             [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                             [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
        matrix = np.eye(4)
        matrix[:3,:3] = rotation@np.diag(scale)
        matrix[:3,3] = struct.unpack_from(endian+'3f',data,at+32)
        bones.append((parent,matrix))
    worlds = {}
    def world(i):
        if i not in worlds:
            parent,local = bones[i]
            worlds[i] = local if parent == 0xffffffff else world(parent)@local
        return worlds[i]
    return np.array([world(i) for i in range(count)])


def convert():
    OUT.mkdir(exist_ok=True)
    target = (ROOT/'tools/sw4-recon/target-reference/1801.bin').read_bytes()
    source = (DONOR/'source-body.bundle').read_bytes()
    chunks = g1m_chunks(target)
    native = {c['tag']:c for c in chunks}
    sections = native_sections(target,native['G1MG'])
    src_skel = next(c for c in summarize(source)['models'][0]['chunks'] if c['tag']=='G1MS')
    source_world = bind_worlds(source,src_skel,'<',False)
    target_world = bind_worlds(target,native['G1MS'],'>',True)
    root = target_world[0,:3,3]
    scale = root[1]/source_world[1,1,3]
    palette_data = sections[0x10006][1]
    at = 0
    native_matrices, canonical = {}, set()
    matrix_chunk = native['G1MM']
    old_matrices = np.frombuffer(target,dtype='>f4',offset=matrix_chunk['offset']+16,
                                count=(matrix_chunk['size']-16)//4).reshape(-1,4,4)
    for _ in range(sections[0x10006][0]):
        count, = struct.unpack_from('>I',palette_data,at);at += 4
        for _ in range(count):
            matrix,physics,bone = struct.unpack_from('>3I',palette_data,at);at += 12
            canonical.add(bone)
            native_matrices[bone] = old_matrices[matrix]
            world = target_world[bone].copy();world[:3,3] -= root
            # Verify the skeleton convention against the actual host matrix.
            assert np.max(np.abs(np.linalg.inv(world).T-old_matrices[matrix])) < .001
    allowed = np.array(sorted(canonical))
    delta = source_world[:,:3,3]*scale
    distances = ((delta[:,None,:]-target_world[allowed,:3,3][None,:,:])**2).sum(axis=2)
    mapping = allowed[distances.argmin(axis=1)]
    # Co-located pelvis/spine helpers need the correct native hierarchy node.
    explicit = {1:0,2:1,3:3,4:2,5:5,6:4,7:7,8:6,9:8,10:9,11:10,12:11,
                15:15,16:14,17:17,18:16,19:19,20:18,25:25,26:24}
    for a,b in explicit.items():
        assert 0 <= b < len(target_world)
        mapping[a] = b
    # The generic officer's facial animation bones are not compatible with
    # SW4's eyes/lids/jaw. Keep the original face together on the head until
    # expression retargeting is implemented; nearest-joint mapping bulges eyes.
    mapping[97:118] = 11
    # A fixed hand is preferable to transferring unsupported SW4 finger
    # gestures. Nearest-joint fitting can attach finger vertices to moving
    # weapon helpers20/21 instead of the wrist, stretching the mesh in Musou.
    # Collapse hand descendants onto the corresponding wrist; preserve bind
    # positions and arm/wrist animation, with no independent finger motion.
    hand_bones={};hand_anchors={}
    for i in range(len(source_world)):
        if i in (19,20):continue
        ancestor=i
        while ancestor not in (19,20,0xffffffff,0x80000000):
            ancestor=struct.unpack_from('<I',source,src_skel['offset']+struct.unpack_from('<I',source,src_skel['offset']+12)[0]+ancestor*48+12)[0]
        if ancestor in (19,20):
            mapping[i]=19 if ancestor==19 else 18
            hand_bones[i]=int(mapping[i])
            hand_anchors[i]=ancestor
    # Bake the source idle grip once, then rigidly attach it to native wrists.
    # No runtime finger animation or thumb-down gestures are introduced.
    from animation_curves import G2A,bundle_clips
    from preview_locomotion import pose,skeleton
    grip_pose=pose(skeleton(),G2A(bundle_clips((OUT/'source-motion1670.bundle').read_bytes())[0]),0)
    grip_transforms={i:source_world[w]@np.linalg.inv(grip_pose[w])@grip_pose[i]@np.linalg.inv(source_world[i])
                     for i,w in hand_anchors.items()}
    # The idle weapon hand is deliberately loose; use the opposite hand's
    # closed fist for both. These paired finger joints have mirrored bind
    # positions (verified below), so conjugate their deformation across X.
    mirror=np.diag([-1.,1.,1.,1.])
    mirror[:3,3]=source_world[20,:3,3]-mirror[:3,:3]@source_world[19,:3,3]
    for right in range(28,57,2):
        left=right-1
        assert hand_anchors[right]==20 and hand_anchors[left]==19
        assert np.linalg.norm((mirror@source_world[left])[:3,3]-source_world[right,:3,3])<.001
        grip_transforms[right]=mirror@grip_transforms[left]@np.linalg.inv(mirror)
    skin = np.load(OUT/'resolved-donor-skin.npz')
    vb,layouts,palettes,ib,submeshes = [],[],[],[],[]
    render_parts, mesh_report = [],[]
    total_palette = 0
    for i in range(8):
        prefix = f'mesh_{i}_'
        positions = skin[prefix+'positions'].astype(np.float64)*scale
        source_ids = skin[prefix+'global_bone_ids'].astype(int)
        weights = skin[prefix+'weights'].astype(np.float64)
        original_positions=positions.copy();grip_delta=np.zeros_like(positions)
        normal_basis=skin[prefix+'normals'][:,:3].astype(np.float64)
        grip_normal_delta=np.zeros_like(normal_basis)
        for bone,transform in grip_transforms.items():
            influence=(weights*(source_ids==bone)).sum(axis=1)
            transformed=original_positions@transform[:3,:3].T+transform[:3,3]*scale
            grip_delta+=(transformed-original_positions)*influence[:,None]
            grip_normal_delta+=(normal_basis@transform[:3,:3].T-normal_basis)*influence[:,None]
        positions+=grip_delta
        assert np.all(skin[prefix+'bone_selectors'] == 0x80000000)
        ids = mapping[source_ids]
        displacement = target_world[ids,:3,3]-source_world[source_ids,:3,3]*scale
        # Removing finger animation must NOT remove finger geometry. Translate
        # every descendant using its original wrist pivot, not its own finger
        # joint: the latter snaps each phalanx back onto the wrist.
        for donor_bone,wrist in hand_anchors.items():
            selected=source_ids==donor_bone
            displacement[selected]=target_world[mapping[donor_bone],:3,3]-source_world[wrist,:3,3]*scale
        facial = source_ids >= 97
        displacement[facial] = target_world[11,:3,3]-source_world[12,:3,3]*scale
        positions += (displacement*weights[:,:,None]).sum(axis=1)
        positions -= root
        # Merge weights whose donor bones now share one native joint, then
        # retain the strongest three as required by the host's float2 shader.
        output_ids,output_weights,lost = [],[],[]
        for joints,ws in zip(ids,weights):
            merged = {}
            for joint,w in zip(joints,ws):
                merged[int(joint)] = merged.get(int(joint),0)+float(w)
            ordered = sorted(merged.items(),key=lambda x:-x[1])
            lost.append(sum(w for _,w in ordered[3:]))
            kept = ordered[:3]
            while len(kept)<3:kept.append((kept[0][0],0))
            output_ids.append([j for j,w in kept])
            output_weights.append([w for j,w in kept])
        output_ids = np.array(output_ids,dtype=int)
        output_weights = np.array(output_weights)
        output_weights /= output_weights.sum(axis=1)[:,None]
        bones = sorted(set(map(int,output_ids.ravel())))
        assert len(bones)<=28
        slots = np.array([[bones.index(int(j))*3 for j in row]+[0] for row in output_ids],dtype='u1')
        normals = normal_basis+grip_normal_delta
        normals /= np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-8)
        uv = skin[prefix+'uv'][:,:2]
        vertices = bytearray()
        for p,w,j,n,t in zip(positions,output_weights,slots,normals,uv):
            vertices += struct.pack('>3f2f4B3fI2f',*p,*w[:2],*j,*n,0xffffffff,*t)
        assert len(vertices)==len(positions)*48
        vb.append(struct.pack('>3I',0,48,len(positions))+vertices)
        # Use the exact native declaration, changing only its buffer reference.
        declaration = bytearray(sections[0x10005][1][:60])
        assert len(declaration)==60 and struct.unpack_from('>3I',declaration)==(1,0,6)
        struct.pack_into('>I',declaration,4,i)
        layouts.append(bytes(declaration))
        palettes.append(struct.pack('>I',len(bones))+b''.join(struct.pack('>3I',j,0,j) for j in bones))
        total_palette += len(bones)
        faces = skin[prefix+'faces'].astype(np.uint16)
        payload = struct.pack('>2I',faces.size,16)+faces.astype('>u2').tobytes()
        payload += bytes((-len(payload))%4)
        ib.append(payload)
        submeshes.append(struct.pack('>14I',0xac000000,i,i,0,2,0,0,i,1,3,0,len(positions),0,faces.size))
        render_parts.append(dict(positions=positions,faces=faces,uv=uv))
        mesh_report.append(dict(mesh=i,vertices=len(positions),triangles=len(faces),bones=bones,
                                max_discarded_weight=max(lost),discarded_vertices=sum(x>1e-6 for x in lost)))
    n = len(vb)
    group = struct.pack('>3I',0,1,0)+b'STD'+bytes(13)+struct.pack('>HHII',0,0,0xffffffff,n)+struct.pack('>'+str(n)+'I',*range(n))
    geometry_sections = [subsection(tag,*sections[tag]) for tag in (0x10001,0x10002,0x10003)]
    geometry_sections += [subsection(tag,n,b''.join(payload)) for tag,payload in
                          [(0x10004,vb),(0x10005,layouts),(0x10006,palettes),(0x10007,ib),(0x10008,submeshes)]]
    geometry_sections.append(subsection(0x10009,1,group))
    points = np.concatenate([p['positions'] for p in render_parts])
    geometry = chunk('G1MG','0030',b'DX9\0'+struct.pack('>I6fI',0,*points.min(0),*points.max(0),9)+b''.join(geometry_sections))
    matrices = []
    for world in target_world:
        relative = world.copy();relative[:3,3]-=root
        matrices.append(np.linalg.inv(relative).T)
    g1mm = chunk('G1MM','0020',struct.pack('>I',len(matrices))+np.array(matrices,dtype='>f4').tobytes())
    metadata = list(struct.unpack_from('>31I',target,native['G1MF']['offset']+12))
    metadata[3] = len(matrices)
    metadata[10:21] = [n,n,n,n,total_palette,n,n,n,1,1,n]
    g1mf = chunk('G1MF','0020',struct.pack('>31I',*metadata))
    s = native['G1MS'];g1ms = target[s['offset']:s['offset']+s['size']]
    payload = g1mf+g1ms+g1mm+geometry
    result = b'G1M_0030'+struct.pack('>4I',len(payload)+24,24,0x56,4)+payload
    (OUT/'ujiyasu-body.g1m').write_bytes(result)
    np.savez_compressed(OUT/'fitted-body.npz',**{f'mesh_{i}_{k}':v for i,p in enumerate(render_parts) for k,v in p.items()})
    report = dict(private_body_id=65,target_officer=358,target_template_body=32,
                  target_skeleton_bones=len(target_world),scale=scale,
                  source_to_target_bones={str(i):int(j) for i,j in enumerate(mapping)},
                  meshes=mesh_report,bytes=len(result),
                  preserved=['Native body32 skeleton and face-animation contract','Existing motion87','All weapon resources'],
                  limitations=['First body fit uses native rig; SW4 cloth-control meshes are not yet reconstructed',
                               'Native three-influence shader requires merging/reducing some source weights',
                               'Facial features remain rigid on the head until facial animation is retargeted'],
                  facial_fix='SW4 bones97..117 follow native head11 without snapping facial vertices to the head pivot',
                  fixed_hand_bones=hand_bones,
                  fixed_hand_bind_anchors=hand_anchors,
                  fixed_hand_grip='SW4 idle0 closed left fist baked; mirrored paired finger deformation for right; rigid at runtime',
                  runtime_validation='Pending user launch')
    (OUT/'body-conversion.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('Wrote body',len(result),'bytes;',sum(r['triangles'] for r in mesh_report),'triangles')
    print('Max discarded skin weight',max(r['max_discarded_weight'] for r in mesh_report))


if __name__=='__main__':
    convert()
