"""Extract visually confirmed cane-sword assets into the isolated donor workspace."""
from pathlib import Path
import hashlib
import json
import numpy as np
from PIL import Image, ImageDraw
from sw4_archive import Archive, SOURCE, summarize
from g1m_geometry import meshes
from g1t_textures import textures
from convert_ujiyasu_textures import convert, verify
from textured_preview import render

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'empires-sw4-ujiyasu/donor/ujiyasu/weapons'
ASSETS = [(3069, 3615, 'normal-blade'), (3071, 3615, 'normal-sheath'),
          (3070, 3616, 'ornate-blade'), (3072, 3616, 'ornate-sheath')]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    archive = Archive(SOURCE/'LINKDATA_1ST.BIN')
    records = []
    for texture_entry in (3615, 3616):
        original = archive.get(texture_entry)
        (OUT/f'textures-{texture_entry}-source.g1t').write_bytes(original)
        for texture in textures(original):
            texture['image'].save(OUT/f'texture-{texture_entry}-{texture["index"]}.png')
        native, metadata = convert(original)
        checks = verify(native, original, metadata)
        (OUT/f'textures-{texture_entry}-native.g1t').write_bytes(native)
        (OUT/f'textures-{texture_entry}-verification.json').write_text(
            json.dumps(dict(textures=metadata, checks=checks, installed=False), indent=2), encoding='utf-8')
        (OUT/f'textures-{texture_entry}.mtl').write_text(
            f'newmtl weapon\nKd 1 1 1\nmap_Kd texture-{texture_entry}-0.png\n', encoding='utf-8')
    for entry, texture_entry, name in ASSETS:
        source = archive.get(entry)
        (OUT/f'{name}-source.bundle').write_bytes(source)
        parts = meshes(source)
        arrays = {}
        with (OUT/f'{name}.obj').open('w', encoding='utf-8') as stream:
            stream.write(f'# Confirmed SW4 Ujiyasu {name}; source axes, not retargeted\n'
                         f'mtllib textures-{texture_entry}.mtl\n')
            base = 1
            for i, part in enumerate(parts):
                used, inverse = np.unique(part['faces'], return_inverse=True)
                faces = inverse.reshape(-1,3)
                for channel in ('positions','uv','normals','weights','joints'):
                    if part[channel] is not None:
                        arrays[f'mesh_{i}_{channel}'] = part[channel][used]
                arrays[f'mesh_{i}_faces'] = faces
                stream.write(f'o {name}_{i}\nusemtl weapon\n')
                for vertex in part['positions'][used]:
                    stream.write('v '+' '.join(map(str,vertex))+'\n')
                for uv in part['uv'][used]:
                    stream.write(f'vt {uv[0]} {1-uv[1]}\n')
                for face in faces:
                    stream.write('f '+' '.join(f'{j+base}/{j+base}' for j in face)+'\n')
                base += len(used)
        np.savez_compressed(OUT/f'{name}.npz', **arrays)
        record = dict(name=name, entry=entry, texture_entry=texture_entry,
                      sha256=hashlib.sha256(source).hexdigest(),
                      triangles=sum(len(p['faces']) for p in parts),
                      model_structure=summarize(source), installed=False)
        records.append(record)
    preview = Image.new('RGB',(1200,820),'white')
    draw = ImageDraw.Draw(preview)
    for column,(entries,texture_entry,label) in enumerate([
            ([3069,3071],3615,'Normal cane / sheathed'),
            ([3069],3615,'Normal cane / blade'),
            ([3070,3072],3616,'Ornate cane / sheathed')]):
        parts = [part for entry in entries for part in meshes(archive.get(entry))]
        preview.paste(render(parts, textures(archive.get(texture_entry))[0]['image'], width=400), (column*400,0))
        draw.text((column*400+12,780),label,fill='black')
    preview.save(OUT/'confirmed-canes-preview.png')
    report = dict(source_archive=str(archive.path), assets=records,
                  identity_evidence='Textured normal T-grip, Hojo crest, black/gold scrollwork sheath and brown shaft match the user reference',
                  source_axes='Cane blade/sheath length is along Z; front XY thumbnails hid the shaft',
                  pipe='Not yet identified; do not substitute the cane for the pipe',
                  runtime_status='Donor meshes/rig retained. Native texture conversion verified offline. Mesh conversion and attachment pending.',
                  installed=False)
    (OUT/'extraction.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print([(r['name'],r['entry'],r['triangles']) for r in records])


if __name__ == '__main__':
    main()
