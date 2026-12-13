# Player versus campaign-scaled officers: Normal and Hard

Calculated 2026-12-04 from local retail Empires code and stock data. No game launch, save edits or balance changes.

**Result:** In the declared test builds, Normal keeps the attack/defence ratio terms relatively close after the opening. Enemy health remains higher. Hard gives eligible enemies considerably more attack, especially later. This is a conditional stat comparison, not proof of universal duel balance or actual damage-per-hit equality.
**Audit status:** The500-Attack Hard example is not a live NPC measurement or an established effective NPC cap. The inspected final actor-stat writer clamps at1000, but branch eligibility, source-profile preparation and all intervening modifiers still need verification for the specific enemy. Do not use this report to dismiss an observed in-game cap.

## Inputs and assumptions

- Stock `/etc/unitbase.bin` (archive entry66), record0: life381, attack51, defence74. This is one representative profile, not every officer.
- Common officer scaling route, with enemy-specific attack eligibility enabled. Profile-specific/model multipliers are held at1.
- Equal army troop totals, so enemy health troop-ratio multiplier is1. No buffs, formations, low-morale penalty, low-HP protection or elemental damage.
- One player. Listed player level supplies the enemy level-scaling input.
- Raw player stats and HP below are explicit illustrative inputs. They are NOT a traced promise that level-ups automatically produce these values. Training, character caps, growth and skill acquisition vary.
- Weapons20/29/37/45 are the actual first stock four-tier attack sequence, also used by the imported Toshiie items. A fourth weapon is assumed earned; blacksmith advancement alone does not guarantee it.
- No learned stat-skill bonuses or weapon attributes beyond base weapon attack. Sensitivity table in JSON permits other build choices.
- The map has24 fiefs. Correction: the earlier24/8 and20/5 splits were invalid; the end-stage example is20/4. Its score19 still gives progression7, so this correction does not change that row's numerical stats.

| Stage | Your/enemy fiefs | Player level | Raw attack/defence | HP | Weapon tier / attack |
|---|---:|---:|---:|---:|---:|
| Opening | 1/1 | 1 | 80/80 | 180 | 1 / 20 |
| Early expansion | 4/3 | 5 | 110/110 | 240 | 2 / 29 |
| Middle campaign | 8/5 | 10 | 150/150 | 320 | 3 / 37 |
| Late campaign | 15/8 | 15 | 190/190 | 400 | 4 / 45 |
| Near unification | 20/4 | 20 | 230/230 | 460 | 4 / 45 |

## Player conversion

Let X = raw Attack + weapon base attack + applicable attack bonuses, and Y = raw Defence + applicable defence bonuses.
These are different from the internal combat stats below. The character-info UI at822ED048 reads821A6920 and formats its result directly, before the player template conversion. Thus the end-stage example has275 combined Attack before conversion, not260 on that UI path. No universal displayed500 cap was established in this trace.

```text
Player combat Attack  = clamp(X - trunc((400-X)/8), 1, 400)
Player combat Defence = clamp(Y - trunc((350-Y)/7), 1, 350)
Player template HP    = clamp(raw life + applicable life bonuses, 1, 460)
```

Sources:821A6920 gathers Attack;821A69C8 gathers Defence;821A7D68 reads weapon attributes and adds base weapon Attack for property2;821A7E18 writes the player template rows590/591.823163E8 copies its stats into the player roster profile.82140230 bypasses NPC scaling for player-controlled actors.

## Enemy conversion

p is the territorial progression rating0..7. d=2 for Normal,3 for Hard; displayed player level is n.

```text
q = min(19, trunc((2*p + 6*d)*0.6))
L = 0.9 + 0.012121211737394333*(n-1)
S = 0.001*(q+26)^2 + 0.1*p
T = 1 + (your_fiefs-1)/69
Enemy Attack  = trunc(baseAttack * L*S*T * extraAttack[q]), capped1..1000
Enemy Defence = trunc(baseDefence * L*S), capped1..1000
Enemy HP      = trunc(trunc(baseHP*(L+S)/2) * troopBalance), capped1..1000
```

The calculator preserves the source float32 operation order (including the two territory-factor constants), rather than assuming real-number arithmetic. extraAttack[q] is1 up to q9, then1.1,1.2,1.3,1.4,1.5,1.6,1.8,2.0,2.2,2.5 at q10..19.

Sources:82322820 (territorial p),82322788(q),82322AA8(shared base),82258030(L),8213DAF8(attack/defence scaling),8213DDD0(HP),82322568(troop balance).

## Calculated stats

| Stage | Difficulty | p / q | Player Attack / Defence / HP | Enemy Attack / Defence / HP |
|---|---|---:|---:|---:|
| Opening | Normal | 0 / 7 | 63 / 42 / 180 | 49 / 72 / 378 |
| Opening | Hard | 0 / 10 | 63 / 42 / 180 | 65 / 86 / 418 |
| Early expansion | Normal | 2 / 9 | 107 / 76 / 240 | 71 / 100 / 452 |
| Early expansion | Hard | 2 / 13 | 107 / 76 / 240 | 121 / 120 / 508 |
| Middle campaign | Normal | 4 / 12 | 161 / 122 / 320 | 135 / 137 / 543 |
| Middle campaign | Hard | 4 / 15 | 161 / 122 / 320 | 188 / 155 / 588 |
| Late campaign | Normal | 6 / 14 | 215 / 168 / 400 | 216 / 174 / 622 |
| Late campaign | Hard | 6 / 18 | 215 / 168 / 400 | 366 / 200 / 686 |
| Near unification | Normal | 7 / 15 | 260 / 213 / 460 | 280 / 199 / 668 |
| Near unification | Hard | 7 / 19 | 260 / 213 / 460 | 500 / 227 / 734 |

## Ratio terms for otherwise matched-power hits

Compare player Attack/enemy Defence with enemy Attack/player Defence. These are only the core Attack/Defence terms. They exclude attack power, conditional stat142 factors and every later damage stage; do not call them final HP damage or a universal Hard multiplier.

| Stage | Difficulty | Player A / enemy D | Enemy A / player D | Enemy term / player term | Enemy HP / player HP |
|---|---|---:|---:|---:|---:|
| Opening | Normal | 0.875 | 1.167 | 1.333 | 2.100 |
| Opening | Hard | 0.733 | 1.548 | 2.113 | 2.322 |
| Early expansion | Normal | 1.070 | 0.934 | 0.873 | 1.883 |
| Early expansion | Hard | 0.892 | 1.592 | 1.786 | 2.117 |
| Middle campaign | Normal | 1.175 | 1.107 | 0.942 | 1.697 |
| Middle campaign | Hard | 1.039 | 1.541 | 1.484 | 1.837 |
| Late campaign | Normal | 1.236 | 1.286 | 1.041 | 1.555 |
| Late campaign | Hard | 1.075 | 2.179 | 2.027 | 1.715 |
| Near unification | Normal | 1.307 | 1.315 | 1.006 | 1.452 |
| Near unification | Hard | 1.145 | 2.347 | 2.049 | 1.596 |

## Required raw stats to match the enemy

This removes the assumed growth schedule: these are the player raw stats needed to equal the enemy Attack or Defence separately, using that stage's weapon and no bonuses. A dash means raw0..250 cannot match it without additional bonuses.250 is the expanded-cap raw-stat ceiling in the traced stat setters; individual character caps may be lower.

| Stage | Difficulty | Required raw Attack | Required raw Defence |
|---|---|---:|---:|
| Opening | Normal | 68 | 106 |
| Opening | Hard | 82 | 119 |
| Early expansion | Normal | 78 | 131 |
| Early expansion | Hard | 123 | 148 |
| Middle campaign | Normal | 127 | 163 |
| Middle campaign | Hard | 174 | 179 |
| Late campaign | Normal | 191 | 196 |
| Late campaign | Hard | Above250 / bonuses needed | 218 |
| Near unification | Normal | 248 | 218 |
| Near unification | Hard | Above250 / bonuses needed | 242 |

## Worked end-stage example

Player: raw Attack230 + fourth-weapon45 =275. Combat Attack=275-trunc(125/8)=260. Raw Defence230 becomes230-trunc(120/7)=213. Assumed HP460.

**Normal:** p=7, q=15; L=1.130303025, S=2.381000042, T=1.275362372, extraAttack=1.600.
Attack=trunc(51*L*S*T*extraAttack)=280; Defence=trunc(74*L*S)=199; HP=trunc(381*(L+S)/2)=668 at equal troop totals.
Ratio terms: player260/199=1.307; enemy280/213=1.315.

**Hard:** p=7, q=19; L=1.130303025, S=2.725000143, T=1.275362372, extraAttack=2.500.
Attack=trunc(51*L*S*T*extraAttack)=500; Defence=trunc(74*L*S)=227; HP=trunc(381*(L+S)/2)=734 at equal troop totals.
Ratio terms: player260/227=1.145; enemy500/213=2.347.

## Interpretation and limits

- Normal can approximate a developed player's attack/defence exchange terms in these examples; it is not equal HP or identical raw stats. Undertraining or stronger equipment changes the comparison.
- Hard has a larger late-campaign attack gap. The gap is produced by shared scaling plus the extra eligible-enemy attack table, not just one flat difficulty multiplier.
- Enemy HP is higher than these test-player HP values even on Normal. Having twice as many troops can further double the calculated enemy health up to the1000 cap.
- Skills, weapon attributes, formations, different character profiles, attack powers, crowd control, aggression, blocking, element effects and player control can dominate actual combat. These calculations do not quantify those.
- Automatic level-up growth and actual save-specific player builds were not reconstructed here. Use the break-even table and JSON sensitivity grid to compare a particular build without pretending all level20 officers are identical.
- Validation: original archive count/record dimensions and four weapon values checked; raw constants read directly from original rdata; previous6-vs-2 Normal/Hard worked results independently reproduced; player conversion, progression caps and valid fief totals asserted.

Reproduce: `python tools/offline-xex/compare_campaign_strength.py`. Full inputs and float values are in `normal-hard-player-comparison.json` beside this report.
