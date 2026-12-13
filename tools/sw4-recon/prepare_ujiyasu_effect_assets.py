"""Extract real SW4 FX containers and convert their shared textures in the lab.

Never install G1FX as an Empires EFB: their schemas are different. Bank2362
is a candidate from character ordinal38, pending source event-table linkage.
"""
import hashlib,json,struct
from pathlib import Path
from sw4_archive import Archive,SOURCE
from convert_ujiyasu_textures import convert,verify
from g1t_textures import textures

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'empires-sw4-ujiyasu/donor/ujiyasu/effects'


def unpack_effect_bank(blob):
    if len(blob)<8 or struct.unpack_from('<I',blob)[0]!=0x01332d37:
        raise ValueError('Unsupported SW4 effect-bank magic')
    count=struct.unpack_from('<I',blob,4)[0]
    if not 0<count<4096:raise ValueError('Invalid effect count')
    rows=[];at=8
    for i in range(count):
        if at+44>len(blob):raise ValueError('Truncated effect record')
        size,flags,group,effect_id,reserved=struct.unpack_from('<5I',blob,at)
        begin=at+20;end=begin+size
        if size<24 or end>len(blob):raise ValueError('Invalid effect extent')
        payload=blob[begin:end]
        if payload[:8]!=b'XF1G5200':raise ValueError('Unexpected G1FX version')
        if struct.unpack_from('<I',payload,8)[0]!=size:raise ValueError('Inner size mismatch')
        rows.append(dict(index=i,offset=at,size=size,flags=flags,group=group,
                         effect_id=effect_id,reserved=reserved,payload=payload))
        at=end
    if at!=len(blob):raise ValueError('Unparsed effect-bank suffix')
    return rows


def pack_effect_bank(rows):
    result=bytearray(struct.pack('<2I',0x01332d37,len(rows)))
    for row in rows:
        result+=struct.pack('<5I',len(row['payload']),row['flags'],row['group'],row['effect_id'],row['reserved'])
        result+=row['payload']
    return bytes(result)


def write_action_links():
    archive=Archive(SOURCE/'LINKDATA_1ST.BIN')
    actions=archive.get(1913);effects=archive.get(1916);controls=archive.get(1917)
    assert len(actions)==16+501*272 and struct.unpack_from('<I',actions)[0]==501
    assert len(effects)==16+301*112 and struct.unpack_from('<I',effects)[0]==301
    assert len(controls)==16+580*16 and struct.unpack_from('<I',controls)[0]==580
    linked=[]
    for state in [160,161,162,163,175,176,177,178,179,180,181,192,370]:
        action=actions[16+state*272:16+(state+1)*272]
        animation=struct.unpack_from('<H',action,176)[0]
        next_state=struct.unpack_from('<H',action,184)[0]
        fx=[];events=[]
        for i in range(301):
            row=effects[16+i*112:16+(i+1)*112]
            h=struct.unpack_from('<8H',row)
            if h[0]!=state:continue
            fx.append(dict(record=i,state=h[0],slot=h[1],effect=h[2],attachment_selector=h[3],
                           start_frame=h[4],end_frame=h[5],scale=struct.unpack_from('<3f',row,16)))
        for i in range(580):
            row=controls[16+i*16:16+(i+1)*16];h=struct.unpack('<8H',row)
            if h[0]==state:events.append(dict(record=i,type=h[1],argument=h[2],flags=h[3],frame=h[4]))
        linked.append(dict(state=state,animation=animation,next_state=next_state,effects=fx,events=events))
    by_state={r['state']:r for r in linked}
    assert (by_state[160]['animation'],by_state[160]['next_state'])==(539,175)
    assert (by_state[175]['animation'],by_state[175]['next_state'])==(540,176)
    assert by_state[176]['animation']==544 and by_state[370]['animation']==299
    assert [r['effect'] for r in by_state[370]['effects']]==[411]
    assert by_state[370]['effects'][0]['start_frame']==33
    assert [r['effect'] for r in by_state[175]['effects']]==[813,814,815,204]
    assert any(r['type']==4 and r['argument']==8 and r['frame']==116 for r in by_state[175]['events'])
    definitions={}
    for entry in [2319,2320,2321,2322,2323,2362]:
        for r in unpack_effect_bank(archive.get(entry)):
            definitions[r['effect_id']]=dict(archive_entry=entry,index=r['index'],size=r['size'])
    for row in linked:
        for fx in row['effects']:fx['definition']=definitions[fx['effect']]
    result=dict(source_archive=str(archive.path),action_table=1913,effect_events=1916,control_events=1917,
                action_stride=272,effect_stride=112,control_stride=16,actions=linked,
                smoke=dict(state=370,animation=299,effect=411,frame=33),
                musou=dict(entry=539,attack=540,recovery=544,control_event_frame=116,
                           impact_effects=[814,815],impact_start=120),
                note='Numeric links are read from source tables; interpreting control opcode4/argument8 as gunfire still needs runtime verification')
    (OUT/'ujiyasu-effect-links.json').write_text(json.dumps(result,indent=2))
    print('Source action/effect linkage PASS: special299/effect411;539->540->544, impact814/815 at120')
    return result


def main():
    OUT.mkdir(exist_ok=True)
    archive=Archive(SOURCE/'LINKDATA_1ST.BIN');banks=[]
    for entry in [2319,2320,2321,2322,2323,2362]:
        blob=archive.get(entry);rows=unpack_effect_bank(blob)
        assert pack_effect_bank(rows)==blob
        target=OUT/f'bank-{entry}';target.mkdir(exist_ok=True)
        (target/'source-bank.bin').write_bytes(blob)
        manifest=[]
        for row in rows:
            (target/f"effect-{row['effect_id']:04d}.g1e").write_bytes(row['payload'])
            manifest.append({k:v for k,v in row.items() if k!='payload'}|
                            dict(sha256=hashlib.sha256(row['payload']).hexdigest()))
        banks.append(dict(entry=entry,count=len(rows),roundtrip='byte-identical',effects=manifest))
    texture_reports=[]
    for entry in [2317,2318]:
        source=archive.get(entry)
        native,metadata=convert(source);checks=verify(native,source,metadata)
        (OUT/f'sw4-effect-textures-{entry}.g1t').write_bytes(native)
        texture_reports.append(dict(entry=entry,textures=len(metadata),bytes=len(native),
            sha256=hashlib.sha256(native).hexdigest(),metadata=metadata,checks=checks))
        if entry==2317:
            decoded=textures(source)
            for index in [117,121,122,123,124,125]:
                decoded[index]['image'].save(OUT/f'source-texture-{index:03d}.png')
    # Negative tests exercise bounds/version checks rather than only a happy
    # round-trip against the writer's own output.
    sample=archive.get(2362)
    for corrupt in [sample[:-1],sample+b'\0',sample[:8],b'BAD!'+sample[4:]]:
        try:unpack_effect_bank(corrupt)
        except ValueError:pass
        else:raise AssertionError('Malformed bank accepted')
    report=dict(source=str(archive.path),installed=False,banks=banks,textures=texture_reports,
        identity='2362 candidate from body/motion ordinal38; explicit event linkage pending',
        source_text='Throw a gas grenade. While in the gas, all attacks do elemental damage.',
        source_text_exe_file_offset='0x9f4700',
        pending=['G1FX emitter/timeline to native EFB translation',
                 'Resolve special and Musou event IDs against candidate bank',
                 'Smoke-volume lifetime/radius and equipped-element activation',
                 'Private in-game texture/definition slots; live rendering validation'],
        notes=['G1FX5200 is not native EFB; no raw donor container installed',
               'All supplied BC3 mip payloads and decoded base pixels retained exactly'])
    (OUT/'effect-import-preparation.json').write_text(json.dumps(report,indent=2))
    write_action_links()
    print('Extracted',sum(b['count'] for b in banks),'G1FX definitions; bank round-trip PASS')
    print('Converted',sum(t['textures'] for t in texture_reports),'native effect textures; all mip/base-pixel checks PASS')
    print('Malformed-bank checks PASS; runtime installation pending emitter conversion')


if __name__=='__main__':main()
