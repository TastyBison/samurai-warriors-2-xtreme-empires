# Progression and difficulty investigation

2026-11-20. Read-only static investigation; no gameplay changes.

Primary documentation: Xbox 360 Empires instruction manual, pp17/21/24/33,
https://www.videogamemanual.com/xbox360/Samurai%20Warriors%202%20Empires.pdf
describes officer level cap20, experience and training progression, equipment,
and battlefield strength affecting enemy officer maximum life.

Firsthand PS2 strategy guide by Robert Dohner, section8b:
https://gamefaqs.gamespot.com/ps2/934349-samurai-warriors-2-empires/faqs/47362
describes growth skills accelerating stat growth, distinct from ability bonuses;
does not establish the Xbox-specific exact level-up formula.

Local code evidence, not a complete formula reconstruction:

- 823175B8 builds two groups of37 runtime roster records,30 bytes each, from
  unitbase44-byte records. Copies life at source12, other stats14..26. Reads
  battle/config byte37 into a five-entry table [50,50,66,100,100], used only for
  runtime indices27..34 in one health initialization path. Do not label these
  values universal difficulty damage multipliers.
- 82140770 derives an effective combat level, clamps it to0..19 and stores it
  in runtime combat record byte123. It uses config byte37 and battle-state
  fields in part of that path. Permanent officer level is not the only input.
- 82140230 builds combat stats using stat getters and modifier helper8213DAF8.
  8213DDD0 builds a health value with further state/allegiance-dependent scaling.
- The above functions have multiple role/flag branches. Difficulty-to-index
  setup, exact per-level growth, growth-skill arithmetic and difficulty-specific
  AI rules are not yet fully traced. Do not claim exact multipliers or random
  versus deterministic growth without more evidence.

Private assembly inspection outputs are under tools/offline-xex, not release
assets. No game process was opened or inspected for this investigation.
