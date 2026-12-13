"""Adjust only dash174 in the private travel file; takes effect next game launch.

The running client loads this asset once, then closes it. Atomic replacement
never modifies its live copy or any archive, executable or animation bank.
"""
import hashlib,json,os,struct
from pathlib import Path
from ujiyasu_dash_settings import DASH_TRAVEL_SCALE
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'empires-sw4-ujiyasu/donor/ujiyasu/native-conversion'
RUNTIME=ROOT/'empires-sw4-ujiyasu/runtime/mods/xl-roster/sw4-root-motion.bin'

def records(blob):
    assert blob[:4]==b'SWRM' and struct.unpack_from('>I',blob,4)[0]==2
    rows={};at=12
    for _ in range(struct.unpack_from('>I',blob,8)[0]):
        state,count=struct.unpack_from('>2H',blob,at);end=at+8+count*8
        assert state not in rows and end<=len(blob)
        rows[state]=blob[at:end];at=end
    assert at==len(blob)
    return rows

def main():
    before=RUNTIME.read_bytes();current=records(before)
    baseline=OUT/'hyper-dash-full-range-root-motion.bin'
    if not baseline.exists():baseline.write_bytes(before)
    full=records(baseline.read_bytes())[174];duration=struct.unpack_from('>f',full,4)[0]
    assert len(full)==8+82*8 and abs(duration-1.35)<.001
    values=struct.unpack_from('>'+str((len(full)-8)//4)+'f',full,8)
    assert 1030<max(abs(v) for v in values)<1040
    scaled=full[:8]+struct.pack('>'+str(len(values))+'f',*(v*DASH_TRAVEL_SCALE for v in values))
    replacement=before[:12]+b''.join(scaled if state==174 else row for state,row in current.items())
    after=records(replacement)
    assert all(after[s]==r for s,r in current.items() if s!=174)
    assert after[174][:8]==current[174][:8]
    for name in [OUT/'sw4-expanded-root-motion.bin',RUNTIME]:
        temp=name.with_name(name.name+'.dash-tmp');temp.write_bytes(replacement);os.replace(temp,name)
    report=dict(dash_travel_scale=DASH_TRAVEL_SCALE,forward_distance_before=values[-1],
                forward_distance_after=values[-1]*DASH_TRAVEL_SCALE,animation_and_hit_timing_unchanged=True,
                other_travel_curves_unchanged=True,takes_effect='Next SW4 test launch',game_launched=False,
                sha256=hashlib.sha256(replacement).hexdigest())
    (OUT/'dash-range-adjustment.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))

if __name__=='__main__':main()
