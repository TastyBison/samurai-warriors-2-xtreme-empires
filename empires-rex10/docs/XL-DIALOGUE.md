# Selected XL voices and character dialogue

Installed in the private Gracia Test build on2026-12-06. Do not auto-launch games.
Run Play Empires - Gracia Test.cmd manually. Main installed XL and SW4 builds
remain unchanged. This test includes the existing XL roster and added Gracia.

User correction: Kojirō and Katsuie already have unique voices/dialogue. Keep their
native subtitle and voice paths unchanged. The replacement tables cover only
Toshiie, Motochika and Gracia; named/copied-player Kojirō/Katsuie pass through.

## Audio corrections and edits

The old source extraction was off by one: native subtitle parser8225DB28 stores
@N as N-1, and XL88213F00 then adds2182. Previous X6724/X6834 exports were actually
the following speakers' lines. Corrected source files and48 installed clips use
label-1+2182, then signed lookup88031B58 and descriptors359/360. Review JSON and
both exporter scripts have been corrected without discarding user selections.

Local speech recognition verifies the corrected selected recordings and cuts.
X6724 keeps only "We're going to need something to overcome these numbers."
X6834 keeps only "You're all mine." These trim17/7 complete2048-byte XMA packets,
respectively, at the preceding speech pause. Decode checks recover the full words.
Steady speech PCM samples match the source exactly (zero RMS difference in checked
segments); no second lossy encode or synthetic voice is used. PCM review files
are Audio for editing/Toshiie X6724 - EDITED.wav and the X6834 EDITED ruler file.
Prior wrong exports are retained under Superseded incorrect extraction.

## Runtime routing

XlDialogue.cpp loads three92-slot tables from mods/xl-roster/dialogue.bin (XLDG1).
Only six audited native shared-comment getter calls are overridden. The unitbase
pointer is read from a reviewed caller local, not guessed from its generic voice
group. Return addresses and stack locals:

-8225FAA0 +88;82261CF0 +116;822607DC +1232.
-82261130 +88;822616E4 +96;8226136C +92.

Units221/169/595 and their native590/591 player copies resolve to the three tables.
Gracia requires her opt-in slot flag. All other units/callers retain native getters.
Toshiie/Motochika/Gracia generic announcement muting admits the installed private
cues. Text with matching audio preserves the actual recorded words. Other supplied
character-specific text has no voice tag and remains silent. Personal reserved
slots14..25 remain blank. Attack and Musou voice banks remain unchanged.

The48 recordings append to LINK_VODAT.BDX, preserving its original350906368 bytes.
Archive1576 vo_des.bin preserves7793 old rows and appends48 rows (total7841).
Private voice cues7384..7431 map through the native+409 descriptor offset.
Only these registered cues bypass native82275B6C's3576 spoken-line limit.
No native audio formats, playback queues or stream lifetime semantics are replaced.

## Mapping scope and limitations

Voice Line Mapping/Installed dialogue/dialogue-plan.json lists every assigned
slot, text, source label and cue. There are47 spoken slots and48 available clips;
Motochika's earlier landing/open-fire alternatives are retained without random
substitution. Toshiie X6752 is installed in approaching-enemy challenge slot46;
a dedicated respawn-only trigger remains unproven. Gracia's commander-help line
is assigned to protection slot52, retaining its actual commander wording. Existing
slot descriptions are source-text-based hints, not proof that every situation
fires a particular slot. In-game event timing/playback remains to be checked.

## Reproduction and validation

prepare_selected_dialogue.py builds source clips, subtitle tables and mapping.
stage_selected_dialogue.py appends assets in the private test; saved index and size
journal support replacing its own append. stage_gracia_build.py reinstalls these
after rebuilding Gracia assets. Backups/evidence are captures/2026-12-06/dialogue.

Runtime build PASS. dialogue_regression.py plus tools/build_dialogue_tests.cmd:
1656 actual production character/slot/caller cases; stock and disabled preservation;
Kojirō/Katsuie native handling; private cue limits; actual audio mute wrappers pass
new cues and retain silent fallback. All48 XMA files decode. Every original voice
byte and7793 descriptor rows verified unchanged. No game launched in this task.

The earlier Gracia battle-end crash remains a separate unresolved issue; this
voice task does not claim to fix it. Existing focused crash capture remains active.

## 2026-12-06 correction after the user's failed test

The user still heard male/generic dialogue. The log confirms the updated three-
character tables loaded, so this was not dismissed as the wrong executable.
Earlier fixtures assumed private body/motion bytes in player unit590/591; native
player dialogue may still reference a generic template after actor construction.
Resolve those templates first through8233A1C0's player-slot bytes at82900CA8+96
and82339FE8's selected-officer halfwords. Officer416 resolves Gracia; other valid
campaign officers use the native156-byte pool at[825D20A4]. Existing named officers
including Kojirō/Katsuie take precedence over any stale template body bytes.

The six scoped getters remain an early route. A new final-message route handles
all3393 native shared-comment cues across42 groups, each of which unambiguously
identifies a92-slot index. native-comment-slots.bin (XLNS1) is generated from the
actual Empires sysmes section2, using @N-1. At dynamic voice getter8225EAC0, and
at global scripted-message playback8225E2F8, resolve unit field276 and replace
both text and voice272. Native8225EAB0 proves the text buffer is record+8. Preserve
panel controls264/268 and update body284 to the imported portrait identity.
Custom cues and unrecognized scene cues are not remapped. Resolved imported units
use silence if an unmatched native spoken cue remains. Native Kojirō/Katsuie
text/audio are untouched. Bounded traces record resolved/missed message routes.

Expanded regression PASS: generic-body player template selecting416; all3393
late-message native cues; actual text+audio getter; panel controls preserved;
Kojirō/Katsuie late-message pass-through; existing1656 scoped cases and private
voice-limit/mute tests. Runtime build PASS. The correction still requires another
manual in-game check; prior offline passes did not prove the user's live path.

## Strategy and out-of-battle events, Gracia/Yoshimoto (2026-12-10)

Separate from92-slot battlefield tables: XSDG1 strategy-dialogue.bin contains39
native event IDs and98 authored silent strings. JSON/review in Voice Line Mapping.
STILL_EVENT.bin original slot counts verified. Six pre-slot-read group-base hooks
cover primary/alternate text and voice branches; original event flow stays native.
Actual/fixed speaker-domain tracking avoids595/596 system-actor collisions.
784 route cases,21 loader cases and existing battle dialogue tests pass. No new
voice recordings or modifications to native event archives. Live checks pending.

## 14 December: Toshiie and Motochika strategy/cutscene coverage

Both now use authored, character-specific strategy lines across the same39
events as Gracia/Yoshimoto (49 lines each). Unmatched speech stays silent.
Original XL gallery busts are used for strategy panels. Cutscene identity,
subtitles, mouth-animation references and scoped event equipment handling now
cover all four imports. Existing battle dialogue recordings remain installed.
See MODLOG and tools/offline-xex/prepare_all_xl_strategy.py.

Installed in the normal empires-xl build; offline verification passed.
Live scene confirmation is still required.
