# Requested quality-of-life changes

Recorded 2026-11-19. These are requested features, not implemented behavior.
The XL roster import remains the current development task.

## Officer lock-on

- Use the user's Dynasty Warriors 3 remake comparison as the intended reference.
- Target generals and captains only; ordinary soldiers must not be eligible.
- Exact controls, camera tracking and target-switching behavior still need design
  and verification. Do not assume additional behavior from the reference game.

## Soldier visibility

- User reports soldiers becoming visible very late, more noticeably than in
  either PS2 version. Rendering versus simulation/spawn limits are not yet traced.
- Requested result: no simultaneous on-screen soldier display cap; render active
  soldiers within view without the current late appearance.
- Investigate crowd culling and draw distance separately from simulation limits.
  Measure performance before deciding implementation limits or optional settings.

## Field of view

- User requests increased camera FOV.
- Proposed implementation: adjustable FOV with the original setting available;
  range, camera behavior and UI compatibility remain to be verified.

## Troop reinforcements and battlefield balance

Recorded 2026-12-04. Design notes only; no gameplay changes implemented.

- Replace nearby reinforcement pop-in with soldiers entering through locations
  corresponding to the original Reserve Captain entrances. Select an entrance
  according to the closest base owned by the reinforcing army.
- Keep Base Captains and existing reinforcement spawning from other bases.
- Entrances immediately beside a base must not allow continuous reinforcement
  flooding into that base. The exact spawn restriction remains to be designed.
- Increase the maximum number of active battlefield soldiers and increase the
  number rendered simultaneously. Treat simulation/spawn capacity and rendering
  capacity as separate limits; exact values are not yet specified.
- Increase ordinary soldiers' attack participation/frequency. User reports that
  troops currently feel primarily defensive and do not attack often enough;
  intended result is that soldiers contribute more offensively in battle.
- Trace attack timing and concurrent-attacker restrictions before choosing
  tuning values. No specific troop caps or aggression multipliers are approved.

### Camp assault example

User observation, 2026-12-04: when attacking a camp, ordinary soldiers generally
remain outside, behind the generals. Some enter occasionally, but the army does
not consistently advance into the camp and participate in the assault.
Screenshot reference: `C:/Users/kille/AppData/Local/Temp/codex-clipboard-15106206-6119-4547-9385-f057306775b7.png`.

- Intended behavior: attacking soldiers advance into the camp and engage its
  defenders alongside their officers, rather than habitually hanging back.
- Investigate officer-follow distance, formation positioning, group movement
  destinations, entrance navigation/congestion, and engagement-distance rules
  separately from attack cooldowns/concurrent-attacker limits. These are
  candidate causes, not established explanations from the screenshot.
- Increasing rendered/active troop counts alone will not establish that camp
  assault movement and engagement work correctly; verify those behaviors too.

### Proposed troop movement options

User proposal, 2026-12-04; alternatives to evaluate, not a final selected rule:

- Soldiers move toward the closest base, whether allied or enemy.
- Alternatively, soldiers gradually stream toward their commanding general's
  current target instead of remaining behind the general's position.

Keep the distinction between following an officer's position and advancing
toward that officer's objective. The latter should allow soldiers to continue
into a camp during an assault. Whether to combine these options, and what
soldiers do upon reaching an allied base, remain unspecified.

## Broader direction

The user wants additional quality-of-life improvements inspired by Dynasty
Warriors 3 remake. Only the concrete requests above are specified so far.

## Captured retainers changing allegiance

Reported 2026-12-04: the user's officers can be taken prisoner and subsequently
join the enemy, including officers designated as Four Guardians.

- Investigate post-capture recruitment separately from the battle capture check.
  The traced battle capture predicate does not read loyalty/rank/relationships;
  this explains capture eligibility, not acceptance of enemy recruitment.
- Trace preservation of original allegiance, loyalty-related fields and Four
  Guardians status through capture, battle results and enemy recruitment.
- Distinguish a surviving player faction losing individual prisoners from
  postwar transfers after complete faction destruction.
- Specific officers and faction-survival details are pending. No cause or
  immunity rule established; no loyalty or recruitment gameplay changes made.

## Leader defeat protection

Requested 2026-12-04. Design note only; no gameplay changes implemented.

- Remove the protection that requires the player personally to defeat a leader,
  allowing AI-controlled officers to defeat that leader as well.
- Apply this change only when attacking a ruler's fief and in defensive battles.
  Do not extend it to other battle types without a further request.
- Trace the relevant lethal-damage/defeat protections and battle-type checks
  before implementing. Verify normal victory/defeat processing when an AI
  officer lands the finishing blow, including combat outside render range.

## Shared player and AI Attack / Defence rules

Requested 2026-12-04. Balance direction only; not implemented.

- Calculate character officers' Attack and Defence from their own personal
  development and equipment using the player stat system, including applicable
  levels/stat growth, training, learned skills and equipped weapon attributes.
  Apply the same calculation when an officer is controlled by the player or AI.
- Replace the separate NPC profile/progression/difficulty Attack and Defence
  scaling for these officers, rather than stacking it onto the player-derived
  stats. Matching officers with matching development, skills, equipment and
  battle conditions should have matching Attack and Defence regardless of side
  or controller.
- Overall intended balance: remove both player advantages and player
  disadvantages that exist solely because of player/AI control. Audit the
  relevant controller/side-specific bonuses and penalties against this goal.
  Genuine differences in development, equipment, skills or battle conditions
  should still matter under common rules.
- Current concrete stat scope is character-officer Attack and Defence. Health,
  ordinary troop stats, leader bonuses, difficulty-dependent behavior and other
  damage modifiers need separate decisions/audits; do not silently change them
  as part of this note.
- Verify how AI officers acquire/select equipment and maintain personal stats
  before switching formulas. Do not simply give every NPC a fourth weapon or
  copy the currently controlled player's stats to all officers.
