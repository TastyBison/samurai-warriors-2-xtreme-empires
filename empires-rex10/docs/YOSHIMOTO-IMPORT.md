# Yoshimoto first playable candidate — 2026-12-07

Dialogue update,2026-12-10: all80 nonreserved subtitle slots are now populated.
Fifteen slots retain their matched XL or user-selected audio;65 use Yoshimoto
subtitles with silent audio. Twelve reserved slots14..25 stay empty. Missing
nonreserved slots11/12/13 now have silent encouragement/threat/taunt text. Existing
crossovers, selected recordings and combat voices are preserved. Production tests
cover all3576 generic cues for enemy596 and both player copies590/591:10728 exact
recorded-voice-or-silence checks pass. Game remains unlaunched.

Run `Play Empires - XL Characters Test.cmd` in the workspace root. It uses the
existing private Gracia/XL runtime and userdata in `empires-gracia-test`.
The Gracia launcher is also updated to enable Yoshimoto. The maxed Toshiie
fork, original four-character XL launcher, normal Empires and SW4 are untouched.
No game was launched.

## Identity and assets

Yoshimoto is an additional officer417 / unitbase596, body69, motion115. Native
invalid415 and Gracia416/595 stay intact. Empires has Ujizane Imagawa as stock
officer309/unitbase321; he is preserved. Yoshimoto has no existing campaign row.
He starts available in the all-officer/Free Mode selection, under G–I for Imagawa.
Like Gracia, complete campaign placement, recruitment and result processing still
need separate capacity audits. The first required manual check is selection,
deployment and battle appearance, followed by attacks, specials and Musou.

Donor XL: unitbase32, body/motion29; body entries625..629 and alternate830;
action892, auxiliary893; parameter450[29]; menu faces116..119 in atlas26; HUD62.
All animation bytes are preserved;290 control records and140 attack records are
converted using the established60-to48-byte adaptation. Twenty-five projectiles
have a dedicated bank with recursive child remapping. Six emitter definitions
and five recipes append after the previous445/35, yielding451/40. The first445
rows in every58 effect banks are preserved. Character-specific executable special
behavior is not claimed verified by importing these records.

Combat voice selector29 appends12 programs at140..151, preserving all previous140
programs and samples. True-Musou voice scheduling uses the exact donor49/255 row.
Announcement routing adds a fourth table with12 source recordings and character
dialogue text for unsupported events; unsupported recordings are silent. User's
favourable/even opening is XL X5672 in slots26/27. All276 prior dialogue strings
are preserved exactly. Both scripted596 and selected417/player-template speakers
resolve Yoshimoto. No generic officer voice is substituted for missing recordings.

## Weapon limit and unfinished variants

The native equipment model field is a byte and255 is the empty sentinel.
Gracia already uses model slots246..253. Adding eight more sequential slots would
overflow the native schema. For this first candidate, model254 and genuinely
empty native descriptor139 hold the first-tier sword and ball. Slot139 was
checked against every native equipment attachment and had no users; both original
descriptor resource IDs were65535. Only the private descriptor table is changed.

All four inventory records, pictures, names, stats and fourth-weapon fixed
attributes are imported: Cloth/Leather/Silk/Noble Kemari, attack19/27/35/42.
Category is Sword. There is no fifth tier. Higher-tier geometry currently uses
the first-tier models. All eight original donor component descriptors/transforms
are staged in `yoshimoto-weapon-tiers.bin`; proper per-tier model/cache routing
remains unfinished and must not be described as verified.

## Checks and rollback

Release compile passed. Production fixture exercises both416 and417 through all
222 accessor/deployment guards, identity/stats, first/second battle slots,
commander/ruler, name and bucket/exclusion paths, unlock, reset and separate exact
snapshot sidecars. Native officer memory is byte-identical afterward. Gracia's
combat and five-character Musou routing fixtures pass. Dialogue fixture passes
2208 caller/character/slot cases and6786 late native-cue cases; all60 installed
recordings decode, and7793 original voice descriptor rows remain identical.
`verify_yoshimoto.py` checks action conversion, resources, portraits, prior archive
indices/effect banks/audio programs, progression preservation and unchanged maxed
Toshiie save/EXE hashes. These are offline checks, not a successful live battle.

Backups: `captures/2026-12-06/yoshimoto-before` includes source runtime EXE, mods,
launcher, IDX and HDX. The original LNK prefix ends at1848223744 bytes and remains
unchanged; original combat BDX ends at95676416. Yoshimoto dialogue rollback
metadata is `empires-gracia-test/yoshimoto-dialogue-install.json`; it records
original voice/LNK tail sizes and `Installed Yoshimoto dialogue/before.idx`.
Restore assets, EXE, configs and launcher together; never pair the old EXE with
the enlarged descriptor files. Existing three-table dialogue restaging refuses
to overwrite a four-character installation.

Tools: `stage_yoshimoto.py`, `append_yoshimoto_dialogue.py`,
`verify_yoshimoto.py`; updated Gracia slot, combat and dialogue fixtures.
Staging is one-shot and rejects a repeated append. Later executable updates and
their installed hashes are recorded in the dated capture install-report.json
files and MODLOG.md; the original asset staging hash is not the current EXE.

## Territory setup and strategy dialogue (2026-12-10)

The latest XL Characters Test includes Gracia/Yoshimoto in territory setup's
general/lord selection, with separate eligibility storage and a417-entry final
selector. Stock415-entry lists and invalid415 stay unchanged. Pending assignments
exclude selected officers; editor queries include their records when reopening
or removing assignments. Offline snapshot tests preserve status/clan/fief too.
In-game territory setup and campaign persistence remain to test.

Unmatched strategy voices for actual Gracia/Yoshimoto speakers are silent.
Original strategy subtitles remain; no new strategy XL recordings are mapped.
Fixed/system speakers sharing IDs595/596, advisers and notifications retain
native audio. Other cutscene routes have not all been audited.

Tests: territory_strategy_regression.py/build_territory_strategy_tests.cmd,
existing Gracia slot/dialogue production fixtures and verify_yoshimoto.py.
No game launch. Only empires-gracia-test/runtime was updated.

## Authored strategy and event subtitles (2026-12-10)

The private strategy-dialogue.bin now supplies98 silent lines (49 each for Gracia
and Yoshimoto) over39 identified events, covering routine strategy replies and
all listed out-of-battle events including diplomacy, leadership, peasant reactions,
imperial titles, Kyoto, defeat/final words, tea and questions. Original event and
conditional-slot selection are preserved. No new recorded speech is assigned.
The prior paragraph about retaining original strategy subtitles is superseded for
these39 events. Unlisted events and other speakers retain native text.

Review all authored lines in Voice Line Mapping/Strategy dialogue - full review.txt;
edit the adjacent JSON, then run tools/offline-xex/stage_strategy_dialogue.py.
Validation: territory_strategy_regression.py, build_territory_strategy_tests.cmd,
verify_strategy_dialogue.py.784 route cases and21 loader cases pass. Game not
launched; live UI testing remains pending. Launcher: XL Characters Test.

## Territory menu and new-campaign correction (2026-12-11)

Added scalar support to the wide roster renderer and a private portrait route for
the distinct territory/map atlas, which previously fell back to Yukimura. Added
rulers are now valid faction occupants for native allocation/validity routines.
Campaign player/name setters retain416/417. New-campaign preparation snapshots
extra records separately and supplies their correct sources after the base
scenario reset, preserving the stock64740-byte temporary pool. Player population
activation includes the extras; existing native profile arrays remain unchanged.

Tests: campaign_menu_regression.py/build_campaign_menu_tests.cmd plus previous
slot, territory/strategy, dialogue and asset-preservation checks. Offline passes
include real native player setters, free-clan allocator and menu portrait caller;
a full fresh campaign still needs live verification. Start a NEW campaign for
this test; existing faulty campaign state is not automatically repaired.
Launcher remains Play Empires - XL Characters Test.cmd. No game launch/save edit.
