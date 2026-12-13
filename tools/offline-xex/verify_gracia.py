"""Independently verify prepared Gracia assets against local Xbox XL originals."""
import hashlib
import json
import struct

from xl_roster_inventory import Archive
from prepare_gracia import OUT, extract_texture
from prepare_xl_buff_effects import records


def verify_all():
    manifest=json.loads((OUT/'manifest.json').read_text())
    donor=Archive('xl')
    for name,row in manifest['outputs'].items():
        data=(OUT/name).read_bytes()
        assert len(data)==row['bytes'],name
        assert hashlib.sha256(data).hexdigest()==row['sha256'],name
    # Every body component, alternate texture, HUD and auxiliary PAC is exact.
    direct={'body-texture.g1t':620,'body-mesh.g1m':621,'face-animation.g1a':622,
            'body-ogs.pac':623,'body-oge.pac':624,'body-alternate-texture.g1t':829,
            'hud-portrait.g1t':61,'player.pac':891,'projectile-bank-source.bt2':454}
    for name,index in direct.items():
        assert (OUT/name).read_bytes()==donor.get(index),name
    source=donor.get(890)
    converted=(OUT/'action-converted.candidate.pac').read_bytes()
    start=struct.unpack_from('>I',source,16)[0]
    count,attacks=struct.unpack_from('>II',source,start+8)
    assert (count,attacks)==(290,140)
    assert source[:start]==converted[:start]
    attack_start=start+16+count*32
    assert len(converted)==attack_start+attacks*48
    for i in range(count):
        a=source[start+16+i*32:start+16+(i+1)*32]
        b=converted[start+16+i*32:start+16+(i+1)*32]
        assert a[:20]==b[:20] and b[20:24]==bytes(4) and a[24:]==b[24:]
    mapping={row['donor']:row['private'] for row in manifest['projectiles'] if row['private'] is not None}
    assert len(mapping)==len(set(mapping.values()))
    assert all(214<=target<255 for target in mapping.values())
    for i in range(attacks):
        a=source[attack_start+i*60:attack_start+(i+1)*60]
        b=converted[attack_start+i*48:attack_start+(i+1)*48]
        projectile=struct.unpack_from('>H',a,24)[0]
        expected=255 if projectile==65535 else mapping.get(projectile,projectile)
        assert b==a[:24]+bytes([expected])+a[32:35]+a[36:44]+a[48:60]
    for i in range(4):
        assert extract_texture((OUT/'portraits.tl').read_bytes(),i)==extract_texture(donor.get(26),112+i)
        assert extract_texture((OUT/'weapon-pictures.tl').read_bytes(),i)==extract_texture(donor.get(75),140+i)
    equip=(OUT/'weapon-equipment.candidate.bin').read_bytes()
    inventory=(OUT/'weapon-items.candidate.bin').read_bytes()
    assert inventory[:8]==b'XLWI\0\0\0\4'
    source_equip=donor.get(451)
    for i in range(4):
        a=source_equip[(140+i)*48:(141+i)*48]
        b=equip[i*32:(i+1)*32]
        assert b[:3]==bytes([32,i,a[34]]) and b[19:]==a[35:48]
        for slot in range(8):
            model,bone=struct.unpack_from('>HH',a,2+slot*4)
            expected=255 if model==65535 else model+76 if model<175 else model+75
            assert b[3+slot*2:5+slot*2]==bytes([expected,bone])
        item=inventory[8+i*96:8+(i+1)*96]
        assert struct.unpack_from('>2I',item)==(140+i,149+i)
        assert item[12]==176+i and item[30]==2*(i+1)
    # The fourth retains source element and eight attribute ID/value pairs.
    fixed=donor.rdata[0x8800F56A-donor.rbase+28*19:0x8800F56A-donor.rbase+29*19]
    fourth=inventory[8+3*96+12:8+3*96+32]
    assert fourth[1]==fixed[1] and fourth[2:10]==fixed[3:11] and fourth[10:18]==fixed[11:19]
    definitions=records(donor.get(donor.names.index('/effect/EFFECT_DEF_ALL_ORIG_1P.BIN')))
    for i in manifest['effect_definitions']:
        assert (OUT/f'effect-source-{i:03d}.efb').read_bytes()==definitions[i]
    audit=json.loads((OUT/'new-slot-audit.json').read_text())
    assert audit['invalid_officer_sentinel']==415
    assert manifest['custom_slots_preserved']==list(range(400,415))
    assert not manifest['installed'] and not manifest['game_launched']
    result=dict(status='PASS',verified_files=len(manifest['outputs']),control_states=count,
                converted_attacks=attacks,exact_portraits=4,weapon_tiers=4,
                exact_effect_definitions=len(manifest['effect_definitions']),
                runtime_verified=False,new_campaign_slot_enabled=False)
    (OUT/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    verify_all()
