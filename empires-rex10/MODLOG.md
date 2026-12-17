# Invisible setup rows, map portrait and added campaign rulers, 2026-12-11

User reports selectable invisible added-officer rows in territory setup, Yoshimoto
using Yukimura's map portrait, then missing after campaign creation and unexpected
province ownership. Audited three independent native routes. Wide renderer822C9C28
returns before drawing any row for IDs>414: enable only known extra IDs at822C9C54.
The map/setup portrait path822D0258 uses822CF618, which explicitly maps imported
body IDs to portrait0. At822D02F0 route the atlas plus neutral tile to private
portraits.tl:8 Gracia,12 Yoshimoto. Other officers, draw dimensions/coordinates,
expressions in the existing common portrait route and native atlas remain unchanged.

Campaign selection8219EDE0 rejected416/417 entirely, retaining an older player ID.
Correct both validity branches so the halfword and displayed name update; same
for secondary/guardian setters and ruler-home-fief resolution. Native new-campaign
8222B8B8 captures a415*156=64740-byte stock pool through8222AC88, reloads the base
scenario (resetting private extra rows), then copies selected rows through8222B238.
Add only its reviewed filtered query8222A890 to the private417-entry result route,
and allow extras through the scalar sorting guards. Capture their full separate
156-byte records before reset. At both actual native restore source sites8222B288/
B2D4 use that private source, never stock_buffer+416/417*156. If no capture exists,
the live private record is the bounded fallback. A reviewed population hook adds
extra active/player-clan counts without reading out-of-range profile arrays.

Also found clan validity82169330 and free-clan allocator8216A060 treating extra
rulers as absent. That can cause occupied factions to be ignored/reused, and is
relevant to the reported map behavior. Correct arithmetic validity and12
structurally audited clan-ruler scalar checks. These index25-entry clan arrays,
not extra officer arrays.22 new scalar guards overall; no loop/snapshot/profile
capacities changed. This does not prove every possible map-generation difference
was caused by this bug; compare a fresh campaign after the correction.

Build passes. Production/native fixture passes actual player/name setters, clan
validity/non-reuse, ruler fief, actual menu-portrait caller with private asset,
all22 guards and separate full records through reset/copy adapters. Full game
creation sequence remains to verify in-game. Existing slot/accessor/deployment/
sidecar checks,417-choice capacity,784 strategy-route/21 loader cases and battle
2208/6786/10728 dialogue cases pass. Asset preservation check includes unchanged
max Toshiie EXE/save. No game launched, no save modified. Install only XL Characters
Test runtime. Previous faulty campaign is not repaired by changing the EXE;
new campaign testing required. Backup sources/manifest/EXE and reported log in
captures/2026-12-11/campaign-menu-before. Installed SHA256: 34b228e699e42a0be7105e7777b0f639c00b58e9cc3e3ce6dae00aa88cbee768.

# Gracia and Yoshimoto strategy/event subtitle coverage, 2026-12-10

User authorized in-character subtitles for every previously listed strategy and
out-of-battle event situation. Authored98 lines,49 per character, across39 events:
27..60 excluding empty/system38/44, plus101/102/103 and109..112. Includes both
routine variants, all three rally sets, downfall/final words, joining, taking
leadership and faction declaration, breaking away, alliances/reinforcements,
accept/refuse/thanks/surrender, unhappy/happy people, four imperial appointments,
Kyoto, victory/defeat, tea and questions/reflection. Labels for the three rally
triggers remain provisional; original event choice is unchanged. Not rewriting
historical scene scripts, narrator/merchant/Emperor dialogue or other officers.

Source: Voice Line Mapping/Strategy dialogue - Gracia and Yoshimoto.json.
Full human-readable review: Strategy dialogue - full review.txt. Staging checks
all slot counts against original archive364 STILL_EVENT.bin; writes only private
mods/xl-roster/strategy-dialogue.bin (XSDG1). Every string has aligned -1 voice
metadata. These are newly authored subtitles, not new voice recordings. Existing
battlefield recordings remain unchanged. Fresh Yoshimoto dialogue staging also
stages this table; standalone stage_strategy_dialogue.py is repeatable.

StrategyDialogue.inc validates the table before allocation. Six r11 group-base
hooks in7190/72E8/7930/7D30 substitute the private character group BEFORE reading
the native primary or alternate slot. No changes to event/condition/timing/UI
logic. Actual-vs-fixed speaker tracking from the previous fix gates translation;
fixed actors with numeric IDs595/596 and unrelated speakers keep native text/audio.
Native missing-recording mute remains, as does native fallback for unlisted events.
A one-time log confirms the39-event table loaded.

Release build passed. All98 strings round-trip against the authoring source;
784 production adapter character/side/route cases pass. All six generated hook
sites audited.21 production-loader cases cover valid, truncated, out-of-range,
misaligned, duplicate, oversized and unexpected-voice files. Existing native slot/
save/clan/deployment and2208/6786/10728 battle dialogue regressions pass. Asset
preservation verifier confirms native archive, prior character assets and maxed
Toshiie save/EXE unchanged. No game launch. Only XL Characters Test runtime updated;
live strategy/event UI checks remain pending. Backup previous EXE/source/manifest:
captures/2026-12-10/strategy-dialogue-before.
Installed executable SHA256: d32c7d9da4c2a98ac57083575f8dc1ac0c6c9c79ab1a7019a8a00a0f0247810b.

# Territory setup and strategy voices, 2026-12-10

Territory setup uses a separate roster from Free Mode. Added enabled Gracia416
and Yoshimoto417 to its final general/lord selector. Native82224B98 still loops
exactly415 times; eleven audited flag bases use private418-byte eligibility
storage and the final822264EC->823022C0 choice uses a private417-entry list.
Twenty-four scalar guards accept only enabled extra IDs. Native415-entry arrays,
custom slots and invalid415 are preserved. Pending assignments exclude officers
from further choices. Lieutenant selection keeps native generic-only rules.
Four editor membership queries through821668E8/821617C8 copy native results to
private storage and run the original predicate for extras, so reopening/removing
assignments includes them. Existing exact-snapshot sidecars preserve full records,
including status/clan/fief; no save-format expansion.

Strategy JEV speaker IDs595..603 also denote fixed characters. Added per-side
actual/fixed speaker-domain tracking, reset at event boundaries. Only actual
Gracia/Yoshimoto grouped actor speech7190/72E8/7930/7D30 suppresses unmatched
voice metadata via821E6C68. Original strategy text is retained; no additional XL
strategy recordings are mapped. Fixed advisers, shared/narrator lines and global
notifications retain audio. Other cutscene routes are not claimed complete.

Release build and production-adapter fixture pass:417-choice capacity, native
list isolation, selected exclusion, lieutenant restrictions, membership filters,
scalar guards, both strategy sides/four speech routes, fixed-ID collisions,
reset and disabled paths. Existing native slot/accessor/deployment/name tests,
full-record save/reload and dialogue2208/6786/10728 cases pass. Asset preservation
verifier passes, including unchanged max Toshiie save/EXE. No game launched.
Installed only XL Characters Test runtime. Live territory assignment, reopening,
campaign and save/reload behavior still need user verification. Sources/previous
EXE backed up in captures/2026-12-10/territory-setup-before.
Installed executable SHA256: fc608ebb034cdee8000174acbe24db6bfc4b0e204762a7fdc719db920e17e461.

# Yoshimoto silent fallback and subtitle coverage, 2026-12-10

User requests the same dialogue treatment as the other imported characters:
matched XL/crossover and selected recordings remain voiced; unmatched dialogue
has character-specific subtitles and no generic spoken fallback. Audited the
installed four-character table and existing dynamic/scripted mute wrappers.
Yoshimoto already had15 voiced slots; completed the three blank nonreserved
enemy encouragement/threat/taunt slots11/12/13 with custom silent subtitles.
Final92-slot coverage:15 voiced,65 silent subtitles,12 reserved blanks14..25.
Selected X5535/88, X6835/46 and X5672/26/27 are unchanged. Unassigned X5581 stays
unassigned. Combat voices, every existing recording, all276 other-character
strings, executable and saves remain unchanged. Maxed Toshiie fork untouched.

`finish_yoshimoto_dialogue.py` installs and verifies the table and JSON policy;
fresh Yoshimoto staging runs it after user selections. Original bytes/journal
are in captures/2026-12-10/yoshimoto-dialogue. Native production regression now
checks every3576 generic cue for direct enemy unit596 and both590/591 player
copies (10728 cases): exact assigned voice or -1 silence. Existing2208 shared
caller/slot cases,6786 late-message cases and unrelated native preservation pass;
all62 installed recordings decode. Resource/preservation verifier passes too.
No game launch or EXE rebuild was needed.

# Yoshimoto selected taunt and leader lines, 2026-12-07

Installed user's X5535 in native comment88 (resist provocation), and X6835 in
comment46 (entrance/approaching-enemy challenge). Requested intent for X6835 is
battle-leader appearance; a leader-only spawn trigger is not independently
proven. Existing openings26/27 stay X5672. Text matches full original recordings.
Two unchanged-source XMA recordings append to the private voice archive; earlier
voice descriptors/audio bytes and all366 other subtitle rows stay intact.
`update_yoshimoto_selected_lines.py` is repeatable without duplicate audio append.
Initial dialogue staging now applies these selections on a fresh build too.

Audio decode/descriptor preservation checks and the production dialogue fixture
pass with62 recordings,2208 caller/character/slot cases and6786 late cue cases.
Yoshimoto resource/preservation verifier also passes. Game not launched; no EXE
change needed. Maxed Toshiie fork untouched. Backups and previous tail lengths:
captures/2026-12-07/yoshimoto-selected-lines. User mappings and installed JSON
journals are updated, including the unverified leader-only timing limitation.

# Yoshimoto additional XL candidate, 2026-12-07

Continued the Gracia/XL fork with new officer417/unitbase596/body69/motion115.
Native415 sentinel, Gracia416 and Ujizane309 are preserved. Additional-officer
scalar guards, biased accessor pool, selection and exact-snapshot sidecars now
handle both additional IDs without enlarging any native officer arrays. Separate
`sw2e_yoshimoto_slot` opt-in prevents changes to older builds. Added model,
motion/control/attack conversion, four portraits/HUD, private projectile/effect
bank, combat voices, exact49/255 True-Musou timing, and fourth dialogue table.
The selected favourable/even XL recording is X5672. Original three dialogue
tables and all existing audio programs are preserved. User game not launched.

First playable test is `../Play Empires - XL Characters Test.cmd`, using the
existing `empires-gracia-test` userdata. Maxed Toshiie fork remains unchanged.
Release compile and production slot/dialogue/combat/Musou fixtures passed;
new offline verifier checks staged resources and preservation. Not live-tested.

Native equipment uses byte model IDs and255 sentinel: first-tier sword/ball use
new254 and verified-empty139. Higher-tier item stats/names/pictures are present,
but their model variants remain pending; donor data retained, no overflow or
replacement of a used weapon slot. Full campaign enumeration/result safety and
unique special behavior require subsequent testing/tracing. See
docs/YOSHIMOTO-IMPORT.md for resources, checks, limitations and rollback evidence.

# Isolated maxed Toshiie save, 2026-12-06

Created `../empires-toshiie-max-test` with independent copies of the current
Gracia runtime, game assets, private weapon progression, and userdata. Launcher:
`../Play Empires - Max Toshiie Test.cmd`. Source saves and builds are untouched.
Game was not launched; user performs the visual/load check.

`tools/offline-xex/make_toshiie_max_save.py` patches campaign officer209
(unitbase221), not campaign officer221. Native 821A7438 copies the global
33312-byte profile to file18136; 821A5FE0 imports its 72-byte officer rows at
profile804. Native 821AAFC8/8217DA98 serialize three 38060-byte campaign snapshots
at file502208, each containing 200 territory bytes then415 mutable84-byte rows.
EXP setter821621F8 stores record152 and accepts at most99999; level20 threshold
is95000 at8202A1A8+19*4. Current troops are10000, level byte19. Life/Musou use
static record caps284/294; six raw stats use caps193/168/186/168/157/175.
All40 officer skills are active at their rank limits (82177490: indices9/19/37
allow4, others3; unique39 uses1 per82336010). Weapon attribute skills40..52 are
preserved. Private XL inventory unlocks Toshiie's items160..163 only.

Offline validation: exactly217 save bytes changed, all confined to the one global
officer record and its three snapshot rows. Independent source hash remains
7923c9d914fd264c8eee377fc35a967b032ecd03a310985e22b51149847440bb.
Original save backup and save-manifest.json are in the new test directory.

# Defeat diagnostics performance, 2026-12-04

The user reports that continuous heap/audio tracing substantially slows gameplay.
Narrow defeat remains the suspected crash trigger; utter defeat and retreat have
not reproduced it in recent testing. Do not require deliberately losing to test.

Changed the diagnostic launcher to cleanup-only tracing. The ordinary XL launcher
still disables heap diagnostics. Saves, gameplay data, existing audio constructor
initialization and stream lifetime synchronization are unchanged. SW4 fork untouched.

Native evidence: generated recomp.9.cpp `sub_82203D30` calls `82347828`, then
`823477F8(1)`, and stage cleanup `8227AD30`, followed by other subsystem cleanup.
SourceFunctionMap identifies battle init `82203868`, pre-battle init `8221DC30`,
and stage cleanup `8227AD30`. Wrapper arms BEFORE the original `82203D30` starts.
Both battle-init and pre-battle-init wrappers disarm BEFORE native initialization.
The window also expires after 60 seconds, checked once per submitted frame.

During normal battle, heap probes and audio records return before memory queries,
guest reads, diagnostic locks, or history writes. Remaining work is a small flag
check and existing function forwarding. Continuous mode remains available only
through explicit `sw2e_heap_trace_continuous=true`; the diagnostic launcher passes
false. Cleanup tracing remains enabled for all battle outcomes, avoiding an
unverified assumption about the game's narrow-defeat enum.

Tradeoff: allocation/construction history from earlier gameplay is no longer
collected. A failure before the cleanup entry point may still need another hook.
The original allocator flow and failure are preserved; this is not a crash fix.

Validation: release build passed. Harness extracts actual runtime gate, recorder,
transition wrappers, audio/free wrappers and snapshot helper. 10,000 gameplay
probe pairs produced zero diagnostic memory queries/reads/history writes; cleanup
armed before native teardown, battle/pre-battle disarmed, expiry passed, and the
captured forward-link fault still produced both snapshot files. Concurrent ring
test (4,000 events) and previous stream regression (6 unfixed races, 600 fixed
interleavings) passed. No game launched; live speed and crash coverage unverified.

Build log, harness output, previous executable and installed hash:
`captures/2026-12-04/cleanup-window/`.

Manual launch: `Play Empires - Defeat Crash Diagnostics.cmd` in project root.
Play normally; investigate a naturally occurring failure using fresh timestamps.

## Lightweight officer stat logger, 2026-12-04

Added `BattleStatsDiagnostics.cpp` and a separate Battle Stats Diagnostics
launcher to replace hypothetical stat comparisons with observed values.
Captures both rosters, initialized officer unit stats and first finalized actor
stats as officers load. Separate event types prevent abstract and actor stats
being conflated. No forced model loads or per-frame logging; heap tracing off
in this launcher. Battle and session IDs support repeated Normal/Hard captures.
Native wrappers preserve original initialization and its return context; no
diagnostic guest calls or guest-memory writes. Build and production logger plus
cleanup regression harnesses passed. No game launched; live validation pending.
See `docs/BATTLE-STATS-DIAGNOSTICS.md` for fields and collection instructions.

## 2026-12-04 Gracia additional-slot import: asset preparation

User requests Gracia from XL in a NEW officer slot; no generic/custom officer
replacement. Began using existing XL import route. Added prepare_gracia.py and
verify_gracia.py. Private output tools/offline-xex/gracia contains101 payloads:
body/alternate/face/aux files, converted140-attack PAC with290 controls,
four portrait expressions and HUD, all four ring tiers with fourth attributes,
projectile/effect source dependencies. Independent verification PASS; portraits
visually inspected. See docs/GRACIA-IMPORT.md and output manifest/verification.

Important: native821618D8 uses415 as invalid officer sentinel; custom400..414
must remain intact. New slot416 and body68/motion114 are PROPOSALS, not enabled.
The broad1232-site instruction inventory still needs semantic review; never
blindly replace415 constants. Campaign/save/selection integration and Gracia's
magic runtime are unfinished. No EXE, staged archive, save or launcher changed;
no game launched. SW4 experiment untouched. Next work: additional-slot
allocation/accessors/serialization and selection, then isolated asset staging,
cache/routing extensions, special/projectile behavior and manual verification.

## 2026-12-04 Gracia slot accessor/persistence foundation

Implemented opt-in AdditionalOfficerSlots.cpp/.h and generated216 proven native
accessor guards in139 functions, plus clan secondary guard821628D0. Separate
record416 is reached through audited pool-call return routes; stock0..414,
custom400..414, invalid415 and the native pool pointer are not relocated.
Name forms resolve Gracia. Availability accessor821A00B0 returns1 for registered
Gracia without requiring a profile unlock, as requested. Default-officer metadata
is not deployed; no playable slot or test launcher is claimed yet.

Native snapshot size38060 established from8217DB90/8217DA98. Added snapshot-bound
sidecar serialization with exact native-byte identity, validated additional record,
atomic Windows commit and fresh initial-state reset. Native save prefix unchanged.
Production-code regression PASS: real five native getter bodies,217 guard matrices,
unlock/name routing, stock/custom/invalid preservation, synthetic save/reload,
wrong snapshot and invalid/truncated data handling, reset, disabled zero queries.
Full runtime build PASS; not installed into gpu-xl-roster. Evidence/executable in
captures/2026-12-04/gracia-slot; development SHA58bfc538b513c4c9ef412f7f2cecfdfe9563593c5ae43d0d80826f28bcfc9a10.
Installed XL SHA still26d0633ccf0e06aedb151c389cbc3dcfe4303749a7317620fb65237c0089cdf1.
No game launched, no existing save/archive modified; SW4 experiment untouched.

Selection tracing:821FF770 all-list415-entry capacity ends exactly at its count;
naive append416 corrupts count.822D8AC8 treats IDs>=400 as custom; needs scoped
classification for416.822CED40 stock unitbase-category lookup needs explicit595
routing. Finish capacity/default metadata/campaign placement and asset cache work
before enabling any test launcher. Updated docs/GRACIA-IMPORT.md.

Recorded user assist/Defend Officer line; located exact XL label X5367,2097
SC00_00.BIN section3/149. Text note saved under Voice Line Mapping/Gracia - selected
dialogue.txt. Audio/Empires event mapping not yet installed.

## 2026-12-04: Gracia private candidate and deployment correction

Staged private empires-gracia-test archives/runtime/userdata and manual launcher.
Body68/motion114/unitbase595/officer416; all four ring tiers and portraits/HUD,
437 EFB definitions/35 recipes, extended resident attack audio preserving old128
programs and adding12. Staged verification PASS; texture differences80/104/105
and special behavior remain pending. Announcements silent pending mappings.
216 primary and5 secondary accessor guards, bounded final name-bucket insertion
in both selector modes, private extra officer sidecar, dedicated name wrappers.

User tested: details portrait/name correct, list/force names blank, ??? Army,
Gracia absent in battle even second slot. Corrected17 explicitly audited scalar
checks for UI names, clan ruler/commander, battle conversion/slot stats/roster,
force count/status and player scalar IDs. Native8233A060 rejected416 as empty594;
now reaches595. Added reverse lookup82193020(595)->416. Name marker changed761
(native empty-name collision) to32766. Stage tool retains private TOML now.
No stock array capacities or generic/custom slot bounds expanded.

Full build PASS. Expanded real-native regression PASS for first/second battle
slots, clan ruler/commander416, native accessor preservation, names/unlock,
selector, sidecar isolation/reset/invalid input. Staged assets PASS. Gameplay
not yet verified after correction; no game launched. Separate installed main XL
and SW4 executables unchanged. See docs/GRACIA-IMPORT.md and deployment-hook-audit.

User confirms Gracia works in battle after deployment correction. Remaining:
True Musou voice missing; male spoken announcements; crash after battle ends.
Both stance specials must consume Musou (user requirement, implementation pending).
Saved full tested log as gracia-slot/confirmed-battle-end-crash.log before another
launch can overwrite it. Crash is null guest read on thread F8000060, nearest
function82354D58 host offset70C; includes821B0630/82354118/8234B448 frames.
Do not assume it is the earlier narrow-defeat crash without comparing evidence.
Added Gracia595/416 to scripted-message negative-voice fallback; dynamic body68
fallback also works independently of attack-bank availability. Attack cues640..651
remain intact. Missing True Musou voice is pending donor/event mapping for next
session, not replaced with a male fallback. No game launched.

## 2026-12-05: Gracia stance costs, True Musou timing, focused crash capture

XL donor special attack flags203=0x40140/0 and204=0x80140/0:40 Musou each via
8812D9D8..8812DA70. Extended existing production state setter from motion113 to
registered motion114 at states203/204, with actor stat index bounded to181.
Added native state180 voice table hooks821222D4/E8. Gracia's XL timing row at
884A17B0+28*2 contains41/46; native event-pair tables match byte-for-byte. Private
row preserves native scheduler/player gates, avoids stock table out-of-bounds.
Production combat regression PASS at gauge0/39/40/41/200 and disabled/unrelated
cases; donor table assertions PASS. Runtime compiled; manual verification pending.

Crash remains unresolved: stack points to guest heap coalescer/sound cleanup,
similar null link to older defeat, insufficient current ownership data. Added
Gracia-only null-link snapshot at existing heap hooks, leaving original allocator
operation intact. Healthy calls add no range scans/history/disk writes. Continuous
tracing remains false; no intentional slowdown. Main installed XL/SW4 unchanged;
install only private Gracia candidate. Never launch automatically.

Installed private Gracia combat candidate SHA256 ed42182282eb7f8c6530ac29a3757254b013525aef749b389ec41c9f2866f109. Main XL SHA unchanged.
Null-link snapshot regression PASS:10000 healthy probe pairs do zero memory
queries/reads/history writes; actual failure capture runs with tracing disabled.
No game launched. Battle-end crash still needs new snapshot/manual reproduction.

## 2026-12-06: selected audio edits, native dialogue installation

User authorizes Codex to make the pending audio trims, install the selected voice
list and provide in-character text. User clarifies Kojirō/Katsuie already have
unique voices/dialogue: do not alter either. Three tables only: Toshiie/Motochika/
Gracia,92 slots each. Native and copied-player Kojirō/Katsuie paths pass through.

Found prior extraction off by one: actual subtitle @N -> N-1 -> XL+2182 lookup.
Old X6724/X6834 files were neighboring speakers; corrected source mapping and
verified16 selected original clips with local speech recognition. Encoded packet
cuts17/7 preserve the exact desired second-sentence/ruler fragments; decoded
steady speech equals source PCM. Correct originals/edited WAVs saved; old incorrect
copies retained. Historical mapping JSON/export tools corrected, no selections lost.

48 native XMA recordings appended to private LINK_VODAT; original350906368 bytes
unchanged. vo_des1576 retains7793 rows, now7841. Cues7384..7431 admitted only by
registered private-cue gate; native player uses+409 descriptor offset.47 spoken
slots; custom remaining text silent. Six reviewed shared-comment caller locals
select units221/169/595 or player590/591 copies, never global generic voice group.
XlAudio mute wrappers now allow selected private voices. Musou/attack bank unchanged.

Build PASS; all48 clips decode; production routing/audio-wrapper fixture PASS1656
cases plus native/disabled/Kojirō/Katsuie preservation. No game launched. Source
and installed mapping: Voice Line Mapping/Installed dialogue/dialogue-plan.json.
See docs/XL-DIALOGUE.md for native addresses, limits and pending trigger checks.
Respawn-only event for X6752 remains unproven; installed challenge slot46. The
Gracia battle-end heap crash remains unresolved and separately instrumented.

2026-12-06 follow-up: user still hears Gracia male/generic lines. Correct executable
and data loaded in runtime log (three tables/48 recordings). Prior fixture missed
player590/591 identity when only the constructed actor had the imported body.
Added actual selected-officer resolution via82900CA8+96/force halfwords and native
campaign pool pointer825D20A4. Added final-message replacement keyed by all3393
unambiguous native shared-comment cues, generated from42 actual92-slot groups.
Dynamic8225EAC0 and global8225E2F8 now replace text(record+8), voice272 and portrait
body284, preserving panel controls. Other officers, custom cues and unknown scene
cues remain native; unresolved imported speech stays muted. No Kojirō/Katsuie
changes. Bounded message-route logs enable checking actual live paths.
Production regression PASS for generic player template416 plus3393 late cue cases,
text/audio wrapper and existing1656 routing cases. Build PASS; no auto-launch.
See XL-DIALOGUE.md; another manual check remains required.
# 2026-12-06 — XL Musou effect selection

Corrected Musou-level recipe selection after private-ID relocation and routed
the five imported XL motions to XL's shared Musou visuals in the Gracia test.
Imported eight additional donor startup definitions across58 private effect banks;
scoped native startup wrappers preserve handle ownership/cleanup. Exact source
controls, attack records, six level recipes and fourteen definitions verified;
1,296 production recipe cases and startup fixtures passed. Release build passed.
No game launch; actual rendered three-bar behavior still needs manual confirmation.
Main XL/SW4 builds unchanged. See docs/XL-MUSOU-EFFECTS.md for addresses and limits.

## 2026-12-11 — Extra officer territory assignment visibility

User clarified that confirming Gracia/Yoshimoto in territory setup appeared to do
nothing. The real native confirmation function 82226A20 stores both extra IDs in
all four lord/general positions (eight offline cases passed). The destination
seven-slot renderer still rejected IDs above414 at822F99F4; two selected-slot
footer checks at82227038/82227078 also rejected them. Added narrowly scoped extra
ID guards at these three sites; original stock loops and arrays remain unchanged.
The audited campaign menu scalar hook total is now25.

Both default officer templates and their staging scripts now use fief byte83=25
(no location), with role81=0 and clan82=25. They no longer default to North Mutsu.
Existing save records and sidecars were not edited.

The first expanded native-confirmation test crashed in campaign-menu-regression.exe:
its synthetic STORE_U8 indexed an unmapped guest address. Corrected the fixture
mapping and reran successfully; this was not a game executable crash. Added test
error-mode suppression to avoid desktop error dialogs. Actual native confirmation,
menu/player setters, clan validity, source snapshots and portrait caller passed.
Territory capacity/native isolation and784 strategy routes passed; archive, prior
character asset and maxed Toshiie save/executable preservation checks passed.

Release build installed only in empires-gracia-test/runtime, using the existing
Play Empires - XL Characters Test.cmd launcher. Backup and install hashes are in
captures/2026-12-11/pending-assignment-before. No game was launched. Live territory
assignment and full new-campaign handoff still require the user's manual check.

## 2026-12-11 — Campaign transfer overwrite and territory portraits

User confirmed assignment now works, but starting as Gracia crashed and territory
setup/faction choice still showed Yukimura. Preserved the actual game dump23948,
runtime log and installed executable under captures/2026-12-11/gracia-campaign-start.
The fault maps to82347F40's zero fill after82286950 stage-table allocation failed;
callers include82286D10,8227AE00 and8221DE08. The dump lacks PPCContext/guest data,
so the bad stage input and its origin cannot be proven from the dump alone.

Found a concrete integration error: midasm hooks execute before their instruction.
The two private source hooks at8222B288/8222B2D4 changedr4 immediately BEFORE the
native add overwrote it. Moved them to8222B28C/8222B2D8, after that add and before
memcpy. This prevents copying beyond the415-record source snapshot into the extra
officer records. Earlier tests called the adapter directly and missed this error.
The expanded test executes actual8222B238 with both IDs at both copy sites, poison
bytes beyond the stock snapshot, and full-record comparisons after reset/restore.
It passes. This defect could produce invalid campaign/fief state; live startup
remains unverified and is not claimed fixed solely from the offline result.

Two direct territory/faction-summary portrait draws bypass822D0258 entirely:
822F8AE8 draw822F8B70 retains officerr31, and822F8E40 draw822F8FA4 retains officerr26.
Added exact atlas/tile hooks to these two call sites, preserving position, size,
opacity and other officers. Actual generated draw windows plus existing native
822D0258 caller pass for IDs4/415/416/417. Bounded once-per-extra portrait logging
records the chosen private atlas/tile. Strategy-screen visuals still unconfirmed.

Native confirmation8cases, transfer4cases, three portrait paths, clan/player/name
tests, territory capacity and784 strategy routes passed. Stock archives, prior
assets and maxed Toshiie fork preservation verified. Release build passed; no game
launched and no campaign save edited. Linker map generation enabled in the local
build cache to permit future dump address mapping without heavy runtime tracing.

## 2026-12-11 — Home-fief pointer setter rejects imported records

User confirmed correct territory portrait, but startup still crashes (dump19512,
18:09:36). Preserved executable/map/log/dump in
captures/2026-12-11/gracia-campaign-start-1809. Same stage-table allocation/zero-fill
failure as dump23948; no evidence yet of an imported cutscene animation fault.

Found home-fief assignment82163918 takes a record pointer, subtracts the stock
pool base and rejects indices above414. It was missing from the scalar accessor
adapters. Therefore native82166630 could set an extra officer's role/clan while
silently leaving fief83 at25 (no location). Corrected pool-return82163938 only for
the exact private record pointers, and added guard8216395C using that same pointer
identity. Sentinel and out-of-pool aliases remain rejected. The ruler setters and
assignment's third scalar pool lookup were already covered; no additional hooks
were retained for those existing paths.

Expanded campaign fixture uses actual native82163918/82163998/82166630 and native
role/clan setters: extra IDs416/417 receive role3/clan3/fiefs0,12,23; direct and
ID-based setters cover fiefs0,12,23,24,25 on stock/extra records, invalid fiefs and
invalid record-pointer aliases. Old behavior reproduced rejection with exit42
without a test crash; corrected production behavior passes. Existing assignment,
transfer, three portrait routes, getter/deployment/save isolation tests pass.
Archive/prior character/maxed Toshiie preservation checks pass. Release build PASS.

Added at most4 stage-bundle log lines per process to existing asset-load wrapper:
only callers82286E20/82286EA4, recording entry ID, pointer and16-byte header. No
continuous heap tracing or frame logging. This permits identifying the bad stage
resource if live startup still fails. No game launched; actual startup remains a
manual verification. Only the private XL test executable is updated; no saves.

## 2026-12-11 — Stationed roster searches and extra cutscene bodies

User confirms campaign now starts, but shows only soldiers in the opening scene;
the station menu reports0 officers although Gracia remains the named lord.
Native821668E8 scans415 stock records only. Extended channel0 searches using the
audited fief/faction predicates821669D0/82166CD8/82166BD0/82166C20/82166C88 to test
the two private records with the ORIGINAL predicate. Non-editor results stay in
the native1660-byte buffer and never exceed415 entries; editor-specific queries
retain their private417-entry buffer. Sorted searches rerun the native comparator
after adding matching records. Unrelated predicates/channels are unchanged.
Limitation: a non-editor query already occupying all415 stock result slots cannot
admit additional results without downstream list-capacity expansion; no stock
results are overwritten or silently displaced. Normal stationed groups fit their
native six-officer capacity. Added exact station-selected-officer guard822206AC
and fief-detail stat guard822D2114; scalar menu guard total27.

Production fixture executes native fief/faction predicates for both extras as
role3 rulers: matching faction/home-fief finds them; moving one to another
faction/fief excludes it. Native station selected-ID setter retains416/417.
Existing role/clan/fief assignment, save, transfer and portrait tests pass.

Native8215C7C8 packs preload body IDs into six bits, so bodies68/69 were absent
from scene preload. Added explicit load for enabled68/69 after preload and a
load-then-parse sequence after8215CB10. Parse only with existing parsed state or
both texture/model streams ready, including direct ready-phase entry. Exact
outgoing PPC context restored. Existing extended release covers both bodies.
No changes to cutscene audio, stock actors or the separate SW4 fork.

New extra_scene_regression.py/build_extra_scene_tests.cmd compiles the production
helper and passes512 lifecycle/context cases: both slot combinations, preload,
ready-only, repeat, reset, failed streams independently and disabled paths.
Territory/784 strategy routes and prior asset/maxed Toshiie preservation pass.
Release build PASS. Only the private XL test EXE is installed; no save edits or
game launch. Actual scene visibility and station UI still need a manual check.

## 2026-12-11 — Delegate speaker producer, troop bars and invasion queries

User confirmed Gracia appears, but Delegate displayed/spoke Yukimura; troop bar
was empty and Invade said no officers available. Same report applies to Yoshimoto.
Earlier authored strategy text/mute tests covered consumers but missed producer
821E4EB0, which rejected officer IDs>=415 and retained the old cached speaker.
Added exact guard821E4EBC for enabled416/417, retaining the five reference slots.
Native producer tested for slots0/1/4 and both IDs. Thus script reference lookup
can reach actual unit595/596 instead of a stale native officer.

Actual speaker domain is now established BEFORE native speaker assignment, so
nested name lookups receive the right domain. Native UI draw821E9048 scopes its
current side through821E9100. Domain-aware821E8FD0 returns the private English
name only for actual imported speakers, preserving fixed595..603 NPCs. Exact
draw821E9620 switches both texture operands and atlas to the imported neutral
portrait. This uses the existing imported head portrait, not a new full-body
strategy illustration. Strategy lines remain silent and retain authored text;
no new speech was generated. Actual/fixed collision name/identity tests pass on
both sides, plus portrait operand tests and existing784 subtitle/mute routes.

Default field74 is already2000 for both records; no troop/save rebalance made.
The native troop bar822CFEE8 refused IDs>414 before calling the correct getter.
Added scalar guard822CFF10. Expanded audited predicate support from five to19
native fief/faction/role/availability predicates, evaluated on the private records
with their original arguments. Nonzero result offsets now append after native
results while preserving prefix entries and the415-entry native capacity. Native
general/ruler predicates and nonzero-offset query tests pass; invalid/fixed actors
are not synthesized. Added safe slot-stat/deployment checks82216CC8/822171A4;
their destination indices remain battle slots, never officer-indexed arrays.

Scalar menu guard total31. Release build PASS. Campaign/menu native fixture,
784 strategy routes,21 malformed loader cases,98 text roundtrips, and archive/
prior-asset/maxed Toshiie preservation pass. Only private XL test EXE updated;
no save edits or game launch. Live Delegate, troop bar and Invade remain manual
checks, so comprehensive in-game strategy coverage is not claimed from fixtures.


## 2026-12-11 - Battle availability, generals-only roles and strategy busts

All six XL characters (104/105/169/221/416/417) now follow native named-character
classification, reject lieutenant assignment, and are excluded from territory
setup lieutenant pools with matching selection/removal counts. Other officers
and disabled behavior retain native rules. No saved records rewritten.

Five audited count-only battle enumerators (821D6740/6810/68E0/6998/6A80) now
skip sentinel415 and visit private416/417 when enabled. Their original type,
clan, fief, role, alliance, excluded-officer and troop threshold checks remain.
No stock arrays enlarged. Actual native fixtures pass both additional officers
alone and reject inactive, wrong clan/post/role and insufficient troops.
Live Defend/Invade still needs user verification.

Strategy portraits use XL charasel archive24 tiles116/119 cropped to the upper
half of visible character art, fitted to the native280x280 region in512x512
soft-alpha tiles. Dedicated two-tile TL/G1TG0040 type08 BC3 atlas preserves
small menu/HUD portraits. Word endian conversion and decoded previews checked;
mean visible RGB compression error5.41/5.19. Loader/operand fixtures pass.

Release build, campaign/menu regression, territory/strategy routes and archive/
prior-character/maxed Toshiie preservation pass. Only private XL test EXE and
strategy-portraits.tl installed. Rollback and hashes recorded in
captures/2026-12-11/battle-eligibility-generals/install-report.json.
No game launch or save edits. Use Play Empires - XL Characters Test.cmd.

## 2026-12-11 - Replace selection crops with actual XL chest-up portrait art

User screenshot rejected selection-pose crops. Traced strategy atlas accessor
821E66B8 to loader821E6810: native archive110 BU_STILL.LZP,173 bust tiles,
512x512 BC3 with actual280x280 source content. This is a dedicated chest-up
set, separate from native face.LZP and HUD plate art.

Found XL gallery archive101 TRE_CHARA_STILL.LZP tiles28/29: proper Gracia/
Yoshimoto chest-up illustrations,1024x1024 with visible bounds584x618 and
soft faded lower edges. Removed full-body selection crops. Fit these complete
busts, preserving aspect/alpha/orientation, into the existing native280x280
region in the private strategy atlas. Decoded previews inspected; visible
RGB mean error4.00/3.50. No source art synthesized. Asset-only installation:
EXE, saves, small portraits, voice tables and other builds untouched.
Rollback, hashes, source comparisons and final preview in
captures/2026-12-11/talk-portrait/. Live framing remains a manual check.

## 2026-12-12 - Actual campaign Invade/Defend officer picker

User still saw CQ_TEXT121 no-officers message. Traced its exact call in
82192940 (82192C48), rather than relying on the five earlier count-only loops.
The visible picker actually calls geography-filtered enumerator82196F20.
That loop stopped at415. It now skips sentinel415 and visits private416/417;
all native active/clan/fief/adjacency/ruler restrictions remain. Its output
remains capped at415 when a buffer is supplied; count-only calls can report417.
No native officer array or result storage enlarged. Sorter82165080 now accepts
extra IDs and reads their actual private roles at its two audited pool calls.

Updated selected-slot confirm/display/removal guards in82192190/82192340/
821927D8/82192940. Enabled extra IDs pass arithmetic validity tests without
changing stored identity. Automatic battle-slot chooser8219A380 also rejected
chosen IDs>414 at its final scalar gate; both candidate-comparison and final
assignment gates now accept only enabled private records. Scalar audit total42.

Fixture executes actual native82196F20 and the visible82192940 list-building
instruction window for both416/417, Invade/Defend, duplicate removal, general
vs lieutenant, wrong clan and disconnected fief. Actual selection confirmation,
troop cost, native role sort and battle-slot setter/automatic chooser pass.
Full415 buffer stays within capacity and count-only sees417. Existing slot,
identity, snapshot, campaign/menu and archive/maxed-Toshiie preservation pass.
Release build installed only in empires-gracia-test/runtime. No game launch or
save edit; live Invade/Defend remains a user check. Rollback/hashes in
captures/2026-12-12/visible-battle-picker/install-report.json.

Read-only XL Picture Catalog exported477 original character images covering all
32 playable characters, four face expressions each, remaining face tiles,
large faces, HUD plates, selection/title/loading art and gallery bust/full body.
Includes labeled per-character and category sheets, source labels and HTML
full-resolution browser at XL Picture Catalog/index.html. Current gallery
strategy portraits left as-is while the user reviews alternatives.

## 2026-12-12 - Post-OK campaign battle handoff

User confirmed selectable Gracia and200G cost, but OK advanced the turn.
Traced main campaign dispatcher82207880: at82207C4C,82180558 returns8 only
when both armies' first officer IDs are <=414; otherwise it returns0, selecting
the no-battle/next-turn branch. Shared82180120/82180170 use the same stock-only
checks in following preparation/dispatch frames. This exactly reproduces the
reported failure for an enabled416/417 commander against a valid stock enemy.

Added eight scalar guards: both army checks in82180120 and82180170, ruler
presence821801C0, next-phase helper82180558, and the one-sided participant
collector82198FC0. Only enabled private416/417 pass; sentinel415 and unrelated
invalid IDs remain invalid. No native array capacity or combat data changed.
Scalar audit total50. Existing8233A060 officer-to-unit conversion hook was
already installed; investigated but did not duplicate or replace it.

Tests execute actual native both-army/one-army checks and exact dispatcher
windows82207C44..C70 and82207CEC..D1C across stock/custom/extra/sentinel/invalid
commander combinations. Before-patch helper returns0 for416/417; patched helper
returns8 and actual window chooses battle phase9. Following frames dispatch
Invade6/Defend7 preparation and operation19 battle processing. Native battle
setter/getters retain595/596 <->416/417, actual ruler presence also passes.
Visible-picker/cost/confirmation/capacity regressions continue to pass.
Release build and prior-character/archive/maxed-Toshiie preservation PASS.
Only private XL test EXE installed; no game launched or saves edited. Rollback
and exact hashes: captures/2026-12-12/post-ok-battle-handoff/install-report.json.
Live battle launch remains a user check; fixtures do not establish rendering.

## 2026-12-12 - Normal campaign roster bulk-transfer correction

User still advanced the turn after OK. Previous post-OK fixture entered with
already-populated battle slots and did not execute normal campaign roster
serialization. Traced real normal Invade/Defend confirmation:82192FB0 copies
selected IDs via82192120 into request825D3344+12;821943B0 then calls82193DE8
or821940B8. Both use8217FE98 to transfer the selected roster into battle slots.
Its8217FEC4 branch skipped all IDs>414, leaving the extra general slot empty.
Earlier single-slot8217D8A0 tests covered a different construction path.

Corrected that copy guard and41 audited scalar ID checks in the normal request
path: main/alternate request builders, automatic defender/reserve candidate
selection and priority sorting, combat-order reset, and secondary player cache.
All destinations use battle slots or bounded roster positions, not officer-ID
array indexes. Exact function/instruction evidence in the generated scalar audit.
Sentinel415 and unrelated invalid IDs remain invalid. No capacity, roster index,
save format, combat parameters or native enumeration limits changed.

Expanded regression runs real82192FB0 OK callback with UI OK response supplied,
real82192120 selected roster serialization, real8217FE98 bulk copy, native
8233A008 setter/reverse lookup, real troop setters/getters and existing post-OK
transition/dispatch windows. Old copy demonstrably leaves415 where416/417 was
selected. Patched copy retains ID/model/troops for general slots0/1/2 and reserve
slots6/7. Actual82193C48 defender assembly retains both extras, native priority
sorting works, and actual8233B698 instruction window copies player IDs/flags.
Previous menu, cost, role, bounds, transition and stock-preservation tests pass.

Added event-only roster handoff trace after8217FE98, max8 lines per process,
only for transfers whose source contains416/417. Logs resulting8 slot IDs;
no memory writes or per-frame scanning. This gives live evidence if another
uncovered handoff remains. Scalar audit total91. Release build PASS; only private
XL test EXE installed. Prior archive/characters/maxed Toshiie preservation PASS.
No save edits or game launch. Rollback/hash report in
captures/2026-12-12/normal-campaign-roster-transfer/install-report.json.
Live launch remains unverified; native fixtures do not substitute for gameplay.

## 2026-12-12 - Pre-battle rally dialogue speaker

User confirmed battle works and Gracia's in-battle identity is correct; only
rally speech just before battle screen still shows Yukimura fallback.
Phase7 event list ends in34/35/36/37. Actual event37 predicate821D8468 calls
821D77F0, which counts/selects eligible allies and writes speaker cache through
821E4EB0. Three stock-only ID checks skipped416/417, leaving a fallback or stale
native speaker. Shared eligibility821E5D70 also rejected either extra leader/
ally. Rally34/35/36 predicates have the same first-officer/army counting guards.

Added16 scalar speaker guards across821D7238/821D77F0/821D8038/821D8188/
821D82D8/821E5D70. No event timing, random choice, relation conditions, script
opcodes, battle code, text/audio assets or save formats changed. Total107 scalar
audited guards. Existing actual-vs-fixed speaker domain tracking remains intact.

Regression executes old821D77F0 with deterministic cached Sanada fallback0,
then actual event37 predicate and current selector821E5200: cache changes to
416/417 and resolves unit595/596. Existing784 strategy identity/subtitle/mute
cases and98 text roundtrips/21 malformed loader cases pass, including same-ID
fixed-speaker collisions. Uses existing authored rally lines and silent metadata.
Normal campaign battle handoff/roster/role/capacity regressions also pass.
Release build installed only in private XL test; rollback and hashes in
captures/2026-12-12/prebattle-rally-speaker/install-report.json. No game launch
or save edits. Live pre-battle rendering remains a user verification step.
## 2026-12-12 — Gracia/Yoshimoto stance Y combat voice routing

User reports missing Gracia "Give me strength" and Yoshimoto "I feel faint".
Both donor state204 attack rows request voice type13 (event11), at frame40
and frame1 respectively. Both program11 recordings are already imported;
verified exact source program/sample properties and encoded wave bytes.
Native82272BEC treats literal cue11 as a global sound, bypassing82272890.
Added scoped82272BC0 adapter: only imported program128/140 with literal11
receives a temporary bank51 tag. Native positional queue, counters, timing,
existing imported cue translation and cancellation ownership remain in use.
Other voice programs, events and bank-qualified requests are unchanged.

stance_voice_regression.py/build_stance_voice_tests.cmd executes the production
adapter and native82272BC0 over420 cases, reproduces the old global-route
failure, checks queue counters/cancellation cue ownership and source recordings.
Existing Gracia stance costs/finisher fixture and Yoshimoto preservation audit
pass; release build passes. Only XL Characters Test runtime EXE installed;
rollback/hash record: captures/2026-12-12/stance-voices/install-report.json.
No game launch or save/asset edits. Audible confirmation remains a user test.

## 2026-12-13 — Campaign event cutscene cast admits Gracia/Yoshimoto

Traced native scene transition821E2118 ->821E62D0 ->8233B698 and the
event resource path82258570 ->821E6440. The resource producer already admits
extra unit-base reverse lookups, but the scene cast producer still rejected
officers416/417 at821E63B8 before82339FC8 could store them in actor slots.
Added an explicit scalar comparison hook at821E63BC through the existing
campaign hook generator. It recognizes only enabled private records; original
415 remains invalid. No enumeration limits, fixed stories, actor animations,
native profile arrays, voices or saves are changed.

New cutscene_cast_regression.py/build_cutscene_cast_tests.cmd runs actual
native821E62D0 and82339FC8 over56 cases. Both extra units are kept across
seven cast positions, disabled extras/sentinel415 remain excluded, original
code reproduces their omission. Existing512 scene preload lifecycle cases,
campaign menu/deployment,784 strategy routes and Yoshimoto asset preservation
checks pass. Release build passes. Only private XL Characters Test EXE installed.
Rollback and hashes: captures/2026-12-13/cutscene-cast/install-report.json.
No game launched. This proves cast construction, not visible animation/rendering;
campaign opening with each character remains the live check.

## 2026-12-13 — Event renderer compact identities (opening still invisible)

User screenshot confirms Gracia is still absent after the earlier roster guard.
Latest log shows body68/motion114 prepared during the campaign opening, so
resource/battle actor construction alone is insufficient. Traced the separate
event renderer:821F67B8 calls821F0380 (dynamic token900/950..954), then821EA608.
821F0380 resolves the officer to a unit and calls inverse mapper821EA6E8.
That mapper turns imported595/596 into compact67; forward821EA608 maps67 to
unit594 (no character), and the renderer consequently chooses invalid body64.

Added narrow wrappers for enabled extras: unit595<->compact68, unit596<->69.
These compact values are separate from officer IDs and body IDs; native67 and
all fixed/system speaker IDs remain unchanged. All six native caller functions
were checked: compact IDs are converted back to units or cached in bytes, not
used to enlarge a native compact-ID array. Actor body resources use the already
relocated private pool at821F4828/821F2494. Added scalar participant-cache
guard82203ABC (sequential five-slot destination, no ID-indexed writes).

cutscene_identity_regression.py/build_cutscene_identity_tests.cmd runs real
native forward/inverse mappers and dynamic token resolver over5400 cases,
checks all stock IDs with each enable combination, proves each extra resolves
to its own body, and reproduces old unit595->compact67->unit594 omission.
512 model preload lifecycle,420 stance voice, campaign and784 strategy tests
plus asset preservation pass. Release build passes. Only private XL Characters
Test EXE installed; rollback/hash record at
captures/2026-12-13/cutscene-identity/install-report.json. No game launch or saves
changed. Live visibility/animation confirmation remains pending.

## 2026-12-13 — Event presentation: subtitles, facial references and weapons

User confirms Gracia visible, requests subtitles/mouth movement, no spear and
Yoshimoto sword scene animations. Added XlScenePresentation.inc, scoped to the
native event renderer.821EF028 resolves a speaker via821E5580 and obtains
event text from821ED678. Additional units previously used the empty generic
profile45. Scoped actual speakers now use authored Gracia/Yoshimoto text for
100 native event/slot entries across0..10,12..14,16..18,20..24. Empty native
events stay empty. Existing subtitle option/drawing remains native.

Native Oichi/Mitsuhide caption @labels supply facial timing references, retained
on the authored captions so821EF124..140 schedules native facial data through
821ED7A8/821F1160 (72 long-scene references).821F7198 is scoped to suppress
reference recordings using5240, the native finished/silent sentinel. Do not
use negative audio cues:822759F8 uses signed upper-bound checks. No substituted
voice is played. Exact mouth motion on the imported face remains a visual test.

Gracia's event weapon constructor821F4628 is suppressed for validated body68/
motion114, including player copies590/591. Yoshimoto's event equipment lookup
821F4378 uses canonical unit596 to avoid Yukimura's fallback spear. During
native scene condition evaluation821EE1D0 only,821E6058 classifies Yoshimoto
with Mitsuhide's single-sword motion archetype3. Battle movesets/gear unchanged.

scene_presentation_regression.py/build_scene_presentation_tests.cmd checks the
production wrappers against native caption data:100 subtitles,72 facial labels,
silent cue, canonical/copied-player weapon paths, condition scoping, disabled
and unrelated cases. Native event identity5400, resource512, stance voice420,
strategy784 routes and asset-preservation checks pass; release build passes.
Only private XL Characters Test EXE installed. Rollback/hash record:
captures/2026-12-13/scene-presentation/install-report.json. No game launched;
subtitles, lip movement and sword branch appearance remain a live check.

## 2026-12-13 — Extend presentation to inline dialogue scenes

User confirms the previous presentation works, requests the other cutscenes.
Audited both callers of native821F7198: table dialogue821EF028 is covered;
inline dialogue821EF220 was not. Scanned all27 native event assets365..391:
the remaining six embedded English captions occur in scene25 (three Asakura
rally lines) and26 (three troop-encouragement lines). Added12 authored variants
for actual Gracia/Yoshimoto actors. Fixed historical actors remain unchanged.

821EF220 wrapper scopes the dialogue operation. At821EF368, resolve operand0's
actor slot through the live scene's count/body/instance tables, bounded to32
actors and two scene banks. Existing5240 silent cue suppresses reference voices.
At821EF3B8 replace only command+32's final caption pointer on an exact known
caption match. Original raw record and its relative facial-data pointer are
preserved, so native821EF384..3AC continues the mouth animation. Each authored
caption has distinct private storage. Unknown captions and stock actors retain
their text. No script asset is rewritten. Existing event weapon suppression and
sword motion classification are shared across these event-renderer scenes.

Expanded scene_presentation_regression executes actual native821EF220 over72
character/bank/enable cases:12 authored captions, silent sentinel only for extras,
original face pointer and entire source record unchanged, stack/scope restoration.
Previous100 subtitles/72 facial references,5400 identity cases,512 preload cases,
784 strategy routes and preserved-assets audit pass; release build passes.
Installed only XL Characters Test EXE; rollback/hash record at
captures/2026-12-13/extended-scenes/install-report.json. No game launch or save
edits. The newly covered rally scenes require live visual confirmation.

## 2026-12-13 — Promote six-character XL regular-play build

User requests a new Empires build rather than test-only launchers, explicitly
excluding Ujiyasu. Created independent empires-xl runtime, complete game data,
mods/progression, copied profile/achievements and shader cache. All71 copied
files (3487275946 bytes) were SHA256 checked against source. EXE is the current
AA6FA4C7316B43CC137735691E5EFDE556A21C0531BE507EFBECA10B5970BED2 build.
Includes Toshiie, Motochika, Gracia, Yoshimoto, Kojiro and Katsuie. No SW4 assets
or Ujiyasu fork files copied. Diagnostics/probes/automatic input disabled.

New Play Empires - XL.cmd uses only empires-xl paths. Normal Play-Empires.cmd
delegates to it; existing Play Empires.lnk already targets that command. Preserved
the prior normal launcher as Play Empires - Previous Build.cmd, with original
runtime/data/saves untouched. Test launchers unchanged. Initial test and normal
native saves matched; new saves are independent copies, not merged or edited.
Gracia/Yoshimoto sidecar paths are under copied runtime/mods if present.

Packaging: tools/offline-xex/package_xl_release.py. Manifest and known verification
limits are in empires-xl/build-manifest.json and README.txt. Install/rollback
record: captures/2026-12-13/xl-release. Verified launcher/config paths, copied
profile hashes, six enable flags and disabled diagnostics. No game launched.
Packaging does not claim the historical narrow-defeat crash is resolved.


## 2026-12-13 - Source control and separate development tracks

Prepared a source-only Git baseline with main, feature/sw4-characters and
feature/optional-gameplay tracks. Preserve the older SW4 experiment as a porting
reference; retain the latest XL fixes as the common base. Planned gameplay
changes remain optional and unimplemented. Game assets, generated native code,
binaries, SDKs and saves are excluded. Repository setup does not alter or launch
the playable XL package. See root README and docs/DEVELOPMENT.md.

## 2026-12-14 - Toshiie and Motochika presentation parity

Extended the Gracia/Yoshimoto strategy and event presentation fixes to Toshiie
(unit221/body66/motion112) and Motochika (169/67/113). Native compact scene IDs
65/66 are player copies;67 remains no-character. Private compact70/71 now
round-trip to221/169, while68/69 retain595/596. Scene preload/ready covers all
imported bodies66..69, including configurations without additional slots.

Added character-specific table and inline rally captions using native facial
references with silent cue5240. Toshiie uses spear-compatible event class0 and
his own equipment template; Motochika uses class3 without the borrowed event
spear. These classifications are scoped to scene conditions. Battle movesets,
voices and Gracia's existing event classification remain unchanged.

Strategy actual-speaker routing now includes221/169. XSDG v2 adds four groups
per event (Gracia,Yoshimoto,Toshiie,Motochika);39 events/196 authored lines, with
no fabricated recordings. Legacy XSDG v1 remains supported. Fixed advisers and
other speaker domains retain native dialogue. Four original XL gallery busts
(archive101 tiles28,29,26,27) supply the strategy atlas; menu portraits also
resolve the two existing officers through their native records.

Verified: release build;5496 native identity cases;512 scene lifecycle cases;
200 table captions/144 facial references;120 actual inline opcode cases for24
new captions;1568 strategy routes;196 text round trips;22 malformed/new-format
loader cases plus21 legacy cases;90 production portrait routes. Original XL
bust images decoded after conversion with mean RGB error below4.2. No game
launched. Live scene confirmation remains pending.

Installed only the new executable and two new assets into empires-xl/runtime.
Native save and four current character sidecars hashed unchanged. Previous
executable/manifest/readme backed up under captures/2026-12-14/xl-coverage/
release-before. New EXE SHA256:
4f18cad19768a89a366941095c9a4307893460885ff265d12ac23827775f74ea.
Normal launcher unchanged; test packages and SW4 experiment not installed over.

## 2026-12-14 - Six XL movesets for custom officers

Added Toshiie112, Motochika113, Gracia114, Yoshimoto115, Kojiro104 and
Katsuie105 to the expanded New Officer Weapon/style list. Both sexes can select
all six; the original five female-only stock exceptions remain unchanged. Menu
capacity is35 (30 male/35 female with all XL slots enabled). Names and bitmap
labels have separate bounded storage; new labels are markers282..287.

Native evidence: editor style at editor+1060 is the existing56-byte profile's
32-bit field+32. Native821AD6F0 reconstructs custom units420..434 and copies
that value into unit row+7, preserving body+6 from profile+24 and voice data.
No new save format or live-save edit is needed. Native8215FCA8 otherwise returns
generic equipment106 for XL styles: override maps tiers to private templates
141/145/149/153/133/137. Custom inventory selection resolves that same motion
through the native officer/unit record, reusing each style's existing four tiers.

Native8220E6F8 derives preview equipment from82209848, which classifies XL
styles as0. Scoped wrapper8220E328 selects proper XL equipment. The common
actor preparation now loads motions/equipment while retaining custom bodies
60..63, or native editor body parts within that scope. Existing named-officer
body replacement remains active outside the custom scope. Native custom voice
selection is retained; hero audio routing continues to require named bodies.
Toshiie/Gracia custom styles receive Normal/Special move-list types. Scoped
event-pose classification handles private motions without changing custom
identity or subtitles, including custom player copies590/591.

Verified release build,1070 offline cases including real native8220B578 body
changes and821AD6F0 record reconstruction; all15 custom slots,6 styles,4 weapon
tiers, preview scopes, inventory/type routes,64 menu masks, slot enable flags,
player-copy identity, named and disabled paths. Expanded scene regression
passed200 table captions/144 face references/120 native inline cases. Caption
atlas independently decoded:14 labels, alpha mean error0.56/255.

Installed executable and new-officer-xl-labels.tl into empires-xl only. Native
save and6 character sidecars hashed unchanged; backup at captures/2026-12-14/
custom-xl/release-before. EXE SHA256:
b4abf930eb022dc5061c5a0e3b79693bc1e7e21b5835305c53d95af535459a93.
No game launched; live editor/combat confirmation remains pending.

## 2026-12-14 - Separate level20 XL combat test

Created empires-xl-level20-test from the latest normal XL build, with independent
runtime, game data, progression and saves;81 source files/3,488,841,001 bytes
copied and hash-verified. Launcher: Play Empires - XL Level 20 Test.cmd.
No normal launcher, runtime or source save modified; no game launched.

All six XL characters unlocked at level20 with full officer-skill ranks and
attack growth. Native profiles: Kojiro officer92/unit104;Katsuie93/105;
Motochika157/169;Toshiie209/221. 95000 EXP is the native level20 threshold.
Stock availability uses profile root+6+(officer/8), bit(officer%8), as read by
821A00B0. Profile72 and all3 mutable84 campaign records patched with a strict
byte allowlist;869 native-save bytes changed. Weapon attributes preserved.

Gracia416/595 and Yoshimoto417/596 have trained private defaults plus sidecars
matching all3 patched native snapshots; existing campaign identity/location
fields retained where a matching source record exists. Snapshot hashes are
re-keyed after modifying the native prefix. All24 private weapon tiers enabled
without replacing their attributes. Original native save backed up in the test.

Independent read-back verified unlocks, XP, skills, levels, sidecar prefixes and
paths. Normal save SHA256 unchanged:
8dff8d43047c915d23a793000cc1142f0a8ac4664ffad5351e2f0a12c6bde21b.
Test save SHA256:
012dc89a75b6c5e2acb965b947052aa4a0faeab6ba032d9246378dcdbea33955.
Executable is the current XL/custom-moveset build, SHA256:
b4abf930eb022dc5061c5a0e3b79693bc1e7e21b5835305c53d95af535459a93.
Use Free Mode; charge the gauge fully for three-bar effects. True Musou retains
the normal low-life condition. Live gameplay confirmation remains pending.

## 2026-12-14 - Musou positional voices and XL projectile timestep

Player voice events5/6 in native822743B0 reserve two positional emitters and
copy the cue to each descriptor at82274644. Playback happens after the scoped
voice wrapper returns, bypassing the ordinary82272890 translation. Added a
hook before822744D4: translate the cancellation cue and both later descriptors
to the resident XL voice programs. All six named characters covered; custom
characters retain their own voice identity and non-Musou events are unchanged.
The twelve installed program5/6 recordings are sample/header/wave exact to XL.

XL8814252C..88142544 uses the owner scale when >=0.00001f and otherwise uses its
native default1. Empires82132A80 unconditionally uses the owner scale, including
zero. Added a pre-multiply hook at82132A94 for verified private XL projectile
prototype rows only, porting the donor fallback through native default address
825193F0. Movement and lifetime share the corrected step. Fractional slowdown,
outer timestep, stock prototypes and disabled imports remain native. This is
confirmed code parity; the reported live projectile symptom needs retesting.

Release build passed. Bounded native deferred-emitter fixture:42 cases and both
real native emitter allocations; twelve donor recording comparisons. Production
projectile hook vs actual XL timestep block:432 combinations plus11 negative
scope cases. Both prior failures reproduced using unpatched native baselines.
Existing420 production/native stance voice cases passed. Generated hooks checked
before cancellation storage and before timestep multiplication respectively.
No new runtime logging or probes added.

Installed to empires-xl and empires-xl-level20-test, preserving each package's
userdata and extra-officer sidecars by hash. Rollback EXEs/manifests/READMEs at
captures/2026-12-14/musou-voice-step/packages-before. Source installer and native
regression generator included; donor assets and private profiles stay local.
EXE SHA256: aa0abeacc875e4e9446d014efae19c0a7bfc713fc25ef1952040789581cf7156.
No game launched. Start/end speech and projectile speed await live confirmation.

## 2026-12-14 - Six-character stance/audio audit; Gracia upgrade fixes

Audited all140 attack records per XL motion104/105/112/113/114/115, using the
local donor action PACs886..896. Native8812D918 gates any attack52 bit0x40;
8812BEF0 selects40/70/90 points through attack56 bits0x10/0x20. The old adapter
only charged Gracia/Motochika states203/204 and a separate Katsuie path. It now
checks every valid imported action. Gracia203/204/236/237/239/240 each cost40;
235/238 are invalid-animation placeholders and stay rejected. Kojiro/Katsuie
204 cost70; Motochika203/204 cost70/40. Toshiie/Yoshimoto have no flagged costs.

Gracia240 attack56 bit8 at frame36 uses the same XL1800-tick actor1116 buff as
Toshiie203/frame43. Extended the private timer gate; existing donor1.6 damage,
passive OR handling, aura and native armour hooks apply without writing absent
XL fields into Empires actors. Timer resets and earlier Toshiie behavior retained.

XL8813A24C..8813A26C special-cases Gracia shield:15 hits,600 ticks, aura26.
Empires82129E90 lacks this body case and chooses Nobunaga20/21/22. Imported
motion114 now uses the donor15/600 values in native fields1055/1120, with original
XL EFB241 as private452. Original XL stance aura24 is EFB217, private451, active
under control flags24 bit0x10000000 (XL88133090..881330B8). Source definitions
appended to all58 effect banks, existing451 rows retained byte-for-byte and all
other archive index entries preserved. Effect pools count453. Attached effects
follow chest position, preserve native effect group, stop on stance exit/shield
expiry and avoid retiring recycled nodes. No per-frame allocations after creation.

The extra sound adapter was restricted to Motochika. It now scopes all six XL
motions: Moto113..115, Gracia116(entry71/frame10),117(XX),118(XXX), Yoshimoto119.
Every used shared bank2 SFX waveform/gain matches Empires. The one changed donor
program58/code98 is not referenced by any of these action/projectile chains, so
stock audio assets remain unchanged. Removed old unlimited control/projectile
sound logs. Existing combat voices/custom voice identity preserved.

Gracia Musou beams reference shared sound72/cue544; installed prototype sound,
waveform and gain match XL. No confirmed static mismatch found for this sound.
Matched officer-defeat line X7578/cue7420 is present and decodes to2.3386 seconds
of non-silent PCM (RMS7700/32768). Existing runtime log selects this cue correctly.
All62 private battle recordings decode and traverse the actual native3576 cue
boundary, descriptor lookup and file105 sector submission in an offline fixture.
These two reported live audio failures remain unresolved. Added capped evidence
only: four beam spawn/queue rows and eight matched voice playback rows per launch.
No continuous diagnostic tracing, synthetic voice or guessed audio replacement.

Validation: release build;6720 donor-action cost cases;1792 native sound mappings;
shield/symbol lifecycle and reused-node preservation; Gracia/Toshiie1800-tick buff;
existing420 stance voice, Gracia costs/finisher,1296 three-bar effect routes and
42 deferred Musou voice/443 timestep cases passed. Dialogue suite:2208 routes,
6786 late-cue cases,10728 Yoshimoto mute cases;62 real native streaming routes.

Installed EXE and appended effect archives to both empires-xl and the independent
empires-xl-level20-test. Both original1,884,583,936-byte LNK prefixes SHA256 match
238af31bf98ca6e5b8c7f62464547fbaafd7fa7b51c7f362d2da3c14d4259fea after append.
Current LNK1917929472 bytes, SHA72fe7cc9b89506e41460948de6b361837934bc4e7c90ad32d081d584b1c93570.
EXE SHA9c4f718ad1bce2842094fbd9341896ba53c1b4508f6eb7001070da6b10cba5b2.
Native profiles and extra-officer sidecars hashed unchanged. Rollback EXEs/indexes
and manifests in captures/2026-12-14/gracia-stance-audit/packages-before; restoring
the old index leaves appended data unreferenced, or truncate LNK to recorded base.
No game launched; shader appearance and audio audibility await the user's test.


## 2026-12-14: shared XL effect owner timing

User clarified that the slow visuals are the white three-bar Musou explosions,
not Gracia projectile motion. The private recipe adapter omitted native owner
flags. Native Empires821B066C/821B0898 and XL88180DC0/88180E78 derive0x200 from
the owner predicate, bypass the spatial gate for that owner and OR the flag into
all primary/secondary/burst effects. Restored this behavior for all40 private
recipes across all6 XL motions, including the family17 batch root. Body60 proxy
uses its parent at+1372 as native; owner predicate82157148 reads actor+1092 and
battle stat flag0x200. Restore original arguments before batching after spatial
gate calls, which may clobber r7/r8.

Actual native effect policies821B2910 and88183370 treat effect flag0x200 as
unscaled. Offline native-path fixture reproduces0.125 inherited/current Musou
factor without the flag and1.0 with it. This is a semantic correction shared by
all imported unique effects; live visual confirmation remains pending. Skills,
Demon effects, projectile motion and audio untouched by this change.

Validation: release build;960 production cases (6 motions x40 recipes x2 owner
states x2 spatial gates), real owner predicate/proxy and both native time policy
routines; existing1296 Musou routing cases passed. Installed both empires-xl and
empires-xl-level20-test, EXE SHA256:
afeedb38c050f59c2512dfc9baf57027c2b92bc0eee207efc8ac2d241acf3ca5.
All user profiles/extra-officer sidecars hashed unchanged. Rollback EXEs and
manifests: captures/2026-12-14/xl-effect-time/packages-before. No game launched.


## 2026-12-14: Gracia clockwise stance symbols and private dialogue playback

User reported static green stance symbols and continuing silent officer-defeat
recording; expand audio check to all imported battle-message recordings.

XL aura24 dispatch88196130 ->88196120 ->88195920 creates EFB217 with a guest
angle vector at aura+144 and a copied chest position at+112. Its updater881959E8
adds the exact float at8800C9F4 (0.06981316953897476 radians,4 degrees) to angle Y
at+148 each tick. The adapter previously created a fixed effect with no angles.
Private EFB451 now uses matching native angle constructor821B82C8, retaining its
angle-vector pointer at node+244. Restore donor positive-Y clockwise rotation,
preserve phase across stance follow-ups and zero it on re-entry. One16-byte guest
vector per actor is reused; release after the native effect pool reset, never
while a retiring node may still reference it. Shield behavior remains unchanged.

Fresh Level20 log23:00:36 and23:01:36 showed Gracia cue7420 selected and loaded via
descriptor7829 with correct sector172097/16. Previous test only proved preload
82275B30. The subsequent PLAYBACK function82275AB0 independently rejects cues>=3576
at82275AEC. Added the same private-only limit exemption already used at82275B6C.
No voice file/header changes were needed. This fixes the common gate for all62
imported battle-message recordings, not attack-bank voices or intentionally
silent authored subtitles.

Extended native regression now executes preload, playback and822758B8 through
stream-start8234C6A8. All62 private cues reproduce zero starts with the old gate,
then one correct descriptor/buffer start with the fix. Busy channel, invalid cues
and native paths preserved. Stance suite passes6720 action-cost and1792 sound
mapping cases plus100 exact donor-angle ticks, phase/re-entry/storage reuse.
Dialogue suite passes2208 routes,6786 late cues,10728 Yoshimoto mute cases;62
recordings decode. Release build passed. Live audibility/appearance pending.

Installed both normal empires-xl and independent empires-xl-level20-test:
EXE SHA256 b6e79c4656c666a7d31d074efc361473cf13e2af68d683da159addb255e927cb.
Profiles and extra-officer sidecars hashed unchanged. Rollback files/manifests:
captures/2026-12-14/gracia-orbit-voice/packages-before. No game launched.

## 2026-12-16: isolated Level 20 roster override

User confirmed Kojiro and Katsuie are absent from Select Officer despite their
test profile having level 20 progression and unlock flags. They must remain
normally locked in the regular build; only the other four start unlocked.

Add default-false sw2e_xl_test_all_six. With this switch, the existing final
named-bucket hook also admits officers92/93 in S-T-U, respecting exclusions,
duplicates and415-entry capacity. Named classification accepts them for that
test path. Native profile unlock getters are unchanged. Enable the switch only
in Play Empires - XL Level 20 Test.cmd. No save flags are rewritten.

Production-adapter/native-builder regression reproduces an absent source roster,
then checks both additions, repeated builds, explicit exclusion, unchanged stock
unlock getters and disabled behavior. Existing slot/accessor/deployment/save
regressions pass, and the release build succeeds.

Installed only empires-xl-level20-test. EXE SHA256:
4e48f6554dbb38b54762983f1fe0f69615ad5f0aa7aafacdb50f34340ca6f608.
Regular empires-xl executable, launcher and saves verified unchanged; test saves
also unchanged. Rollback: captures/2026-12-16/xl-test-roster/before.
No game launched; live menu confirmation remains pending. This update does not
change the still-investigated three-bar effects or True Musou cut-ins.

### Follow-up: roster still absent in the live menu

User's S-T screenshot still omits both officers. Native table82520E10 confirms
units104/105 belong to category6 and politics352 confirms officers92/93. Latest
test log12:23 reaches selection builder822D8AC8, but the earlier update did not
log whether its opt-in switch was active. The test TOML omitted that switch.
No running game remained at inspection time.

Enable sw2e_xl_test_all_six in the isolated test TOML as well as the launcher.
Extend the test-only override to native availability accessor821A00B0, so native
source builder821FF770 admits92/93 before final bucket construction. No profile
bits are changed; disabled availability remains native. Add four bounded menu
logs showing active switch, presence of each officer and S-T count.

Regression now executes actual821FF770 and verifies both all-officer and named
source lists contain92/93, then exercises the existing menu builder, exclusions,
repeat builds and disabled unlock behavior. This closes the earlier fixture's
gap: it only exercised the final bucket with an invented empty source list.
Do not treat the earlier offline pass as proof of the observed live menu.

Build and native regressions pass. Install only Level20 test, EXE SHA256:
97d2a1dbd0117c7def0814f5449ac0d325cc156b55f88593971a13c57348cc2a.
Regular executable/launcher/saves and test saves hashed unchanged. Backup:
captures/2026-12-16/xl-test-roster-v2/before. No game launched; live confirmation
and the diagnostic switch/presence log are pending the user's next launch.

## 2026-12-17: correct officer/unit identities, not moveset IDs

The user's bottom-of-list screenshot disproves the prior scrolling explanation:
it shows generic Sadatsugu Tsutsui at level20, not Kojiro. The diagnostic reported
IDs92/93 as Kojiro/Katsuie without checking their actual units. Both the initial
test-save generator and the later force-list fixes inherited the same mistake:
motions104/105 were treated as units104/105, then mapped to officers92/93.
Offline fixtures had copied these invented identity assumptions and therefore
passed while proving the wrong characters. Earlier claims of readiness were
incorrect.

Real entry66 has a FOUR-byte count header followed by44-byte unit records.
At4+35*44, body26/motion104 and name keys48/49 identify Kojiro. Unit36 has
body27/motion105 and keys50/51 for Katsuie. Politics352 records at3500+id*156
map officer26->unit35 and officer27->unit36. Units104/105 are generic bodies28/29
with motions92/63. Keep these domains separate.

Correct test source availability, final S-T insertion and bounded diagnostic to
officers26/27. Fix future level20 generation to units35/36. Correct the same unit
mistake in private weapon lookup. General-only classifier consumes OFFICER IDs:
use26,27,157,209,416,417, not unit/motion IDs. Asset-preparation report metadata
uses units35/36 too. Normal unlock behavior remains native when test switch is
false. Imported attack/effect motion IDs104/105 are correct and unchanged.

Regression now independently reads actual native unit/politics assets and checks
officer->unit->body/motion before compiling. Native fixture uses actual26->35 and
27->36 identities. Selection/source, exclusion, repeat and disabled tests pass.
1070 custom/named weapon cases pass, including generic104/105 rejection. Campaign
native suite passes correct six general-only IDs plus unrelated generic IDs.
Updated that old fixture's helper reuse and portrait dependency/index assertions
to its current four-character strategy atlas. Release build passes.

Only isolated Level20 package installed, EXE SHA256:
9607bc0485341199398df8085446b3e5da789891179bd1a0054be7451cca4d53.
Repair script backs up current test save then restores only wrongly test-added
92/93 fields from the untouched original-save.dat, and applies95000EXP, normal
level20 stat ceilings and max skills to26/27, including the three snapshots.
Every changed byte is confined to audited progression/unlock fields; unrelated
save files/sidecars and regular package executable/launcher/saves hash unchanged.
Backup/report: captures/2026-12-17/xl-officer-identities. No game launched.
Visible menu/battle confirmation remains pending user launch. This does not fix
the separate three-bar effect/cut-in issues.

## 2026-12-17: counterpart kit audit, named root height and element conversion

User reports Kojiro's drain/grab lacks healing, final charge possibly lacks full
behavior/elements, incorrect three-bar sound despite a plausible visual, and
Katsuie sunk into the ground even while standing. Requested a full audit of both
kits. These reports are NOT all resolved by the changes below.

Installed Kojiro/Katsuie main meshes, face animation and player auxiliary PACs
match the XL donor exactly. Body parameter records differ only at byte155; no
evidence justifies arbitrary height edits or swapping skeletons. The actual
root-height adjustment differs: native82155808 retargets bodies26/27 against
other characters' height records. XL8816AFF8..8816B050 retains authored named
root translations, applying only flagged normalization and the negative-height
clamp. Override only body26/motion104 and body27/motion105 with the donor policy.
Custom bodies/other motions/disabled mode continue through the real native code.
Exact XL normalization float8800CB5C=0.008512956090271473; clamp minimum is-height,
disabled by control flags24 mask0x40020. Use alternate model root when flagged.
Native regression executes both old and new paths in1440 cases, reproducing the
unwanted named scaling44 times and checking roots, flags, clamps and isolation.

Found a separate field-conversion defect, independently proved with native code:
XL8813DB80/8813DD90 read uint16 element at attack+28. Empires8212DD80/8212E060
read uint8 at+25. The importer copied XL byte32 into native25 and discarded the
widened element. Correct to the low byte atXL29; sound/other bytes33/34 continue
at native26/27. Same correction applies to84->72-byte projectiles. Native
common projectile14..19,21,209 now match the converted donor byte-for-byte,
including intentional fire/lightning and the special element6 projectile209.

All six installed kits audited:1740 control states and840 attack records, with
all six auxiliary PACs matching donor. Changed ONLY element bytes in installed
attack/projectile records; animations, damage, sounds, flags and private IDs
remain unchanged. Corrected attack counts: Kojiro1 (state210 sentinel), Katsuie1
(state204 fire), Toshiie2, Motochika0, Gracia15, Yoshimoto5. Private projectile
corrections respectively0,1,1,0,12,12. This does NOT imply Kojiro's reported C9
element problem is fixed: its serialized element selector already matched XL.
Runtime activation and grab healing still need investigation/live evidence.
Independent fresh conversion also matches each entire corrected main PAC byte
for byte, including all animation bytes/control records, not only attack fields.

Audio audit: common bank2 sample payloads0..76 match XL except sample58, which
the earlier merge deliberately preserved from Empires. Program58 differs too.
No proven linkage from Kojiro's three-bar sound to58 yet; do not replace audio
speculatively or claim a sound fix. The observed failed tertiary component of
recipe144/source143 is another open runtime effect issue (created=0 in log).
Wiki reference confirms the health-draining move is the single-target grab/C7;
asked user whether that grab connects, versus the preceding windmill attack.
That clarification is pending. No unverified HP transfer was added.

Root-height native test and release build pass. Append-only corrected main PACs
and private projectile banks installed ONLY in Level20 test, with index/EXE/bank
backups. Existing archive prefix remains untouched. EXE SHA256:
40d41aad179b4a7941e53534941a43edc4b7b03e5c78f9ff29a6f63d10a9bd64.
All saves/sidecars and regular build verified unchanged. Reports/rollback:
captures/2026-12-17/counterpart-kit. No game launched. Full live kit parity is
explicitly unconfirmed; drain, final-charge behavior and Musou sound remain open.
