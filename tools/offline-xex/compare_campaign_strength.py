"""Read stock data and calculate explicit Normal/Hard player-vs-NPC scenarios.

No game launch, live reads, save changes or balance changes. Player stat schedules
are declared inputs, NOT a claim about automatic stat growth at each level.
"""
from pathlib import Path
import json
import struct
from xl_roster_inventory import Archive

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'tools/offline-xex/empires-difficulty'
f32=lambda x:struct.unpack('>f',struct.pack('>f',x))[0]
mul=lambda a,b:f32(f32(a)*f32(b))
add=lambda a,b:f32(f32(a)+f32(b))
fma=lambda a,b,c:f32(float(f32(a))*float(f32(b))+float(f32(c)))

archive=Archive('empires')
rdata=archive.rdata
def constant(address):
    return struct.unpack_from('>f',rdata,address-archive.rbase)[0]
constants={
    'level_base':constant(0x82000DE4),
    'level_step':constant(0x82052984),
    'territory_first':constant(0x82025698),
    'territory_second':constant(0x82007000),
    'one':constant(0x820B7E3C),
    'half':constant(0x820B7E68),
    'tenth':constant(0x82000C7C),
    'ratio_low':constant(0x82000B4C),
    'ratio_high':constant(0x820B7E6C),
    'q_scale':constant(0x82025600),
    'shared_square_scale':constant(0x82009D28),
}
# These addresses are decoded from the instruction captures; fail rather than
# silently replacing an unexpected stock constant with a guessed value.
assert abs(constants['half']-.5)<1e-7
assert abs(constants['tenth']-.1)<1e-7
assert abs(constants['q_scale']-.6)<1e-7
assert abs(constants['shared_square_scale']-.001)<1e-9

attack_table=[1]*10+[1.1,1.2,1.3,1.4,1.5,1.6,1.8,2,2.2,2.5]
own_thresholds=[2,4,6,8,10,13,16,19,21,24]
enemy_thresholds=[(2,1),(3,1),(4,1),(5,2),(6,2),(7,2),(8,2)]
def progression(own,enemy):
    assert own>=1 and enemy>=1 and own+enemy<=24
    score=2*sum(own>=t for t in own_thresholds)+sum(v for t,v in enemy_thresholds if enemy>=t)
    p=next((i for i,limit in enumerate([2,4,6,9,12,15,18]) if score<=limit),7)
    cap=4 if own<10 else 5 if own<15 else 6 if own<20 else 7
    return score,min(p,cap)

def components(own,enemy,level,difficulty):
    score,p=progression(own,enemy)
    q=min(19,int(mul(fma(difficulty,6,mul(2,p)),constants['q_scale'])))
    # 82322AA8 squares q+26, then multiplies by 0.001.
    shared=fma(p,constants['tenth'],mul((q+26)**2,constants['shared_square_scale']))
    level_factor=fma(level-1,constants['level_step'],constants['level_base'])
    territory=fma(mul(own-1,constants['territory_first']),constants['territory_second'],1)
    return dict(score=score,p=p,q=q,L=level_factor,S=shared,T=territory,Aq=f32(attack_table[q]))

unitbase=archive.get(66)
assert len(unitbase)==4+struct.unpack_from('>I',unitbase)[0]*44
def profile(index):
    at=4+index*44
    hp,musou,attack,defence=struct.unpack_from('>4H',unitbase,at+12)
    return dict(index=index,hp=hp,musou=musou,attack=attack,defence=defence)

def npc_stats(base,own,enemy,level,difficulty,troop_ratio=1):
    c=components(own,enemy,level,difficulty)
    factor=mul(c['L'],c['S'])
    attack_factor=mul(mul(factor,c['T']),c['Aq'])
    hp_base=int(mul(base['hp'],mul(add(c['L'],c['S']),.5)))
    hp=max(1,min(1000,int(mul(hp_base,max(.7,min(2,troop_ratio))))))
    return dict(attack=max(1,min(1000,int(mul(base['attack'],attack_factor)))),
                defence=max(1,min(1000,int(mul(base['defence'],factor)))),
                hp=hp,components=c)

def player_stats(raw_attack,raw_defence,hp,weapon_attack,attack_bonus=0,defence_bonus=0):
    # 821A6920/821A69C8 gather raw stats, skill bonuses and equipment.
    # 821A7E18 converts these into the player template, rows590/591.
    a=raw_attack+weapon_attack+attack_bonus
    d=raw_defence+defence_bonus
    return dict(attack=max(1,min(400,a-int((400-a)/8))),
                defence=max(1,min(350,d-int((350-d)/7))),hp=max(1,min(460,hp)))

weapon_table=rdata[0x82029F98-archive.rbase:0x82029F98-archive.rbase+121]
weapon_tiers=list(weapon_table[:4])
assert weapon_tiers==[20,29,37,45]

# Declared illustrative build schedule. Territory/level pairings and player
# growth values are assumptions, deliberately exposed for alternate builds.
stages=[
    dict(stage='Opening',own=1,enemy_fiefs=1,level=1,raw_attack=80,raw_defence=80,hp=180,tier=1),
    dict(stage='Early expansion',own=4,enemy_fiefs=3,level=5,raw_attack=110,raw_defence=110,hp=240,tier=2),
    dict(stage='Middle campaign',own=8,enemy_fiefs=5,level=10,raw_attack=150,raw_defence=150,hp=320,tier=3),
    dict(stage='Late campaign',own=15,enemy_fiefs=8,level=15,raw_attack=190,raw_defence=190,hp=400,tier=4),
    dict(stage='Near unification',own=20,enemy_fiefs=4,level=20,raw_attack=230,raw_defence=230,hp=460,tier=4),
]
results=[]
for stage in stages:
    p=player_stats(stage['raw_attack'],stage['raw_defence'],stage['hp'],weapon_tiers[stage['tier']-1])
    for difficulty,name in [(2,'Normal'),(3,'Hard')]:
        npc=npc_stats(profile(0),stage['own'],stage['enemy_fiefs'],stage['level'],difficulty)
        # Ratio terms ONLY: not final HP damage. Ranged-stat factors, attack
        # power, difficulty/side/world, status, skill and strategy stages omitted.
        outgoing=p['attack']/npc['defence']
        incoming=npc['attack']/p['defence']
        breaks={}
        for label,field,tier_attack in [('raw_attack','attack',weapon_tiers[stage['tier']-1]),('raw_defence','defence',0)]:
            candidates=[raw for raw in range(251) if player_stats(raw if field=='attack' else 0,raw if field=='defence' else 0,1,tier_attack)[field]>=npc[field]]
            breaks[label]=min(candidates) if candidates else None
        results.append(dict(**stage,difficulty=name,weapon_attack=weapon_tiers[stage['tier']-1],player=p,enemy=npc,
                            outgoing_attack_defence_term=outgoing,incoming_attack_defence_term=incoming,
                            enemy_to_player_ratio_term=incoming/outgoing,
                            enemy_hp_ratio=npc['hp']/p['hp'],break_even_raw_stats=breaks))

# Regression against the previously traced 6-vs-2, level10 worked case.
for d,expected in [(2,(3,10,1.596)),(3,(3,14,1.9))]:
    c=components(6,2,10,d)
    assert (c['p'],c['q'])==expected[:2] and abs(c['S']-expected[2])<1e-5
assert player_stats(80,80,180,20)==dict(attack=63,defence=42,hp=180)
assert player_stats(230,230,460,45)==dict(attack=260,defence=213,hp=460)
assert progression(20,4)==(19,7)
assert components(15,8,15,2)['p']==6
# Independently reproduce the prior difficulty comparison BEFORE integer caps.
reference=[components(6,2,10,d) for d in [2,3]]
attack_components=[mul(mul(c['L'],c['S']),c['Aq']) for c in reference]
assert abs(attack_components[1]/attack_components[0]-1.6234)<.0001
assert abs(reference[1]['S']/reference[0]['S']-1.1905)<.0001

sensitivity=[]
for raw in [80,110,150,190,230,250]:
    for tier,weapon in enumerate(weapon_tiers,1):
        sensitivity.append(dict(raw_attack=raw,raw_defence=raw,tier=tier,weapon_attack=weapon,
                                player=player_stats(raw,raw,460,weapon)))
report=dict(scope='Static common officer route; explicit illustrative player builds, not automatic growth or final damage',
            stock_profile=profile(0),secondary_profile=profile(169),constants=constants,
            weapons=weapon_tiers,results=results,player_sensitivity=sensitivity,
            excluded=['individual officer growth/training schedule','learned stat and combat skills','weapon attributes beyond base attack',
                      'ranged-stat damage factors','attack-power differences','formation and strategy modifiers',
                      'difficulty/side/world final-damage stages','low HP/morale states','unverified profile-specific branches'])
(OUT/'normal-hard-player-comparison.json').write_text(json.dumps(report,indent=2)+'\n')
md=[
    '# Player versus campaign-scaled officers: Normal and Hard',
    '',
    'Calculated 2026-12-04 from local retail Empires code and stock data. No game launch, save edits or balance changes.',
    '',
    '**Result:** In the declared test builds, Normal keeps the attack/defence ratio terms relatively close after the opening. Enemy health remains higher. Hard gives eligible enemies considerably more attack, especially later. This is a conditional stat comparison, not proof of universal duel balance or actual damage-per-hit equality.',
    '**Audit status:** The500-Attack Hard example is not a live NPC measurement or an established effective NPC cap. The inspected final actor-stat writer clamps at1000, but branch eligibility, source-profile preparation and all intervening modifiers still need verification for the specific enemy. Do not use this report to dismiss an observed in-game cap.',
    '',
    '## Inputs and assumptions',
    '',
    '- Stock `/etc/unitbase.bin` (archive entry66), record0: life381, attack51, defence74. This is one representative profile, not every officer.',
    '- Common officer scaling route, with enemy-specific attack eligibility enabled. Profile-specific/model multipliers are held at1.',
    '- Equal army troop totals, so enemy health troop-ratio multiplier is1. No buffs, formations, low-morale penalty, low-HP protection or elemental damage.',
    '- One player. Listed player level supplies the enemy level-scaling input.',
    '- Raw player stats and HP below are explicit illustrative inputs. They are NOT a traced promise that level-ups automatically produce these values. Training, character caps, growth and skill acquisition vary.',
    '- Weapons20/29/37/45 are the actual first stock four-tier attack sequence, also used by the imported Toshiie items. A fourth weapon is assumed earned; blacksmith advancement alone does not guarantee it.',
    '- No learned stat-skill bonuses or weapon attributes beyond base weapon attack. Sensitivity table in JSON permits other build choices.',
    '- The map has24 fiefs. Correction: the earlier24/8 and20/5 splits were invalid; the end-stage example is20/4. Its score19 still gives progression7, so this correction does not change that row\'s numerical stats.',
    '',
    '| Stage | Your/enemy fiefs | Player level | Raw attack/defence | HP | Weapon tier / attack |',
    '|---|---:|---:|---:|---:|---:|',
]
for s in stages:
    md.append(f"| {s['stage']} | {s['own']}/{s['enemy_fiefs']} | {s['level']} | {s['raw_attack']}/{s['raw_defence']} | {s['hp']} | {s['tier']} / {weapon_tiers[s['tier']-1]} |")
md += [
    '', '## Player conversion', '',
    'Let X = raw Attack + weapon base attack + applicable attack bonuses, and Y = raw Defence + applicable defence bonuses.',
    'These are different from the internal combat stats below. The character-info UI at822ED048 reads821A6920 and formats its result directly, before the player template conversion. Thus the end-stage example has275 combined Attack before conversion, not260 on that UI path. No universal displayed500 cap was established in this trace.',
    '', '```text',
    'Player combat Attack  = clamp(X - trunc((400-X)/8), 1, 400)',
    'Player combat Defence = clamp(Y - trunc((350-Y)/7), 1, 350)',
    'Player template HP    = clamp(raw life + applicable life bonuses, 1, 460)',
    '```', '',
    'Sources:821A6920 gathers Attack;821A69C8 gathers Defence;821A7D68 reads weapon attributes and adds base weapon Attack for property2;821A7E18 writes the player template rows590/591.823163E8 copies its stats into the player roster profile.82140230 bypasses NPC scaling for player-controlled actors.',
    '', '## Enemy conversion', '',
    'p is the territorial progression rating0..7. d=2 for Normal,3 for Hard; displayed player level is n.',
    '', '```text',
    'q = min(19, trunc((2*p + 6*d)*0.6))',
    'L = 0.9 + 0.012121211737394333*(n-1)',
    'S = 0.001*(q+26)^2 + 0.1*p',
    'T = 1 + (your_fiefs-1)/69',
    'Enemy Attack  = trunc(baseAttack * L*S*T * extraAttack[q]), capped1..1000',
    'Enemy Defence = trunc(baseDefence * L*S), capped1..1000',
    'Enemy HP      = trunc(trunc(baseHP*(L+S)/2) * troopBalance), capped1..1000',
    '```', '',
    'The calculator preserves the source float32 operation order (including the two territory-factor constants), rather than assuming real-number arithmetic. extraAttack[q] is1 up to q9, then1.1,1.2,1.3,1.4,1.5,1.6,1.8,2.0,2.2,2.5 at q10..19.',
    '', 'Sources:82322820 (territorial p),82322788(q),82322AA8(shared base),82258030(L),8213DAF8(attack/defence scaling),8213DDD0(HP),82322568(troop balance).',
    '', '## Calculated stats', '',
    '| Stage | Difficulty | p / q | Player Attack / Defence / HP | Enemy Attack / Defence / HP |',
    '|---|---|---:|---:|---:|',
]
for r in results:
    p,n,c=r['player'],r['enemy'],r['enemy']['components']
    md.append(f"| {r['stage']} | {r['difficulty']} | {c['p']} / {c['q']} | {p['attack']} / {p['defence']} / {p['hp']} | {n['attack']} / {n['defence']} / {n['hp']} |")
md += ['', '## Ratio terms for otherwise matched-power hits', '',
       'Compare player Attack/enemy Defence with enemy Attack/player Defence. These are only the core Attack/Defence terms. They exclude attack power, conditional stat142 factors and every later damage stage; do not call them final HP damage or a universal Hard multiplier.', '',
       '| Stage | Difficulty | Player A / enemy D | Enemy A / player D | Enemy term / player term | Enemy HP / player HP |',
       '|---|---|---:|---:|---:|---:|']
for r in results:
    md.append(f"| {r['stage']} | {r['difficulty']} | {r['outgoing_attack_defence_term']:.3f} | {r['incoming_attack_defence_term']:.3f} | {r['enemy_to_player_ratio_term']:.3f} | {r['enemy_hp_ratio']:.3f} |")
md += ['', '## Required raw stats to match the enemy', '',
       'This removes the assumed growth schedule: these are the player raw stats needed to equal the enemy Attack or Defence separately, using that stage\'s weapon and no bonuses. A dash means raw0..250 cannot match it without additional bonuses.250 is the expanded-cap raw-stat ceiling in the traced stat setters; individual character caps may be lower.', '',
       '| Stage | Difficulty | Required raw Attack | Required raw Defence |',
       '|---|---|---:|---:|']
for r in results:
    b=r['break_even_raw_stats']
    md.append(f"| {r['stage']} | {r['difficulty']} | {b['raw_attack'] if b['raw_attack'] is not None else 'Above250 / bonuses needed'} | {b['raw_defence']} |")
md += ['', '## Worked end-stage example', '',
       'Player: raw Attack230 + fourth-weapon45 =275. Combat Attack=275-trunc(125/8)=260. Raw Defence230 becomes230-trunc(120/7)=213. Assumed HP460.', '']
for name in ['Normal','Hard']:
    r=next(r for r in results if r['stage']=='Near unification' and r['difficulty']==name)
    c=r['enemy']['components'];n=r['enemy']
    md += [f"**{name}:** p={c['p']}, q={c['q']}; L={c['L']:.9f}, S={c['S']:.9f}, T={c['T']:.9f}, extraAttack={c['Aq']:.3f}.",
           f"Attack=trunc(51*L*S*T*extraAttack)={n['attack']}; Defence=trunc(74*L*S)={n['defence']}; HP=trunc(381*(L+S)/2)={n['hp']} at equal troop totals.",
           f"Ratio terms: player260/{n['defence']}={r['outgoing_attack_defence_term']:.3f}; enemy{n['attack']}/213={r['incoming_attack_defence_term']:.3f}.", '']
md += ['## Interpretation and limits', '',
       '- Normal can approximate a developed player\'s attack/defence exchange terms in these examples; it is not equal HP or identical raw stats. Undertraining or stronger equipment changes the comparison.',
       '- Hard has a larger late-campaign attack gap. The gap is produced by shared scaling plus the extra eligible-enemy attack table, not just one flat difficulty multiplier.',
       '- Enemy HP is higher than these test-player HP values even on Normal. Having twice as many troops can further double the calculated enemy health up to the1000 cap.',
       '- Skills, weapon attributes, formations, different character profiles, attack powers, crowd control, aggression, blocking, element effects and player control can dominate actual combat. These calculations do not quantify those.',
       '- Automatic level-up growth and actual save-specific player builds were not reconstructed here. Use the break-even table and JSON sensitivity grid to compare a particular build without pretending all level20 officers are identical.',
       '- Validation: original archive count/record dimensions and four weapon values checked; raw constants read directly from original rdata; previous6-vs-2 Normal/Hard worked results independently reproduced; player conversion, progression caps and valid fief totals asserted.',
       '', 'Reproduce: `python tools/offline-xex/compare_campaign_strength.py`. Full inputs and float values are in `normal-hard-player-comparison.json` beside this report.', '']
(ROOT/'empires-rex10/docs/NORMAL-HARD-STRENGTH-COMPARISON.md').write_text('\n'.join(md))
print('Stock profile:',profile(0),'weapon tiers:',weapon_tiers)
for r in results:
    print(r['stage'],r['difficulty'],'p/q',r['enemy']['components']['p'],r['enemy']['components']['q'],
          'player',r['player'],'enemy',{k:r['enemy'][k] for k in ['attack','defence','hp']},
          'enemy/player ratio term',round(r['enemy_to_player_ratio_term'],3),'break-even',r['break_even_raw_stats'])
print('PASS: stock table validation, native constants, worked-example regressions, player conversion and campaign caps')
