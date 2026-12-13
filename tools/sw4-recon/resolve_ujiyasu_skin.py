"""Resolve palette-local GPU skin slots to the donor's global bone IDs.

Produces compact, qualified conversion intermediates. Does not assume SW4 bone
IDs are Empires bone IDs, and does not discard the fourth influence silently.
"""
from pathlib import Path
import json
import struct
import numpy as np
from sw4_archive import summarize
from g1m_geometry import meshes, sections

ROOT = Path(__file__).resolve().parents[2]
DONOR = ROOT / 'empires-sw4-ujiyasu/donor/ujiyasu'


def skeletons(data):
    result = {}
    for model in summarize(data)['models']:
        for chunk in model['chunks']:
            if chunk['tag'] != 'G1MS':
                continue
            start = chunk['offset']
            offset, _, count, global_count, layer, _ = struct.unpack_from('<II4H', data, start+12)
            mapping = struct.unpack_from('<'+str(global_count)+'H', data, start+28)
            local_to_global = {local: glob for glob, local in enumerate(mapping) if local != 0xffff}
            parent, = struct.unpack_from('<I', data, start+offset+12)
            # Same selector rule as Project-G1M: high-bit palette selectors
            # address the non-external skeleton; the one-bone stub is external.
            selector = 0 if parent == 0x80000000 else 0x80000000
            if selector in result:
                raise ValueError('Ambiguous donor skeleton selector')
            result[selector] = dict(count=count, local_to_global=local_to_global, layer=layer)
    return result


def main():
    data = (DONOR / 'source-body.bundle').read_bytes()
    rigs = skeletons(data)
    palettes = []
    for model in summarize(data)['models']:
        for chunk in model['chunks']:
            if chunk['tag'] != 'G1MG' or chunk['size'] < 256:
                continue
            at, _, count = sections(data, chunk)[0x10006]
            for _ in range(count):
                n, = struct.unpack_from('<I', data, at)
                at += 4
                rows = list(struct.iter_unpack('<3I', data[at:at+n*12]))
                at += n*12
                resolved = []
                for matrix, physics, joint in rows:
                    selector, local = joint & 0x80000000, joint & 0x7fffffff
                    rig = rigs[selector]
                    if local >= rig['count']:
                        raise ValueError('Palette references nonexistent donor bone')
                    resolved.append((selector, rig['local_to_global'][local], matrix, physics))
                palettes.append(resolved)
    arrays, report = {}, []
    for index, mesh in enumerate(meshes(data)):
        used, inverse = np.unique(mesh['faces'], return_inverse=True)
        prefix = f'mesh_{index}_'
        arrays[prefix+'faces'] = inverse.reshape(-1, 3)
        for name in ('positions', 'uv', 'normals'):
            if mesh[name] is not None:
                arrays[prefix+name] = mesh[name][used]
        weights = mesh['weights'][used].astype(np.float64)
        if weights.shape[1] != 3:
            raise ValueError('Expected three explicit and one implicit weight')
        weights = np.column_stack((weights, 1-weights.sum(axis=1)))
        if not np.isfinite(weights).all() or weights.min() < -1e-5:
            raise ValueError('Invalid donor skin weights')
        weights = np.maximum(0, weights)
        weights /= weights.sum(axis=1)[:, None]
        slots = mesh['joints'][used].astype(np.int64)
        active = weights > 1e-7
        if np.any(slots[active] % 3):
            raise ValueError('Active GPU joint slot is not divisible by three')
        palette = palettes[mesh['palette']]
        if np.any(slots[active]//3 >= len(palette)):
            raise ValueError('GPU skin slot exceeds submesh palette')
        # Zero-weight slots can contain irrelevant values; make them valid.
        palette_indices = np.where(active, slots//3, 0)
        resolved = np.array(palette, dtype=np.uint32)[palette_indices]
        arrays[prefix+'bone_selectors'] = resolved[:, :, 0]
        arrays[prefix+'global_bone_ids'] = resolved[:, :, 1]
        arrays[prefix+'matrix_ids'] = resolved[:, :, 2]
        arrays[prefix+'weights'] = weights.astype(np.float32)
        lost_if_three = weights.min(axis=1)
        report.append(dict(mesh=index, palette=mesh['palette'], vertices=len(used),
                           triangles=len(mesh['faces']),
                           global_bones=sorted(set(map(int, resolved[:, :, 1][active]))),
                           four_influence_vertices=int(np.count_nonzero((weights > 1e-7).sum(axis=1)==4)),
                           max_weight_lost_if_reduced_to_three=float(lost_if_three.max())))
    destination = DONOR / 'native-conversion'
    destination.mkdir(exist_ok=True)
    np.savez_compressed(destination/'resolved-donor-skin.npz', **arrays)
    result = dict(meshes=report, compact_vertices=sum(r['vertices'] for r in report),
                  triangles=sum(r['triangles'] for r in report),
                  palette_resolution='All active slots checked against donor rig and palette bounds',
                  target_retargeting='Pending; these are SW4 global bones, not Empires bones',
                  installed=False)
    (destination/'skin-resolution.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
