"""Private eight-expression TL from the user's XL originals."""
import struct
import hashlib
import json
from pathlib import Path
from xl_roster_inventory import Archive, OUT

ROOT = Path(__file__).resolve().parents[2]
source = Archive('xl').get(26)
textures = []
for index in range(104,112):
    offset,size = struct.unpack_from('>II',source,16+index*8)
    g = source[offset*16:offset*16+size]
    assert g[:8] == b'G1TG0040' and g[29:31] == bytes([8,0x77])
    textures.append(g)
count = len(textures)
result = bytearray(struct.pack('>4I',0x33B59,count,16,0)+bytes(count*8))
for i,g in enumerate(textures):
    result.extend(bytes((-len(result))%16))
    struct.pack_into('>II',result,16+i*8,len(result)//16,len(g))
    result.extend(g)
for i,g in enumerate(textures):
    offset,size = struct.unpack_from('>II',result,16+i*8)
    assert result[offset*16:offset*16+size] == g
dest=ROOT/'empires-rex10/gpu-xl-roster/mods/xl-roster/portraits.tl'
dest.write_bytes(result)
report=dict(status='PASS: eight exact donor expressions',source_archive=26,
            toshiie_source_textures=list(range(104,108)),motochika_source_textures=list(range(108,112)),
            imported_bodies=[66,67],stock_portraits_changed=0,bytes=len(result),sha256=hashlib.sha256(result).hexdigest(),
            gameplay_verified=False)
(OUT/'portraits-report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
