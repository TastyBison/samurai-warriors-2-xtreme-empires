"""Extract four tiers and fixed fourth-weapon bonuses from local XL files."""
import hashlib
import json
import struct
from pathlib import Path
from xl_roster_inventory import Archive, ROOT, OUT

xl, emp = Archive('xl'), Archive('empires')
destination = ROOT/'empires-rex10/gpu-xl-roster/mods/xl-roster'
source_atlas = xl.get(75)
names_base = 0x88028538 - xl.rbase
attack_base = 0x8800EA14 - xl.rbase
fourth_base = 0x8800F56A - xl.rbase
characters = [('toshiie', 221, 26, 141), ('motochika', 169, 27, 145),
              ('kojiro', 104, 30, 133), ('katsuie', 105, 31, 137)]
textures, report = [], []
# Fixed-size descriptor: source ID, native template, base attack, then20-byte
# native inventory record, then64 bytes of exact source name (zero padded).
output = bytearray(b'XLWI'+struct.pack('>I',16))
for character, officer, source_class, template in characters:
    fixed = xl.rdata[fourth_base+source_class*19:fourth_base+(source_class+1)*19]
    assert fixed[0] == source_class*5+3 and fixed[2] == 8
    for tier in range(4):
        donor_id = source_class*5+tier
        item = 160+len(textures)
        name_pointer = struct.unpack_from('>I',xl.rdata,names_base+donor_id*4)[0]-xl.rbase
        name = xl.rdata[name_pointer:xl.rdata.index(0,name_pointer)]
        assert len(name)<64
        attack = xl.rdata[attack_base+donor_id]
        inventory = bytearray([item,0]+[10]*8+[0]*8+[2*(tier+1),0])
        if tier == 3:
            inventory[1] = fixed[1]
            inventory[2:10] = fixed[3:11]
            inventory[10:18] = fixed[11:19]
            inventory[18] = fixed[2]
        offset,size = struct.unpack_from('>II',source_atlas,16+donor_id*8)
        texture = source_atlas[offset*16:offset*16+size]
        assert texture[:8] == b'G1TG0040' and texture[29:31] == bytes([8,0x88])
        textures.append(texture)
        output += struct.pack('>3I',donor_id,template+tier,attack)+inventory+name.ljust(64,b'\0')
        report.append(dict(character=character,officer=officer,item=item,tier=tier+1,
                           donor_item=donor_id,template=template+tier,name=name.decode('ascii'),
                           attack=attack,inventory=list(inventory),
                           artwork_sha256=hashlib.sha256(texture).hexdigest()))
atlas = bytearray(struct.pack('>4I',0x33B59,16,16,0)+bytes(16*8))
for index,texture in enumerate(textures):
    atlas.extend(bytes(-len(atlas)%16))
    struct.pack_into('>II',atlas,16+index*8,len(atlas)//16,len(texture))
    atlas.extend(texture)
destination.mkdir(parents=True,exist_ok=True)
(destination/'weapon-items.bin').write_bytes(output)
(destination/'weapon-pictures.tl').write_bytes(atlas)
(OUT/'weapon-items-report.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report))
