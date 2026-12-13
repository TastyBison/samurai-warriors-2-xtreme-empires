# Gracia: additional XL roster officer

Updated 2026-12-04. Gracia is officer416, preserving invalid sentinel415 and all
400 stock /15 custom officers. Use `Play Empires - Gracia Test.cmd` in the project
root. The separate `empires-gracia-test` runtime, archives and userdata are private.
Never launch games automatically. Main XL and SW4 installed builds stay intact.

## Current test and correction

User confirmed the right menu detail panel displays Gracia and her portrait, but
her list row and force name were blank, army was ???, and she did not appear in
battle when selected in the second slot. Thus selection alone was not working.

The updated candidate admits416 at17 reviewed scalar-ID checks: list row/name,
force-slot name, clan ruler/commander setters, battle slot-to-unitbase conversion,
battle slot stats, allied roster and force count/strength/status, selected/player
ID storage, and reverse-lookup model preparation. No stock officer-indexed array
or enumeration bound is enlarged. `deployment-hook-audit.json` lists each site.
`82193020(595)` now explicitly returns416, without scanning beyond the stock pool.
In particular8233A060 previously returned empty unitbase594 for officer416; it
now resolves595. All normal/invalid IDs retain their native results.

English unitbase name fields use reserved marker32766/32766, handled by scoped
name wrappers. The prior761 marker collided with the game's empty-name index.
The private staging tool now preserves its private runtime TOML across rebuilds.

Full runtime compilation and production-code synthetic tests pass. Tests execute
the real first/second battle-slot conversion, clan ruler/commander setters/getters,
identity/HP/ATK/DEF/troop accessors, selector, name routing and snapshot sidecars.
Prebattle body-resource consumers reach body68 (resource resolver stubbed in the
fixture). This does not prove in-game rendering, moves or complete campaign use.
Next manual check: visible Gracia list/force name and actual battle appearance.

## Resource layout and verification

| Resource | Gracia value |
|---|---|
| Officer / unitbase |416 /595 |
| Body / motion |68 /114 |
| Equipment |149..152 |
| Weapon models |246..253 |
| Inventory items |176..179 |
| Name marker |32766 |

Donor XL unitbase row31, body/motion28. Body entries620..624 and alternate829;
parameters450[28]; main890 and auxiliary891.290 control states retained,
140 attack records converted60 to48 bytes; animation bytes preserved.
Four exact portrait expressions112..115 in atlas26 and HUD61.
Four tiers: Bracelet, Emerald Brace, Exalted Beauty, Sacred Grace. Item base
ATK19/27/35/42; fourth fixed element/attributes retained; no fifth tier.
Eight ring mesh components and associated textures/transforms staged.
437 effect definitions,35 recipes,27 remapped private projectile IDs.
Effect atlas preserves111 native textures and appends two donor textures.
Donor differences80/104/105 remain pending; exact special-effect behavior untested.
Attack voice bank preserves128 existing programs and appends12 Gracia programs.
Gracia announcements are silent pending user-selected dialogue mappings.

`prepare_gracia.py` and `verify_gracia.py` cover donor conversion.
`stage_gracia_build.py` and `verify_gracia_staged.py` cover private installation.
`gracia_slot_regression.py` plus `tools/build_gracia_slot_tests.cmd` compile tests.
Evidence: `captures/2026-12-04/gracia-slot`, candidate asset manifest and staged
verification JSON. Build using `tools/build_defeat_diagnostics.cmd`; install its
output EXE only into the Gracia runtime when the game is closed.

## Remaining work

Gracia-specific special-action behavior and full combat require tracing/testing.
Campaign officer enumeration is not globally expanded: additional placement,
recruitment, prison/policy/results paths need individual capacity audits.
Native campaign serialization stays unchanged; exact38060-byte snapshot-bound
sidecars retain the extra156-byte record. Real game save/reload remains untested.
User-selected assist/Defend Officer dialogue is XL X5367, archive2097 SC00_00.BIN,
section3 entry149. Mapping note is in Voice Line Mapping; audio/event not installed.

## Latest manual result

User confirms Gracia appears and works in battle. Battle-end crash remains;
full log saved in captures/2026-12-04/gracia-slot/confirmed-battle-end-crash.log.
True Musou voice is missing and needs tracing next session. Both stance specials
must consume Musou; cost implementation pending. Scripted595/416 and dynamic
body68 generic announcements are now muted; intended combat programs remain.
User has finished testing tonight; do not launch the game.

## 2026-12-05 combat corrections

Production stance setter8211CEC8 now applies the donor cost flags to motion114
states203/204. Both donor flags include0x40 and no variant bits:40 Musou per use,
rejected below40. Existing Motochika behavior retained; no unrelated move costs.
True Musou state180 voice scheduling uses donor frame pair41/46 at884A17E8.
Native Empires821222D4 rejected motion114 before its timing table; scoped gate
and two-byte private row reuse the native frame crossings and identical event
pair table. Attack/announcement bank unchanged. In-game verification still needed.

The saved crash is a guest-heap null-link read during sound cleanup. The nearest
function label82354D58+70C lies in heap-coalescer82355400 code, not proof of a
failure inside82354D58 itself. Older defeat logs also have a null coalescer link,
but the present log cannot prove the same ownership fault. Null-link-only snapshot
is enabled for Gracia independent of expensive continuous diagnostics. Normal
allocator calls do no new memory queries or disk writes. The original operation
and exception remain; this is evidence capture, not a claimed crash fix. Next
failure writes heap-defeat-diagnostic.txt in the private runtime, with block,
neighbour, heap and guest stack data. Full tracing remains disabled.

Regression script gracia_combat_regression.py compiles the production stance
wrapper and voice hooks against bounded memory fixtures; verifies both specials
at0/39/40/41/200, disabled/unrelated preservation, exact donor frames/event table.
Evidence in captures/2026-12-05/gracia-combat. Do not auto-launch games.
