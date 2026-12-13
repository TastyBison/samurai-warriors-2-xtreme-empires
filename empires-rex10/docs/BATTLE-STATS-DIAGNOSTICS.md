# Battle officer stat logging

Installed 2026-12-04. Diagnostic only; no stats, balance values or saves changed.
No game was launched automatically. XL runtime only; SW4 fork unchanged.

Run `Play Empires - Battle Stats Diagnostics.cmd` in the project root and enter
a fresh battle normally. It shares the existing XL roster save directory.
Heavy heap/audio tracing is explicitly disabled by this launcher.

Files:

- `empires-rex10/gpu-xl-roster/battle-officer-stats.csv`
- `empires-rex10/runtime-battle-stats.log` (battle-start/output status)

The CSV appends across runs and battles. Session and battle columns distinguish
captures. side0 is the player's army; side1 is the opposing army. `officer_id`
is the campaign officer ID, not a body/model ID. Missing fields contain-1.

Three event types are intentionally separate:

- `roster_profile`: one setup snapshot for each valid officer in the two8-slot
  rosters. These are the runtime profile's input stats, NOT finalized combat stats.
- `unit_ready`: one initialized officer unit record. `unit_attack/unit_defence`
  are abstract unit stats; do not compare them directly with actor Attack/Defence.
- `actor_final`: the actual actor's HP/current HP, Attack, Defence, stat142,
  Attack/Defence multiplier fields, actor/unit flags and classification bytes,
  recorded after native actor initialization. This is the primary evidence for
  checking the500-Attack estimate and effective stat setup paths.

Each row includes difficulty, progression p, strength index q, shared scaling,
both level-factor fields and both army troop totals. Data is observed, not
recalculated from the hypothetical comparison model. Buff/status-dependent
effective-damage helpers and final hit damage are not synthesized by this logger.

All roster inputs and unit stats are captured as setup runs. Final actor stats
are captured when an officer actually loads, including later encounters. The
logger does not force distant officers/models to load. Approach enemies normally
if their `actor_final` rows are not present yet.

Instrumentation is limited to app startup, roster setup823175B8, unit
initialization82318A60 and finalized actor construction82140770. Pre-battle
8221DC30 and cleanup82203D30 stop recording. Each officer gets at most one row
per event per battle (normally at most48 rows), excluding ordinary soldier
actors. There are no per-frame hooks, continuous scans, heap probes or diagnostic
guest calls. Normal/other launchers leave `sw2e_log_battle_stats` false by default.

Validation: release build passed. A harness compiled the production logger and
wrappers with controlled native post-init results. Verified both armies, IDs,
field offsets, captured native500-Attack fixture, scaling/troop metadata, duplicate
suppression, new-battle reset, soldier exclusion, no diagnostic guest-memory or
register changes, and zero memory queries when disabled/stopped. Earlier
cleanup-window regression still passes. Real battle logging is pending user test.

Evidence and previous runtime backup: `captures/2026-12-04/battle-stats/`.

## First live run and activation correction

The first user run produced `runtime-battle-stats.log` but no CSV or activation
line. It did not capture usable stats; never substitute harness fixture values
for that missing live capture. Its log is preserved as `first-run-no-csv.log`.

Removed dependence on the separate82203868 state-entry trigger. Roster
construction now starts the capture directly, with a valid officer unit/actor
construction fallback when setup reuses a prepared roster. App OnPostSetup logs
`SM2 battle stats startup: requested=...` and creates/flushes the CSV header if
enabled. The diagnostic batch counter can include a startup-only empty batch;
compare actual rows by session, batch and event.

Regression now explicitly skips the old state-entry hook, verifies capture
starts from roster construction, and verifies actor-only reused-roster startup.
Build and regressions passed. Updated runtime installed; live retry pending.

## Successful live retry

The retry produced real CSV rows, including finalized enemy actors. Captured
session1796362383598/batch2 reports difficulty3 (Hard), progression4, strength15.
Controlled officer400 initialized at238 Attack,184 Defence,310 HP. Captured
enemy3 initialized at199 Attack,168 Defence,705 HP; enemy156 at183 Attack,
147 Defence,493 HP; enemy297 at175 Attack,141 Defence,448 HP; enemy80 at179
Attack,143 Defence,471 HP. Attack/Defence multiplier fields were1 for these rows.
These are observed actor values, not the synthetic harness fixture or the
hypothetical500-Attack late-campaign estimate. This battle does not establish a
universal stat cap or maximum-progression behavior. Snapshot and summary are in
`captures/2026-12-04/battle-stats/successful-live-run/`.
