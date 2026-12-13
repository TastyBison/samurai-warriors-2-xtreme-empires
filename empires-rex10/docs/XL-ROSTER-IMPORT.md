# XL roster import contract

The target is the user's Windows Empires recomp. Inputs are their local Xbox
360 Empires data and installed SW2 XL DLC. No second game runs during an Empires
battle. Assets are privately converted from these inputs; source game archives,
normal saves and the approved launcher are kept intact.

Empires owns character identity, campaign state, input, combat simulation, AI,
collision and rendering. Converted PAC animation/control records cross the asset
boundary in the native Xbox big-endian format. The converter must explicitly
adapt the attack-record schema; recompiling PowerPC does not adapt game data.
Engine-specific special actions need separate Empires implementations where the
XL behavior is not already available.

## Scope and order

1. Kojirō (motion slot 104) and Katsuie (105): retain their Empires identities and
   unique bodies; replace their reduced combat sets with XL sets and subsequently
   import required weapon attachments, projectiles and effects.
2. Toshiie and Motochika: replace the corresponding generic officers with their
   full XL bodies, weapons, animations and compatible combat behavior.
3. Yoshimoto and Gracia: add roster support after the four existing counterparts.
4. UI, voice, weapon tiers, progression, special/true Musou and result poses must
   each be checked. The previous PS2 work provides field-layout evidence, not
   proof that Xbox data or executable behavior is identical.

## First diagnostic slice

`tools/offline-xex/prepare_xl_counterparts.py --stage` converts XL main and player
PACs into a separate `empires-xl-test-data` archive copy. Main animation blocks
are retained byte-for-byte. Each of 140 attack records is adapted from 60 to 48
bytes; runtime pointers in 290 control-state records are cleared for rebuilding.
The widened projectile ID is a big-endian uint16 in XL and a uint8 in Empires.
The low byte is at offset 25, unlike the PS2's little-endian source offset 24.

This first slice disables XL-only projectile references (IDs >=255), pending a
separate mapped projectile/effect bank. It is explicitly not a complete moveset
release. This prevents accidental elemental-effect substitutions from being
mistaken for a successful import. Existing common projectile IDs retain Empires
behavior in this slice and must later be compared with XL.

The test launcher is `Play Empires - XL Roster Test.cmd`, with a copy of saves in
`empires-rex10/xl-roster-userdata`. It uses the corrected GPU runtime, HP colours
and accepted custom-officer label build. Converted assets remain in a separate
data root; use the normal launcher for the unchanged approved game.

## Verification

### Extended candidate, 2026-11-20

The separate roster launcher now enables `sw2e_xl_extended`. Toshiie and
Motochika replace only their existing generic identities, using new body slots
66/67, motion slots112/113 and equipment templates141..148. Their original
campaign identity, portrait and voice fields are retained pending UI/audio work.
All four weapon tiers are converted; runtime probing currently covers tier2.

Correction after the user's battle test: unitbase body selector is byte6, as
read by battle setup82140E14, not byte5. The earlier converter incorrectly
changed byte5 and left the generic body active. Byte5 is now restored, and only
6/7 change. Preparation also recognizes the private motion slot when a caller
requests a generic body. The revised native probe actually calls the actor
constructor and checks body/motion/equipment selection, in addition to parsing
assets. Both characters pass this selection probe; visible battle rendering and
the reported repeated charge noise still require confirmation.

The user subsequently confirmed the imported Motochika body appears. New
body IDs66/67 also need officer classification independently of resource IDs:
native input dispatch treats body>=60 as special entities. The candidate now
corrects audited actor-body range condition results for only66/67, retaining
the real register value for model lookup. `generate_xl_actor_class_hooks.py`
records74 comparison sites, including input, movement and rendering. Native
officer-predicate checks pass for both imported IDs and five stock controls;
continuous movement, attack input and camera-angle visibility still need live
battle confirmation after this correction.

The user confirmed the control correction works, then reported missing weapons.
Both native body render setup paths reject equipment>=141 and skip attachment
creation. Hooks now admit private141..148;20 boundary cases pass. Startup
synthetic render setup needs scene context and was removed after a test-only
fault; actual instantiated weapons are inspected through real battle setup
logs (`SM2 XL live attachment` / `SM2 XL live render setup`). Visibility of the
weapon still needs battle confirmation; loaded meshes alone do not establish it.

The user then confirmed the weapon appears; live logs show both shamisen
parts attached to bones20/21. Current projectile candidate imports18 effect
recipes and20 EFB records, with26 verified source-byte78/native-byte69 links.
Recipe131..148 and EFB396..415 are private; native stock data and null395 stay
unchanged. `XlEffects.cpp` uses donor EFB data/flags with native attached and
transient emitters, storing persistent nodes in the normal cleanup outputs.
XL batching families are emitted individually to avoid overrunning the native
16-entry batching cache. Effect109/group13 remains pending for Toshiie;
Motochika's imported bank has no disabled mapped-effect references. Orb
detonation behavior is a separate, still-pending code port.

After rebuilding recipes, stage the archive while closed and copy
`effect-recipes.bin` plus all four `*-projectile-bank.candidate.bin` outputs to
the test build's mods directory (rename candidate banks to their runtime names).
`XlEffectLayout.h` is generated alongside assets and requires a runtime rebuild.
Battle logs must confirm private EFB fixup20/20 and actual emitter creation;
startup parser checks do not prove visible projectiles.

Rebuild assets with `python tools/offline-xex/build_extended_roster.py --stage`
only while the isolated client is closed. The runtime also needs the generated
body/motion/weapon descriptor files in `gpu-xl-roster/mods/xl-roster`.
`generate_roster_pool_hooks.py` generates the bounded cache hooks and audit;
do not globally increase native motion106 limits across adjacent special buffers.
The equipment status cache must contain149 bytes; the original141-byte cache
would corrupt the equipment table pointer with these extra template IDs.

`tools/Run-XlAssetProbe.ps1` launches the isolated native resource diagnostic;
`-StopOnly` stops only that test executable. It does not enter a battle or verify
combat. `verify_extended_roster.py` independently checks archive invariants and
the latest probe's loaded bodies, motions and weapon attachment resources.
The current report passes these checks; visual automation was unavailable due
to repeated capture timeouts. Keep gameplay verification explicitly pending.

Toshiie's rage activation/timer, damage factors and native stagger threshold are
implemented. The opt-in asset probe also executes the actual native damage
routine with private synthetic actors:32/32 buff/passive/later-modifier cases
pass. This does not verify animation-trigger timing or stagger response in a
live battle. `verify_xl_rage_source.py` checks the local donor PAC and binary,
hook locations and that native probe result; `verify_xl_rage.cpp` checks timer
duration, fractional-frame boundaries, refresh and actor reuse.

Incomplete: XL projectile effect recipes and remaining special mechanics, imported
portraits/voices, battle/menu/result-pose coverage, Katsuie's foot alignment and
visual confirmation of the new chest buff effect. Do not promote this candidate
over the approved normal build yet. The prior verified roster executable/mods
are retained in `captures/2026-11-20/xl-verified-before-extended.zip`.

- Validate all packet boundaries, counts and field-width conversions.
- Verify every untouched archive index record and original archive prefix byte.
- In a fresh Free Mode battle, check each imported character's idle, normal
  chain, charge branches, jumping/running/mounted attacks and basic Musou.
- Compare XL-specific projectiles, weapon attachments, damage and special
  mechanics against XL; visible animations alone are insufficient.
- Verify save/reload, AI opponents, weapon progression and mission-end poses.

The static XL export tool crashed reading an unmapped zero-size export section
at 0x88D30000 after writing the code/data sections. Do not run it again unchanged.
The existing section files are sufficient for current offline analysis. No guest
game execution was involved in that export.

## Latest Motochika projectile correction (2026-11-20)

The user confirmed that X,X,X,Y no longer crashes and uses the correct projectile.
The former crash came from the native event fallback table, which is now privately
expanded to416 pointers; the native initializer passes20/20 imported effect IDs.
Orb family17 now uses native batch instance records with a private emitter slot.

The latest candidate additionally selects the private projectile bank at the start
of82120CC8, before its placement and spread calculations, rather than only in the
final constructor. Stock records were previously supplying those calculations.
Donor flags, offset bytes and four-extra-shot angles have been checked against
XL. The expected orb patterns are1/3/1/5 shots for prototypes295/305/308/344.
R1+Y count/placement needs fresh user confirmation. Orb detonation remains pending.
The approved default build has not been replaced.

User subsequently confirmed R1+Y orb count and placement are correct. Live log
shows204 ->230 ->231 and the expected private237(XL344) five-shot dispatch on
two activations. This confirmation covers that move, not the full combat import.

## Orb detonation and Musou costs

Implemented the donor's strum-triggered replacement of owned orbs with burst296
(private235), using native projectile collision/damage and effect cleanup.
The gate matches XL's integer-frame crossing and inclusive trigger interval.
Existing orb IDs and the native64-slot projectile pool are preserved.
Motochika's parsed XL move variants now charge70 Musou for R1+X and40 for R1+Y,
and reject activation below the threshold. Four native low-gauge cases pass.

User confirmed the updated behavior works. Live evidence includes five-orb and
one-orb detonations and R1+Y deducting40(47 ->7). Full R1+X deduction still needs
its own logged activation; source cost and rejection checks pass. The normal
approved default is unchanged; this remains the isolated XL Roster Test.

## Motochika sound candidate

The private test now extends bank2 with seven exact XL sound effects(585..591).
All73 existing programs,77 existing sample descriptors, other bank headers and
the full original BDX prefix are preserved. The extended wave bank is appended;
only bank2's native runtime descriptor points at it. Original/default data stays
unchanged. Runtime metadata: mods/xl-roster/motochika-audio-bank.bin.

XL admits sound codes113..119 into bank2, while Empires routes them elsewhere.
XlAudio.cpp supplies XL's translation only during Motochika's control/contact and
owned-projectile sound calls. His control records use114/115 and R1+X uses113.
The bank/mapping probes and preservation checks pass; audible timing and sound
identity still need user confirmation. Run verify_motochika_audio.py for checks.

### Revised audio candidate and portraits

The first sound test was unsuccessful. It also lacked XL's extra per-cue gain
values: native indexes for shamisen cues114/115 read zero. The revised build
imports all seven exact XL gain values and passes7/7 native gain probes. Sound
tracing is enabled to diagnose any remaining mismatch; audible confirmation is
still pending.

Private portraits.tl contains all four XL expressions for Toshiie and Motochika,
using source textures104..111 exactly. XlPortraits.cpp redirects common portrait
setup only for imported bodyIDs66/67 and restores the stock atlas afterward.
Other officers and the original voice selectors are preserved. Live menu/HUD
verification is pending; the separate Musou-overlay art path is not covered yet.

### Battle HUD plate correction

The user confirmed Motochika's shamisen is audible and his menu portraits work.
His battle HUD originally used a separate Yukimura plate. Both exact XL battle
plates are now appended:3625=Toshiie(source59),3626=Motochika(source60).
The native822A3248 loader is scoped by resolved officer221/169 and its file
selection is overridden at822A32F0. Native allocation and resource cleanup stay.
Motochika's HUD is user-confirmed; Toshiie's live check is pending. Both Toshiie
menus(expressions104..107) and HUD plate are staged and byte-verified.

Motochika still uses the shared spear item in Equipment. The requested Special
category and a separate shamisen item set are pending; shared spear data must
be preserved. No weapon-menu change has yet been claimed.


### Toshiie mission crash: invalid prop transform hook removed

User reproduced the crash again. Dump30252 (20:49:41) maps to native8215D670+host63, caller8215E4A4. The normal log proves native transform count246 was already correct, and setup fails on model238 after214/218 succeed. The temporary private table candidate did not fix it.

Actual cause: generated sw2e_xl_pool_8215E424 overwrote transform indices234..245 with246, reaching the native out-of-range branch. Setup then unconditionally passed null to its bounds initializer. Removed this hook from the generator, manifest and include; removed the redundant temporary transform-table wrapper. Private model IDs now retain valid rows in the native246-row table; decorative props retain their zero records rather than a null pointer.

Added a native probe calling8215D670 on both24-byte halves for every private model214..245 and checking copied bounds. Release build passed; live diagnostic startup passed64/64 plus existing constructor/resource probes. Archive/default-build preservation verifier passes. Full Toshiie Fight/HUD confirmation remains pending. Isolated candidate reopened; approved default executable unchanged.


### Toshiie XXXY crash: XL attachment mode7

User confirmed Toshiie now enters battle with correct portraits, then XXXY crashed. Log states167/168/169 and dump1056 identify a guest0x60 read. Host14046F8F0 disassembly maps to native82158F94: collision instance at attachment+80 is null. The attack updates a hand weapon's collision flags.

Source XL88165560 accepts attachment modes0..7; Empires82154868 only accepts0..6. Toshiie source equipment130..133 byte35 is7 (converted byte19), so native falls through without assigning its auxiliary/two-bounds selectors. Confirmed XL jump-table8800CB50 entry7 targets88165684: slots0/1 have collision, slots2/3 are auxiliary, slot1 has two bounds. Added scoped midasm hook821549CC reproducing those exact selectors for private Toshiie templates141..144 mode7 only. Other templates/modes unchanged. This repairs missing collision construction rather than skipping the charge update.

Release build passed. Diagnostic startup passes32/32 donor-routing/native-mode-preservation checks,64/64 bounds initializers and existing constructor probes. Added per-attachment bounds pointers to live setup logging. Candidate reopened; fresh XXXY gameplay retest pending. User-confirmed portraits and mission entry recorded; default approved executable unchanged.


### 2026-11-21: Four-tier XL weapon inventories and blacksmith integration

- Added16 separate inventory IDs160..175 (four per officer), with no fifth weapons: Toshiie Training Blades/Strength & Loyalty/Valor & Trust/Dragon's Bite; Motochika Shamisen/Tsugaru-jamisen/Silken Strings/Golden Ginkgo; Kojirou Nodachi/Drying Pole/Blade of Ganry~/Deathly Shadow; Katsuie Twin Axes/Black Whirlwind/Land and Sky/Heaven and Earth. Source names are copied byte-for-byte, including the game's encoded macron placeholder.
- Exact source references: XL name pointer table88028538; base-attack bytes8800EA14; fourth-weapon templates8800F56A (19bytes each), used by native XL88178028. Classes26/27/30/31 provide four tiers from their5-wide XL rows, excluding each fifth. Fourth power45/45/42/46, exact elements and all eight source attribute/value entries imported. Empires and XL attribute layouts match for existing weapons. Native runtime20-byte record and sidecar20-byte record are owned by XlWeapons.cpp, rather than reusing generic inventory.
- Categories requested by user: Toshiie Sword(0), Motochika Special(2), Katsuie Sword(0). Kojirou remains Sword(0). Special is the native third blacksmith category, not invalid/fallback category3. Private classes40..43 resolve through native82177410/82177438 to these categories; normal officer category, blacksmith strategy and all-category upgrades now share these assignments.
- Higher tiers are not automatically granted: first weapons begin owned; native blacksmith82186740 unlocks second/third for the appropriate category, including all-category strategies that call all three native categories. Existing Empire blacksmith levels synchronize when the weapon list is requested. Fourth weapons retain the native fourth-weapon award path and source fixed bonuses, via a scoped822165B4 selection hook and private82216458 factory. No fifth tier is exposed.
- Private records, saved getters, upgrade commits and equipped tier mapping are separated from the original121 items. Saved private progression currently resides in the isolated candidate's mods/xl-roster/weapon-progress.bin, a versioned328-byte sidecar, not the stock save layout. The sidecar is per candidate installation. The approved default game and original saves are unchanged. Full multi-campaign/profile progression round trips have not been visually exercised.
- Initial Equipment crash: native >=127 validity checks skipped private IDs during list/preload construction, leaving a null preview. Added scoped validity hooks in five item UI routines and private save normalization. User then confirmed correct names/pictures, but leaving/re-entering battle crashed in native heap allocation during preview reload. The expanded native archive72 experiment was reverted: its contents are now byte-identical to stock. Instead, persistent16-picture SystemHeap TL supplies only the final copy source at822EA15C; native source index is kept in bounds at822EA138. Native temporary preview archive loading/freeing and cache sizes remain stock. General weapon-picture drawing redirects only private IDs in the121-texture weapon atlas.
- Native diagnostic checks:96 inventory/tier/category/fourth/name/attack cases;24 actual Equipment-list selection/locked-tier cases using a temporary restored officer pool;96 actual native blacksmith cases with stock/private records restored and no probe writes;64 repeated native preview cache allocate/copy/free checks. Source model/texture byte checks cover112 attachment components across all16 items. Native tier model checks cover24 Toshiie/Motochika resource loads and selections; Kojirou/Katsuie all tiers are byte-verified against source, not visually verified in battle. A title-only archive request and Kojirou model-load probe were removed because their scene context is unavailable; those failed diagnostics do not count as evidence.
- Fixed PrepareActor tier reuse: an existing private template141..144 or145..148 is now decoded by subtracting its template base, not modulo4 (which picked the next tier). Item160..175 input still selects its proper modulo4 tier. Native models for each tier remain separate; menus are not merely reskins.
- Latest user confirmation: Equipment names/pictures look correct, and the revised build no longer crashes on re-entry. Treat this as confirmed for that tested path; all16 battle weapon appearances, long-run progression and all fourth-weapon awards are not yet visually confirmed. Candidate remains separate from approved default. Verification report: captures/2026-11-21/weapon-items-verification.json.


### 2026-11-21: Reported battle weapon-tier appearance needs renderer verification

User suspects lower-tier selections still render third/fourth models. Do not equate imported source-file byte checks or template-selection probes with visually confirmed battle appearances. Latest Motochika battles at12:31:26 and12:31:41 selected template145, the first-tier template, but old diagnostics did not record attached model IDs/render bindings. Requested character/equipped name is pending.

Added read-only render-setup diagnostics for imported bodies66/67 and existing26/27. Each active attachment now records model ID, exact descriptor texture/mesh archive entries, and the actual native renderer data pointer (+232 static or+336 skinned), compared to that model's private cache entry. No model/tier behavior changed on this evidence. Release build passed and isolated candidate opened with -NoProbe (normal runtime-xl-roster.log) to avoid asset warmup affecting the comparison. Default build and working checkpoint remain unchanged. Fresh battle renderer trace and visual comparison still pending.


### Motochika first-tier renderer verification

User supplied Equipment (Shamisen, base attack20) and battle screenshots, suspecting the decorated grey/purple rectangle was a third/fourth weapon. Normal-load runtime-xl-roster.log at12:37:36.460 records template145, model226(slot0)/222(slot1), texture3585, meshes3593/3586. Both renderer data bindings match their exact model cache entries. Staged files map to XL w_motochika0.g1t(source1253), w_motochikaB0.g1m(1263) and w_motochikaA0.g1m(1254), previously byte-verified.

Decoded the four source weapon textures for comparison (G1TG DXT5, 256x64, payload at40, swapped16-bit words). The first texture itself contains the grey ornamental body pattern visible in the screenshot. Second is gold/white, third blue/gold, fourth red/gold. Thus this reported appearance uses the genuine first-tier donor asset; the white menu illustration is visually different from its battle texture. No tier-selection change is justified by this trace. Other officers and remaining tier appearances remain live-unverified. Evidence report: captures/2026-11-21/motochika-first-tier-render-verification.json; contact sheet: motochika-weapon-texture-linear.png.


### 2026-11-21: Toshiie Normal-type move list and special descriptions

User reported Pause Info incorrectly showing Charge and two Yukimura flame-dash descriptions. Their XL screenshot confirms Type Normal, Special1 Increase attack strength, Special2 Call your horse to your side. They explicitly clarified the pictured XL character is low-level and the chart is not the full moveset. Do not copy/cap that low-level chart.

Located native type getter8232CFC8: ordinary motion0..25 use its stack table, private112 falls through to0(Charge). The getter also feeds battle stat setup821A8468+27. XlMoveList.cpp now resolves runtime officer through821618D8 and returns1(Normal) only for base221. Native growth getter821628F0 (officer record+84) is untouched. Native chart rendering and later unlocks still use the actual growth value.

Located native special description822901F8 -> motion getter822334C8. Private112 originally returns0 for both, selecting English flame-dash text543. Added112 entries5(native weapon-buff wording) and1(native horse text), plus a scoped822902A0 first-string hook using exact donor English Increase attack strength atXL880189E8. Wrapper822901F8 scopes this text to Toshiie only. Horse text atEmp82031674 exactly matchesXL880189C8. Other characters' lookup/type behavior remains native.

Existing Toshiie rage implementation is already based on XL: state203, activation frame43,1800 update ticks, native outgoing/incoming damage hooks and armour-threshold behavior. Native32-case damage probe passed again; live buff/visual confirmation remains pending. Source204 horse attack has flags52=10000000, converted native40=10000000 identical to stock Yukimura204, frame41 preserved. Native821213E0 at82122018..82122028 dispatches that bit to82127050 horse summon; no new horse replacement was added.

Release build passed. ProbeMoveList passes32 checks:14 Normal-type cases plus14 untouched native growth-byte cases,2 description IDs and2 scoped-string cases. verify_toshiie_move_list.py verifies exact donor wording, converted/source/native horse flags and buff trigger; existing weapon and rage checks pass. Normal-loading isolated candidate reopened with -NoProbe. Fresh Toshiie menu/special gameplay confirmation pending. Default approved build unchanged.


## 2026-11-21: Toshiie attack-buff visual (offline update)

User confirmed Normal-type move list and horse call; attack-buff aura was missing.
The prior live log confirms rage activation at 14:17:51.290, but no visual claim is made.
XL88132DA8 calls881966C8, which selects aura29. The byte-indexed switch in
88196130 maps29 to88196374: EFB220/219 via88195ED8 ->88194A28, chest transform+48,
effect groups3/0, flags9. Imported those exact two definitions into private416/417,
appended after all existing mappings. All58 staged effect banks retain the first416
rows; other archive index entries, portraits and weapons were preserved.

StartRageEffect now runs at the existing activation boundary. The 1800-update timer
returns a single expiry notification to stop the attached pair. Refresh, actor reuse
and effect-bank reset clear tracked attachments, with node identity checks against
pool recycling. Existing damage modifiers and horse behavior were retained.

Release build passed and the isolated candidate executable was staged. Offline
verification checked donor dispatch, exact staged effect bytes in58 banks, all stock
rows/sentinel, and timer activation/expiry/refresh/isolation tests. Existing roster,
move-list and damage-source checks passed (their native runtime evidence predates
this change). Report: captures/2026-11-21/toshiie-buff-visual-verification.json.
The game was NOT launched, as requested. Visual confirmation remains pending.


## 2026-11-21: four XL battle voice sets (offline candidate)

User confirmed Toshiie's buff effect now works, then requested voices for the four
imported officers. Imported exact Xbox XL voice programs/sample descriptors/waves:
Toshiie selector26/bank67, Motochika27/68, Kojirō30/71, Katsuie31/72. Selector IDs are
verified against XL unit-base rows29/30/33/34; Gracia/Yoshimoto28/29 are not used.

Private resident bank2 now contains128 programs/132 samples: its prior80 programs
and84 samples (including the seven shamisen sounds) are preserved, with48 voice
programs appended. The original multi-layer SFX60/63 retain every layer. New HDX
header and BDX payloads are appended; all stock banks and original BDX bytes remain.
Metadata mods/xl-roster/voice-bank.bin redirects only bank2's header/wave descriptors.
The source/native battle voice gain is5.0; all sample volumes/rates/loops remain XL.

XlAudio scopes native822743B0 and translates only its queue requests at82272890,
preserving animation timing, spatial/Musou emitters and cancellation handles. Actor
identity is resolved using the native192-byte runtime record unit-base pointer at
825AD178 and the unit-base table827A6B80, never by shared generic body28/29. Specific
campaign identities104/105 and unique templates35/36 are supported alongside221/169.
Other generic and custom officers retain native voice routing.

For message record827A6B70+7440, speech type1, base speaker169/221 only, native
8225E2F8 receives negative voice ID and uses its existing text-only fallback. This
keeps Empire base/strategy text without playing unrelated generic speech. Existing
Kojirō/Katsuie Empire announcements remain native. This does not invent XL dialogue
for Empire-specific situations.

Release build passed. verify_xl_voices.py independently checks48 exact voice wave
payloads and programs, all prior80 programs/84 samples, native dispatch locations,
announcement fallback and unchanged default EXE. Shamisen and buff asset checks
also pass. Candidate EXE staged to gpu-xl-roster; no game was launched. Audible
confirmation and live text-only announcement behavior remain pending.
Report: captures/2026-11-21/xl-voices-verification.json.


### 2026-11-21: voice routing correction after live failure

User tested Toshiie and still heard generic attacks/base announcements. The live
17:29 session loaded the128-program bank but logged zero translated voice requests.
The first offline bank audit did not verify runtime ownership; no audible-success
claim is made for that build.

Added ObserveVoiceActor at the start of native821226B0. It records the actual
actor's sound index(+1046), body(+988), and loaded motion state(+980/+28). Only
66/112,67/113,26/104,27/105 select imported voices. Every other actor explicitly
clears its index, and bank initialization clears the registry. Voice selection now
prefers this verified live actor association over the unit-template lookup. Logs
record owner binding and initial voice requests to expose any remaining failure.

The original announcement hook covered script-global messages only. Dynamic battle
messages use8225EAC0 to read their own context+272 voice code. Native8225EAD8 writes
speaker body at context+284 (8225F498/82261200 derive it from unit-base byte6).
The getter now returns native no-voice(-1) for66/67, leaving text rendering and the
normal negative-voice fallback intact. Other officers' messages are unchanged.

Release build passed; exact audio asset audit still passes. Revised executable
staged and reopened for a fresh-battle user test. Audible confirmation pending.


## 2026-11-21: text-only voice replacement review pack

User confirmed Toshiie's attacks now use his XL voice after actor-observation routing.
His spoken generic announcements remain audible: the latest message silencing is
NOT confirmed working. User requested a text catalogue to choose replacements and
prefers using as many suitable original XL recordings as possible in-game.

Created workspace/Voice Line Mapping with four92-slot Empires checklists, original
text/voice labels, slot IDs in decimal/hex, and blank replacement fields. Verified
character-owned XL shared-comment entries: Toshiie20, Motochika17, Kojirō14, Katsuie20
(71 rows; duplicate audio may be reused). Character groups are XL26/27/30/31;
Empires reference groups30/31/26/27. Reference generic wording is not asserted to
match the exact failed fallback heard at runtime. Situation hints are editorial,
not an audited enumeration of game trigger names. Slots14..25 are reserved blanks
in these four Empires reference groups; all92 slots are retained.

Additional scenario catalogue has1785 distinct XL-expansion voice labels with
captions and scenario/message-slot provenance from104 scenario archives. Most
speaker assignments are UNVERIFIED, explicitly marked; none guessed by voice-ID
order. Caption variants sharing a recording are retained. Shared line ownership
comes from sysmes section2's per-character groups. XL logical cue=subtitle label+
2182 (88213F00); signed mapping table88031B58 (88213090) selects source descriptor,
with values>=10000 addressing vo_desXL(index=value-10000), otherwise base SW2 audio.
Some shared XL comments deliberately reuse base-game recordings.

No audio was exported; no game files/voice mappings changed for this request.
Native PCM decoding tool vgmstream was downloaded from its official release before
the user clarified text alone was sufficient; no audio batch extraction was run.
Exporter: tools/offline-xex/export_voice_text_review.py. Source-based pointer,
string, descriptor and ID checks passed; output contains368 distinct comment IDs.
Await user replacement choices, using e.g. T-E036 -> X7545 (example format only).


## 2026-11-21: expanded XL text catalogue and missing encounter

User correctly noted the character shared lists were incomplete and requested all
XL text. Found X5618: "I am Toshiie Maeda, loyal to the Devil Shibata!", in SC07_05
and SC10_03; added it to Toshiie's file as an explicit self-identification, without
claiming speaker metadata was decoded. Adjacent X5619 is also in the encounter
search file, with same-speaker ownership explicitly unverified.

New exporter tools/offline-xex/export_full_xl_text.py removes the earlier DLC-only
voice-bank filter. Exported every nonempty string in all5 sysmes sections, both
subtitle/notification sections of all104 scenario archives, and both mercenary
subtitle tables:19744 indexed rows. Spoken-subtitle subset11026 rows;7675 distinct
numeric voice labels overall. Includes base SW2 recordings reused by XL and
untagged strings. Repeated captions are not counted as unique recorded lines.

Separately captured929 inline event/intermission text candidates, retaining archive
entry and byte offsets. These are candidates, not a claim that every recorded sound
has a subtitle. Speakers remain UNVERIFIED except the four shared-comment groups.
A stricter word-spacing filter removed floating-point byte patterns, and130 obsolete
self-generated source files from the first extraction pass were removed.

Output: Voice Line Mapping/Full XL Text, with full master, dialogue-only master,
per-source files, encounter search aid, JSON provenance and coverage report.
Existing92-slot Empires review IDs remain intact. No audio exported, no game files
or runtime mappings changed. Complete per-table pointer/count checks passed, with
explicit verification of104 scenario coverage, base-audio inclusion and X5618.


Dedicated encounter discovery: inline captions in ENCOUNT_26/27/30/31.evt match
XL's four character selectors. Added all15 extracted encounter captions to each
character file and Full XL Text/Encounters - four characters.txt. Toshiie has3,
Motochika4, Kojirō3, Katsuie5. These use S<archive>-inline-<index> source references
with byte offsets. Numeric voice cues for inline event captions remain unresolved;
they are not falsely labelled with X IDs. Grouping is by the event filename's
character selector; full event-command speaker/audio decoding remains outstanding.
