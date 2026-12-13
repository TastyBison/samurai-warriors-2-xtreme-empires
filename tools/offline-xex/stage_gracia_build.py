"""Append Gracia to a PRIVATE copy of the current verified XL data and mods."""
from pathlib import Path
import hashlib,json,shutil,struct
from xl_roster_inventory import ROOT,Archive
from prepare_gracia import atlas,extract_texture

TARGET=ROOT/'empires-gracia-test'
RUNTIME=TARGET/'runtime'
DATA=TARGET/'game_files'
SOURCE=ROOT/'empires-xl-test-data'
MODS=RUNTIME/'mods/xl-roster'
ASSETS=ROOT/'tools/offline-xex/gracia'

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(8*1024**2),b''):h.update(block)
    return h.hexdigest()

def append_voice(donor):
    from prepare_xl_voices import parse,pack
    meta=(MODS/'voice-bank.bin').read_bytes()
    values=struct.unpack('>7If',meta[4:]);assert values[0]==128
    hdx=bytearray((SOURCE/'data/LINK_SEBANK.HDX').read_bytes())
    bdx=bytearray((SOURCE/'data/LINK_SEBANK.BDX').read_bytes())
    old_header=hdx[values[1]*2048:(values[1]+values[2])*2048]
    programs,samples=parse(old_header)
    waves=bytearray(bdx[values[3]*2048:values[3]*2048+values[4]])
    donor_hdx=next(donor.path.parent.glob('*SEBANK.[hH][dD][xX]')).read_bytes()
    donor_bdx=next(donor.path.parent.glob('*SEBANK.[bB][dD][xX]')).read_bytes()
    row=struct.unpack_from('>13I',donor.data,0xDE90+(41+28)*52)
    ps,ss=parse(donor_hdx[row[3]*2048:(row[3]+row[4])*2048]);assert len(ps)==len(ss)==12
    first_sample=len(samples);first_wave=len(waves)
    donor_wave=donor_bdx[row[5]*2048:row[5]*2048+row[6]];waves.extend(donor_wave)
    for p in ps:
        p=bytearray(p);struct.pack_into('<I',p,12,struct.unpack_from('<I',p,12)[0]+first_sample);programs.append(bytes(p))
    for sample in ss:
        sample=bytearray(sample);struct.pack_into('<I',sample,0,struct.unpack_from('<I',sample)[0]+first_wave);samples.append(bytes(sample))
    header=pack(old_header,programs,samples);head_sector=len(hdx)//2048;wave_sector=len(bdx)//2048
    hdx.extend(header);bdx.extend(waves)
    (DATA/'data/LINK_SEBANK.HDX').write_bytes(hdx);(DATA/'data/LINK_SEBANK.BDX').write_bytes(bdx)
    (MODS/'voice-bank.bin').write_bytes(b'XLVB'+struct.pack('>7If',140,head_sector,len(header)//2048,wave_sector,len(waves),len(hdx),len(bdx),5.0))
    return dict(first_program=128,programs=12,donor_selector=28,source_wave_bytes=len(donor_wave))

def prepare_effects(donor,emp,read,replacements):
    from prepare_xl_buff_effects import records
    from prepare_xl_effect_recipes import pack_recipes
    old=json.loads((ROOT/'tools/offline-xex/xl-roster/effect-layout.json').read_text())
    mapping={int(k):v for k,v in old['source_to_private'].items()}
    source=json.loads((ASSETS/'manifest.json').read_text())
    new_effects=sorted(set(source['effect_definitions'])-mapping.keys())
    # Direct Musou startup effects, XL8812A430 vs Empires82119728.
    # Append after established Gracia IDs so prior mappings remain stable.
    musou_effects={326:362,327:363,330:366,331:367,334:370,335:371,359:393,360:394}
    new_effects.extend(sorted(set(musou_effects.values())-mapping.keys()-set(new_effects)))
    for effect in new_effects:mapping[effect]=max(mapping.values())+1
    effect_count=max(mapping.values())+1
    recipes=list(old['recipes']);recipe_map={row['source']:row['private'] for row in recipes}
    for row in source['effect_recipes']:
        if row['source'] in recipe_map:continue
        row=dict(row);row['private']=131+len(recipes);recipes.append(row);recipe_map[row['source']]=row['private']
    (MODS/'effect-recipes.bin').write_bytes(pack_recipes(recipes,mapping))
    (MODS/'musou-effect-ids.bin').write_bytes(b'XLMF'+struct.pack('>I',len(musou_effects))+
        b''.join(struct.pack('>II',native,mapping[xl]) for native,xl in musou_effects.items()))
    effects=records(donor.get(donor.names.index('/effect/EFFECT_DEF_ALL_ORIG_1P.BIN')))
    for index,name in enumerate(emp.names):
        if not name.startswith('/effect/EFFECT_DEF_') or not name.endswith('.BIN'):continue
        existing=records(read(index));assert len(existing)==418
        rows=existing+[effects[i] for i in new_effects]
        blob=bytearray(struct.pack('>I',len(rows))+bytes(len(rows)*8));blob.extend(bytes(-len(blob)%16))
        for i,row in enumerate(rows):
            struct.pack_into('>II',blob,4+i*8,len(blob),len(row));blob.extend(row);blob.extend(bytes(-len(blob)%16))
        assert records(blob)[:418]==existing;replacements[index]=bytes(blob)
    # Preserve all stock texture indices. XL's two extra atlas entries append.
    def textures(blob):
        count=struct.unpack_from('>I',blob)[0];offsets=struct.unpack_from('>'+str(count)+'I',blob,4)
        return [blob[at:offsets[i+1] if i+1<count else len(blob)] for i,at in enumerate(offsets)]
    texture_index=emp.names.index('/effect/EFFECT_TM2.BIN')
    original=textures(read(texture_index));donor_textures=textures(donor.get(donor.names.index('/effect/EFFECT_TM2.BIN')))
    assert len(original)==111 and len(donor_textures)==113
    rows=original+donor_textures[111:];blob=bytearray(struct.pack('>I',113)+bytes(113*4));blob.extend(bytes(-len(blob)%16))
    for i,row in enumerate(rows):struct.pack_into('>I',blob,4+i*4,len(blob));blob.extend(row)
    replacements[texture_index]=bytes(blob)
    bank=bytearray((ASSETS/'projectile-bank-no-effects.candidate.bin').read_bytes())
    for row in source['projectiles']:
        if row['private'] is not None:bank[16+row['private']*72+69]=recipe_map.get(row['effect_recipe'],255)
    (MODS/'gracia-projectile-bank.bin').write_bytes(bank)
    header=ROOT/'empires-rex10/src/recomp/GraciaEffectLayout.h'
    header.write_text('#pragma once\nnamespace sw2e::xl {\n'+f'inline constexpr unsigned kGraciaEffectCount={effect_count};\ninline constexpr unsigned kGraciaRecipeCount={len(recipes)};\n'+'}\n')
    return dict(effect_count=effect_count,recipe_count=len(recipes),new_effect_definitions=len(new_effects),
                stock_effect_rows_preserved=418,stock_textures_preserved=111,
                donor_texture_mismatches_pending=[i for i in range(111) if original[i]!=donor_textures[i]])

def build():
    assert TARGET.resolve()!=SOURCE.resolve()
    if not DATA.exists():shutil.copytree(SOURCE,DATA)
    if not (RUNTIME/'mods').exists():shutil.copytree(ROOT/'empires-rex10/gpu-xl-roster/mods',RUNTIME/'mods')
    for source in (ROOT/'empires-rex10/gpu-xl-roster/mods/xl-roster').iterdir():
        if source.is_file() and source.name!='weapon-progress.bin':shutil.copy2(source,MODS/source.name)
    RUNTIME.mkdir(exist_ok=True)
    for name in ['rexruntime.dll','rexgpu-xenos.dll']:
        shutil.copy2(ROOT/'empires-rex10/gpu-xl-roster'/name,RUNTIME/name)
    donor=Archive('xl');emp=Archive('empires')
    original_index=(SOURCE/'data/LINKDATA_BNS.IDX').read_bytes()
    index=bytearray(original_index);count=struct.unpack_from('>I',index,4)[0]
    source_lnk=SOURCE/'data/LINKDATA_BNS.LNK';path=DATA/'data/LINKDATA_BNS.LNK'
    assert not path.samefile(source_lnk)
    def read(entry):
        sector,_,size,flags=struct.unpack_from('>4I',original_index,16+entry*16);assert not flags
        with source_lnk.open('rb') as f:f.seek(sector*2048);return f.read(size)
    replacements={};next_id=count
    def append(data):
        nonlocal next_id
        entry=next_id;next_id+=1;replacements[entry]=data;return entry
    body=bytearray((MODS/'body-descriptors.bin').read_bytes());assert len(body)==68*16
    start=next_id
    for i in [620,621,622,623,624,829]:append(donor.get(i))
    desc=bytearray(body[:16]);struct.pack_into('>HH',desc,0,start,start);body.extend(desc)
    motion=bytearray((MODS/'motion-descriptors.bin').read_bytes());assert len(motion)==114*12
    main=append((ASSETS/'action-converted.candidate.pac').read_bytes());aux=append(donor.get(891))
    desc=bytearray(motion[:12]);struct.pack_into('>HH',desc,0,main,aux);motion.extend(desc)
    params=read(1577);assert len(params)==68*160
    replacements[1577]=params+donor.get(450)[28*160:29*160]
    units=bytearray(read(66));assert len(units)==4+595*44
    unit=bytearray((ASSETS/'unitbase-source.bin').read_bytes());unit[5:8]=bytes([28,68,114]);unit[9]=149
    struct.pack_into('>HH',unit,0,32766,32766) # dedicated runtime English name, not an XL index
    units.extend(unit);struct.pack_into('>I',units,0,596);replacements[66]=bytes(units)
    equipment=read(1578);assert len(equipment)==149*32
    replacements[1578]=equipment+(ASSETS/'weapon-equipment.candidate.bin').read_bytes()
    transforms=read(1579);assert len(transforms)==246*48
    replacements[1579]=transforms+(ASSETS/'weapon-transforms.candidate.bin').read_bytes()
    weapons=bytearray((MODS/'weapon-descriptors.bin').read_bytes());assert len(weapons)==246*16
    textures={};components=[]
    for source_model in [170,171,172,173,175,176,177,178]:
        desc=bytearray(donor.data[0xB370+source_model*16:0xB370+(source_model+1)*16])
        texture,mesh=struct.unpack_from('>II',desc)
        if texture not in textures:textures[texture]=append(donor.get(texture))
        new_mesh=append(donor.get(mesh));struct.pack_into('>II',desc,0,textures[texture],new_mesh)
        components.append(dict(model=246+len(components),source=source_model,texture=textures[texture],mesh=new_mesh))
        weapons.extend(desc)
    for name,data in [('body-descriptors.bin',body),('motion-descriptors.bin',motion),('weapon-descriptors.bin',weapons),('weapon-transforms.bin',replacements[1579])]:
        (MODS/name).write_bytes(data)
    portraits=[extract_texture((MODS/'portraits.tl').read_bytes(),i) for i in range(8)]
    portraits.extend(extract_texture((ASSETS/'portraits.tl').read_bytes(),i) for i in range(4))
    (MODS/'portraits.tl').write_bytes(atlas(portraits))
    plate=append(donor.get(61));meta=(MODS/'portrait-plate-ids.bin').read_bytes()
    assert len(meta)==12;(MODS/'portrait-plate-ids.bin').write_bytes(meta+struct.pack('>I',plate))
    item_meta=bytearray((MODS/'weapon-items.bin').read_bytes());assert len(item_meta)==1544
    item_meta.extend((ASSETS/'weapon-items.candidate.bin').read_bytes()[8:]);struct.pack_into('>I',item_meta,4,20)
    (MODS/'weapon-items.bin').write_bytes(item_meta)
    pictures=[extract_texture((MODS/'weapon-pictures.tl').read_bytes(),i) for i in range(16)]
    pictures.extend(extract_texture((ASSETS/'weapon-pictures.tl').read_bytes(),i) for i in range(4))
    (MODS/'weapon-pictures.tl').write_bytes(atlas(pictures))
    (MODS/'gracia-projectile-bank.bin').write_bytes((ASSETS/'projectile-bank-no-effects.candidate.bin').read_bytes())
    # Native-compatible conquest growth/personality baseline; unique identity,
    # existence, location, initial level and relationships are explicitly reset.
    politics=emp.get(352);record=bytearray(politics[3500+5*156:3500+6*156])
    assert struct.unpack_from('>H',record)[0]==6 # native Oichi baseline
    struct.pack_into('>H',record,0,595);struct.pack_into('>HH',record,10,3,415)
    record[80]=2;record[81]=0;record[82]=25;record[83]=25;record[84]=0;record[148]=0
    record[149]=0;record[151]=7
    gracia_mod=RUNTIME/'mods/gracia';gracia_mod.mkdir(exist_ok=True)
    (gracia_mod/'default-officer.bin').write_bytes(b'XGOD'+struct.pack('>I',1)+record)
    effects=prepare_effects(donor,emp,read,replacements)
    with path.open('r+b') as f:
        f.truncate(source_lnk.stat().st_size);f.seek(0,2)
        index.extend(bytes((next_id-count)*16));struct.pack_into('>I',index,4,next_id)
        for entry,data in sorted(replacements.items()):
            aligned=(f.tell()+2047)&~2047;f.write(bytes(aligned-f.tell()));f.write(data)
            sectors=(len(data)+2047)//2048;f.write(bytes(aligned+sectors*2048-f.tell()))
            struct.pack_into('>4I',index,16+entry*16,aligned//2048,sectors,len(data),0)
    struct.pack_into('>I',index,8,path.stat().st_size//2048)
    (DATA/'data/LINKDATA_BNS.IDX').write_bytes(index)
    # Archive prefix and existing index entries are preserved byte-for-byte.
    h=hashlib.sha256()
    with path.open('rb') as f:
        remaining=source_lnk.stat().st_size
        while remaining:
            block=f.read(min(remaining,8*1024**2));assert block;remaining-=len(block);h.update(block)
    assert h.hexdigest()==digest(source_lnk)
    for i in range(count):
        if i not in replacements:assert index[16+i*16:32+i*16]==original_index[16+i*16:32+i*16]
    voice=append_voice(donor)
    report=dict(status='assets staged; runtime verification pending',start_unlocked=True,voice=voice,effects=effects,
        stock_campaign_growth_baseline='Oichi; fresh level and unaffiliated identity reset',
        campaign_officer=416,unitbase=595,body=68,motion=114,equipment=list(range(149,153)),
        weapon_models=components,hud_plate=plate,archive_count=next_id,
        changed_entries=list(sorted(replacements)),source_archive_prefix_sha256=h.hexdigest(),
        existing_xl_files_modified=False,game_launched=False)
    (TARGET/'asset-manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],archive_count=next_id,hud_plate=plate)))

if __name__=='__main__':
    build()
    if (ROOT/'Voice Line Mapping/Installed dialogue/dialogue-plan.json').exists():
        from stage_selected_dialogue import stage
        stage(TARGET)
