# XL Musou visual routing — 2026-12-06

Installed target: `empires-gracia-test` only. Main XL and SW4 builds are unchanged.

The XL and Empires state-selection tables are identical: XL884A1AC8 and
Empires82505234 contain the same fifteen state IDs. Level is actor1102 (0/1/2).
The imported 20 Musou controls and their 20 attack records match each character's
XL donor, including projectile relocation: Toshiie886, Motochika888, Gracia890,
Kojirō894, Katsuie896.

Two visual-routing gaps were corrected:

- Native recipes69 and72 add the actor's Musou level before dispatch
  (XL88180DD0..88180DE8; Empires821B067C..821B0690). Gracia's remapped
  private recipe IDs bypassed that native branch. The production wrapper now
  resolves both native and private IDs back to the source recipe, applies that
  selection once, and uses the matching imported XL definition. The four other
  XL motions now use those XL definitions rather than shared Empires definitions.
  Explicit recipes70/71/73/74 are already selected and receive no second offset.
- Direct startup effects in XL8812A430 correspond to Empires82119728 but refer
  to different effect definitions. Eight exact XL definitions were appended to
  every staged effect bank. Scoped wrappers translate IDs only while an imported
  actor's startup routine executes, preserving native allocation, attachment,
  handles and cleanup. They restore the previous scope afterward.

| Empires effect | XL source | Private effect |
|---|---|---|
|326/327|362/363|437/438|
|330/331|366/367|439/440|
|334/335|370/371|441/442|
|359/360|393/394|443/444|

This uses existing private recipes155..160 (XL69..74), plus the new startup
definitions. Existing rows0..436, effect sentinel395, attacks, damage parameters,
dialogue and voice files are preserved. Feature-disabled and unrelated actors
retain their previous routing. The full-stage pipeline writes the same additional
definitions and `musou-effect-ids.bin` on future restages.

Validation: release build passed; 1,296 production recipe cases and actual startup
wrapper fixtures passed. Five characters' Musou controls/attack records, six source
recipes and fourteen exact XL definitions across58 banks passed independent asset
comparison. Existing staged model/weapon/portrait/voice checks passed.

The game was not launched. Visual confirmation of the actual three-bar Musou is
still pending; these checks establish data and routing parity, not a live render
result. Existing effect-atlas differences at80/104/105 are not claimed fixed here.
The battle-end crash remains a separate unresolved issue.

Evidence: `captures/2026-12-06/xl-musou/verification.json`, `assets.json`,
`regression.cpp` and `install.json`. Rollback index and original archive length
are stored alongside them; appended archive bytes do not replace existing data.
