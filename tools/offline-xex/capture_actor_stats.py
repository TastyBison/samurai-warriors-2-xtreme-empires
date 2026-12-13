"""Bounded read-only snapshot of the known Empires combat-stat pool.

Does not pause, inject, write process memory or change game state. Validates the
guest mapping against retail code before interpreting addresses. Pass a PID.
"""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import sys,json,struct,datetime

ROOT=Path(__file__).resolve().parents[2]
pid=int(sys.argv[1])
k=c.WinDLL('kernel32',use_last_error=True)
k.OpenProcess.argtypes=[w.DWORD,w.BOOL,w.DWORD];k.OpenProcess.restype=w.HANDLE
k.ReadProcessMemory.argtypes=[w.HANDLE,c.c_void_p,c.c_void_p,c.c_size_t,c.POINTER(c.c_size_t)]
k.ReadProcessMemory.restype=w.BOOL
k.CloseHandle.argtypes=[w.HANDLE]
h=k.OpenProcess(0x10,False,pid) # PROCESS_VM_READ only
if not h:raise OSError(c.get_last_error(),'OpenProcess(PROCESS_VM_READ)')
def read_host(address,length):
    b=c.create_string_buffer(length);n=c.c_size_t()
    if not k.ReadProcessMemory(h,c.c_void_p(address),b,length,c.byref(n)) or n.value!=length:
        raise OSError(c.get_last_error(),f'ReadProcessMemory at {address:#x}, {length} bytes')
    return b.raw
try:
    membase=0x100000000
    def read(address,length):return read_host(membase+address,length)
    retail=(ROOT/'tools/offline-xex/empires/820D0000_.text.bin').read_bytes()[:32]
    assert read(0x820D0000,32)==retail,'Guest mapping/code does not match retail reference'
    u32=lambda b,a:struct.unpack_from('>I',b,a)[0]
    s16=lambda b,a:struct.unpack_from('>h',b,a)[0]
    f32=lambda b,a:struct.unpack_from('>f',b,a)[0]
    control_base=0x8259D050+2*65536-24980
    player_ptrs=list(struct.unpack('>2I',read(control_base,8)))
    battle_base=((-32153<<16)-23192)&0xffffffff
    globals=read(battle_base,616)
    # Stride192 and origin are established by 82141550 / 82140770.
    pool_base=0x8259D050+65536+192
    player_slots=[(p-pool_base)//192 for p in player_ptrs if p>=pool_base and (p-pool_base)%192==0]
    count=max([128]+[i+1 for i in player_slots])
    assert count<=256,'Unexpected player pointer outside the bounded pool snapshot'
    pool=read(pool_base,192*count)
    actors=[]
    for i in range(count):
        b=pool[i*192:(i+1)*192];address=pool_base+i*192
        flags=u32(b,184)
        if not(flags&1) or not u32(b,20):continue
        unit=u32(b,16)
        record=dict(slot=i,address=hex(address),player_pointer=address in player_ptrs,
                    flags=hex(flags),unit=hex(unit),body=hex(u32(b,20)),
                    hp_max=s16(b,128),hp_current=s16(b,130),attack=s16(b,138),
                    defence=s16(b,140),stat142=s16(b,142),attack_multiplier=f32(b,152),
                    defence_multiplier=f32(b,156),actor127=b[127],effective_level_index=b[123])
        if unit:
            try:
                ub=read(unit,136)
                record.update(side=ub[121],profile=ub[117],unit_flags=hex(u32(ub,128)),
                              unit_class126=ub[126],profile_pointer=hex(u32(ub,8)))
                if u32(ub,8):
                    profile=read(u32(ub,8),44)
                    record['base_profile']=dict(hp=s16(profile,12),attack=s16(profile,16),defence=s16(profile,18))
            except OSError as e:record['unit_read_error']=str(e)
        actors.append(record)
    officer_records=[]
    if len(sys.argv)>2:
        pointer_address=(((-32163<<16)+8348+8)&0xffffffff)
        officer_base=u32(read(pointer_address,4),0)
        for raw_id in sys.argv[2:]:
            officer=int(raw_id);assert 0<=officer<415
            record=read(officer_base+officer*156,156)
            officer_records.append(dict(officer_id=officer,level_index=record[84],
                                        displayed_level=record[84]+1,
                                        clan_id=record[82],
                                        stored_attack=record[89],stored_defence=record[90],
                                        stored_life=struct.unpack_from('>H',record,76)[0]))
    territory_counts={}
    if officer_records:
        territory_pointer=u32(read((((-32163<<16)+8348)&0xffffffff),4),0)
        territories=read(territory_pointer,24*20)
        for index in range(24):
            owner=struct.unpack_from('>H',territories,index*20+16)[0]
            territory_counts[str(owner)]=territory_counts.get(str(owner),0)+1
    result=dict(pid=pid,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                read_only=True,non_atomic_snapshot=True,game_paused=False,
                difficulty=globals[37],p=u32(globals,588),q=u32(globals,592),
                shared=f32(globals,596),level_factor=f32(globals,604),
                player_pointers=[hex(p) for p in player_ptrs],officer_records=officer_records,
                full_map_24_fief_owner_counts=territory_counts,actors=actors)
    out=ROOT/'empires-rex10/captures/2026-12-04/attack-audit'
    out.mkdir(parents=True,exist_ok=True)
    (out/f'live-actor-stats-{pid}.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='actors'},indent=2))
    print('Active actors:',len(actors))
    for actor in actors:
        if actor.get('player_pointer') or int(actor['flags'],16)&0x80:
            print(json.dumps(actor))
finally:k.CloseHandle(h)
