"""Append Yoshimoto to the existing private Gracia/XL build, never the max-save fork.

All archive additions are append-only. Existing rows, audio programs, skills,
inventory progress and saves remain intact. Run with the game closed.
"""
import hashlib
import json
import struct
from pathlib import Path
from xl_roster_inventory import Archive, ROOT
from prepare_gracia import atlas, extract_texture
from prepare_xl_counterparts import convert_main, verify
from prepare_xl_projectiles import attack_ids, convert_record
from prepare_xl_buff_effects import records
from prepare_xl_voices import parse, pack

TARGET = ROOT / 'empires-gracia-test'
MODS = TARGET / 'runtime/mods/xl-roster'
DATA = TARGET / 'game_files/data'
OUT = ROOT / 'tools/offline-xex/yoshimoto'


def sha(b): return hashlib.sha256(b).hexdigest()


def stage():
    assert not (MODS / 'yoshimoto-layout.bin').exists(), 'Already staged; do not append twice.'
    OUT.mkdir(exist_ok=True)
    x, e = Archive('xl'), Archive('empires')
    idx_original = (DATA / 'LINKDATA_BNS.IDX').read_bytes()
    idx = bytearray(idx_original)
    count = struct.unpack_from('>I', idx, 4)[0]
    lnk = DATA / 'LINKDATA_BNS.LNK'
    previous_size = lnk.stat().st_size
    changes = {}
    next_id = count

    def read(i):
        sector, _, size, flags = struct.unpack_from('>4I', idx_original, 16 + i * 16)
        assert not flags
        with lnk.open('rb') as f:
            f.seek(sector * 2048)
            return f.read(size)

    def append(b):
        nonlocal next_id
        i = next_id; next_id += 1; changes[i] = b
        return i

    source = x.get(892)
    donor_bullets = x.get(454)
    native_bullets = (ROOT / 'tools/offline-xex/xl-roster/empires-bullet.bin').read_bytes()
    direct = attack_ids(source)
    needed = set(direct) - {0, 65535}
    pending = list(needed)
    while pending:
        child = struct.unpack_from('>H', donor_bullets, 16 + pending.pop() * 84 + 82)[0]
        assert child == 65535 or child < 364
        if child not in (0, 65535) and child not in needed:
            needed.add(child); pending.append(child)
    stock_children = {native_bullets[16+i*72+67] for i in range(256)}
    free = [i for i in range(254, 213, -1) if i not in direct and i not in stock_children]
    assert len(free) >= len(needed)
    projectile_map = dict(zip(sorted(needed), free))
    action, omitted = convert_main(source, projectile_map)
    verify(source, action, projectile_map); assert not omitted
    (OUT / 'action-source.pac').write_bytes(source)
    (OUT / 'action-converted.pac').write_bytes(action)

    body = bytearray((MODS / 'body-descriptors.bin').read_bytes()); assert len(body) == 69*16
    body_start = next_id
    for i in [625,626,627,628,629,830]: append(x.get(i))
    desc = bytearray(body[:16]); struct.pack_into('>HH', desc, 0, body_start, body_start); body.extend(desc)
    motions = bytearray((MODS / 'motion-descriptors.bin').read_bytes()); assert len(motions) == 115*12
    action_entry, aux_entry = append(action), append(x.get(893))
    desc = bytearray(motions[:12]); struct.pack_into('>HH',desc,0,action_entry,aux_entry); motions.extend(desc)
    params = read(1577); assert len(params) == 69*160
    changes[1577] = params + x.get(450)[29*160:30*160]
    units = bytearray(read(66)); assert len(units) == 4+596*44
    donor_unit = x.get(66)[4+32*44:4+33*44]
    assert donor_unit[6:8] == bytes([29,29])
    unit = bytearray(donor_unit); struct.pack_into('>HH',unit,0,32765,32765)
    unit[5:8] = bytes([29,69,115]); unit[9] = 153
    units.extend(unit); struct.pack_into('>I',units,0,597); changes[66] = bytes(units)

    # Four weapon tiers only. XL models are sword and ball components.
    eq = x.get(451); transforms = x.get(452)
    donor_models = sorted({struct.unpack_from('>H',eq,(145+t)*48+2+a*4)[0]
                           for t in range(4) for a in range(8)} - {65535})
    assert len(donor_models) == 8
    # Model IDs are bytes, with255 reserved. Slot139 is genuinely empty
    # in Empires (both descriptor indices65535) and has no equipment users.
    # Keep all eight donor variants staged, using the two free runtime slots
    # for the first visual test until per-tier cache routing is verified.
    assert struct.unpack_from('>II', e.data, 0x15830+139*16)==(65535,65535)
    assert all(e.get(1578)[i*32+3+a*2]!=139 for i in range(len(e.get(1578))//32) for a in range(8))
    model_map = {d:254 if d<185 else 139 for d in donor_models}
    tier_descriptors = bytearray()
    tier_transforms = bytearray()
    weapon_desc = bytearray((MODS/'weapon-descriptors.bin').read_bytes()); assert len(weapon_desc)==254*16
    native_transforms = bytearray(read(1579)); assert len(native_transforms)==254*48
    texture_map = {}
    for donor in donor_models:
        desc = bytearray(x.data[0xB370+donor*16:0xB370+(donor+1)*16])
        tex,mesh = struct.unpack_from('>II',desc)
        if tex not in texture_map: texture_map[tex]=append(x.get(tex))
        struct.pack_into('>II',desc,0,texture_map[tex],append(x.get(mesh)))
        tier_descriptors.extend(desc);tier_transforms.extend(transforms[donor*48:(donor+1)*48])
        if donor==180: weapon_desc.extend(desc);native_transforms.extend(transforms[donor*48:(donor+1)*48])
        if donor==185:
            weapon_desc[139*16:140*16]=desc
            native_transforms[139*48:140*48]=transforms[donor*48:(donor+1)*48]
    equipment = bytearray(read(1578)); assert len(equipment)==153*32
    item_data = bytearray((MODS/'weapon-items.bin').read_bytes()); assert len(item_data)==8+20*96
    weapon_pics = [extract_texture((MODS/'weapon-pictures.tl').read_bytes(),i) for i in range(20)]
    fixed = x.rdata[0x8800F56A-x.rbase+29*19:0x8800F56A-x.rbase+30*19]
    assert fixed[0] == 148
    weapon_names = []
    for tier in range(4):
        donor_item = 145+tier; row=eq[donor_item*48:(donor_item+1)*48]
        assert row[:2]==bytes([29,tier])
        native = bytearray([33,tier,row[34]])
        for a in range(8):
            model,bone=struct.unpack_from('>HH',row,2+a*4); assert bone<=255
            native.extend([model_map.get(model,255),bone])
        native.extend(row[35:48]); assert len(native)==32; equipment.extend(native)
        item=bytearray([180+tier,0]+[10]*8+[0]*8+[2*(tier+1),0])
        if tier==3: item[1]=fixed[1];item[2:10]=fixed[3:11];item[10:18]=fixed[11:19];item[18]=fixed[2]
        name_ptr=struct.unpack_from('>I',x.rdata,0x88028538-x.rbase+donor_item*4)[0]-x.rbase
        name=x.rdata[name_ptr:x.rdata.index(0,name_ptr)]; assert len(name)<64
        attack=x.rdata[0x8800EA14-x.rbase+donor_item]
        item_data.extend(struct.pack('>3I',donor_item,153+tier,attack)+item+name.ljust(64,b'\0'))
        weapon_names.append(dict(tier=tier+1,name=name.decode(),attack=attack))
        weapon_pics.append(extract_texture(x.get(75),donor_item))
    struct.pack_into('>I',item_data,4,24); changes[1578]=bytes(equipment);changes[1579]=bytes(native_transforms)

    faces=[extract_texture((MODS/'portraits.tl').read_bytes(),i) for i in range(12)]
    faces.extend(extract_texture(x.get(26),i) for i in range(116,120))
    plate=append(x.get(62)); plates=(MODS/'portrait-plate-ids.bin').read_bytes(); assert len(plates)==16

    # Recover stable XL-to-private emitter IDs by comparing actual emitter bytes.
    source_effects=records(x.get(x.names.index('/effect/EFFECT_DEF_ALL_ORIG_1P.BIN')))
    effect_entry=e.names.index('/effect/EFFECT_DEF_ALL_ORIG_1P.BIN')
    old_effects=records(read(effect_entry)); assert len(old_effects)==445
    source_hash={sha(row):i for i,row in enumerate(source_effects)}
    effect_map={source_hash[sha(row)]:i for i,row in enumerate(old_effects) if i>=396 and sha(row) in source_hash}
    recipe_data=bytearray((MODS/'effect-recipes.bin').read_bytes()); assert recipe_data[:4]==b'XFX1'
    old_recipe_count=struct.unpack_from('>I',recipe_data,4)[0]
    recipe_map={struct.unpack_from('>H',recipe_data,8+i*36)[0]:131+i for i in range(old_recipe_count)}
    recipe_ids={donor_bullets[16+i*84+78] for i in needed} - {255}
    new_effects=[]
    at=0x8802DEB0-x.rbase
    for rid in sorted(recipe_ids - recipe_map.keys()):
        efb=list(struct.unpack_from('>II',x.rdata,at+rid*8))+[struct.unpack_from('>I',x.rdata,at+2496+rid*4)[0]]
        flags=list(struct.unpack_from('>II',x.rdata,at+1248+rid*8))+[struct.unpack_from('>I',x.rdata,at+3120+rid*4)[0]]
        for effect in efb:
            if effect!=433 and effect not in effect_map:
                effect_map[effect]=445+len(new_effects);new_effects.append(effect)
        fields=[x.rdata[at+offset+rid] for offset in [3744,3904,4064,4544,4224,4384]]
        assert fields[0]<=1 and fields[2]<=13 and fields[4]<=7
        private=131+len(recipe_map);recipe_map[rid]=private
        recipe_data.extend(struct.pack('>HH6I8B',rid,private,*[395 if i==433 else effect_map[i] for i in efb],*flags,*fields,0,0))
    struct.pack_into('>I',recipe_data,4,len(recipe_map))
    for i,name in enumerate(e.names):
        if name.startswith('/effect/EFFECT_DEF_') and name.endswith('.BIN'):
            existing=records(read(i));assert len(existing)==445
            rows=existing+[source_effects[j] for j in new_effects]
            blob=bytearray(struct.pack('>I',len(rows))+bytes(len(rows)*8));blob.extend(bytes(-len(blob)%16))
            for j,row in enumerate(rows):
                struct.pack_into('>II',blob,4+j*8,len(blob),len(row));blob.extend(row);blob.extend(bytes(-len(blob)%16))
            assert records(blob)[:445]==existing;changes[i]=bytes(blob)
    bank=bytearray(native_bullets)
    for donor,private in projectile_map.items():
        row=donor_bullets[16+donor*84:16+(donor+1)*84];native=convert_record(row)
        struct.pack_into('>H',native,2,private);native[52]=private
        child=struct.unpack_from('>H',row,82)[0]
        native[67]=projectile_map.get(child,child if child<255 else 255)
        native[69]=recipe_map.get(row[78],255);native[70:72]=bytes(2)
        bank[16+private*72:16+(private+1)*72]=native
    assert all(bank[16+i*72:16+(i+1)*72]==native_bullets[16+i*72:16+(i+1)*72] for i in range(256) if i not in projectile_map.values())

    # Append English combat voice selector29 to the current private bank.
    meta=struct.unpack('>7If',(MODS/'voice-bank.bin').read_bytes()[4:]);assert meta[0]==140
    hdx=bytearray((DATA/'LINK_SEBANK.HDX').read_bytes());bdx=bytearray((DATA/'LINK_SEBANK.BDX').read_bytes())
    old_header=hdx[meta[1]*2048:(meta[1]+meta[2])*2048];programs,samples=parse(old_header)
    waves=bytearray(bdx[meta[3]*2048:meta[3]*2048+meta[4]])
    original_programs=list(programs);original_samples=list(samples)
    row=struct.unpack_from('>13I',x.data,0xDE90+(41+29)*52)
    dh=next(x.path.parent.glob('*SEBANK.[hH][dD][xX]')).read_bytes()
    db=next(x.path.parent.glob('*SEBANK.[bB][dD][xX]')).read_bytes()
    ps,ss=parse(dh[row[3]*2048:(row[3]+row[4])*2048]);assert len(ps)==len(ss)==12
    sample_first=len(samples);wave_first=len(waves);waves.extend(db[row[5]*2048:row[5]*2048+row[6]])
    for p in ps:
        p=bytearray(p);struct.pack_into('<I',p,12,struct.unpack_from('<I',p,12)[0]+sample_first);programs.append(bytes(p))
    for s in ss:
        s=bytearray(s);struct.pack_into('<I',s,0,struct.unpack_from('<I',s,0)[0]+wave_first);samples.append(bytes(s))
    header=pack(old_header,programs,samples);hs=len(hdx)//2048;ws=len(bdx)//2048
    hdx.extend(header);bdx.extend(waves)
    assert programs[:140]==original_programs and samples[:len(original_samples)]==original_samples

    politics=e.get(352);record=bytearray(politics[3500+8*156:3500+9*156]) # Shingen conquest baseline.
    struct.pack_into('>H',record,0,596);struct.pack_into('>HH',record,10,8,415)
    record[80]=2;record[81]=0;record[82]=25;record[83]=25;record[84]=0;record[148]=0;record[149]=0;record[151]=7

    # Commit after all source/format checks have succeeded.
    with lnk.open('ab') as f:
        idx.extend(bytes((next_id-count)*16));struct.pack_into('>I',idx,4,next_id)
        for entry,blob in sorted(changes.items()):
            aligned=(f.tell()+2047)&~2047;f.write(bytes(aligned-f.tell()));f.write(blob)
            sectors=(len(blob)+2047)//2048;f.write(bytes(aligned+sectors*2048-f.tell()))
            struct.pack_into('>4I',idx,16+entry*16,aligned//2048,sectors,len(blob),0)
    struct.pack_into('>I',idx,8,lnk.stat().st_size//2048)
    (DATA/'LINKDATA_BNS.IDX').write_bytes(idx)
    (DATA/'LINK_SEBANK.HDX').write_bytes(hdx);(DATA/'LINK_SEBANK.BDX').write_bytes(bdx)
    for name,blob in [('body-descriptors.bin',body),('motion-descriptors.bin',motions),('weapon-descriptors.bin',weapon_desc),
                      ('weapon-transforms.bin',native_transforms),('weapon-items.bin',item_data),('weapon-pictures.tl',atlas(weapon_pics)),
                      ('portraits.tl',atlas(faces)),('portrait-plate-ids.bin',plates+struct.pack('>I',plate)),
                      ('effect-recipes.bin',recipe_data),('yoshimoto-projectile-bank.bin',bank),
                      ('yoshimoto-weapon-tiers.bin',tier_descriptors+tier_transforms),
                      ('voice-bank.bin',b'XLVB'+struct.pack('>7If',152,hs,len(header)//2048,ws,len(waves),len(hdx),len(bdx),5.0))]:
        (MODS/name).write_bytes(blob)
    extra=TARGET/'runtime/mods/yoshimoto';extra.mkdir(exist_ok=True)
    (extra/'default-officer.bin').write_bytes(b'XGOD'+struct.pack('>I',1)+record)
    (MODS/'yoshimoto-layout.bin').write_bytes(b'XLYM'+struct.pack('>III',1,445+len(new_effects),len(recipe_map)))
    report=dict(character='Yoshimoto Imagawa',officer=417,unitbase=596,body=69,motion=115,body_start=body_start,
                action=action_entry,auxiliary=aux_entry,hud=plate,inventory=list(range(180,184)),equipment=list(range(153,157)),
                weapon_models=model_map,weapons=weapon_names,projectiles=projectile_map,effect_count=445+len(new_effects),
                recipe_count=len(recipe_map),new_effects=new_effects,voice_first_program=140,voice_programs=12,
                finisher_frames=list(x.data[0x17b0+29*2:0x17b0+30*2]),archive_count=next_id,
                weapon_visual_tiers_verified=[1],weapon_visual_tiers_pending=[2,3,4],previous_archive_size=previous_size,previous_hdx_bytes=meta[5],previous_bdx_bytes=meta[6],
                changed_entries=sorted(changes),game_launched=False,runtime_verification='pending')
    (ROOT/'empires-rex10/src/recomp/YoshimotoEffectLayout.h').write_text('#pragma once\nnamespace sw2e::xl {\ninline constexpr unsigned kYoshimotoEffectCount='+str(445+len(new_effects))+';\ninline constexpr unsigned kYoshimotoRecipeCount='+str(len(recipe_map))+';\n}\n')
    (OUT/'manifest.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))


if __name__=='__main__':stage()
