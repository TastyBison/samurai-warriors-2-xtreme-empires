# Separate content and gameplay development

## Baseline

The six XL characters and their compatibility fixes form the common baseline.
The current regular-play package is `empires-xl`. Keep Ujiyasu out of that
package until his SW4 work is explicitly integrated and validated.

## SW4 track

Use `feature/sw4-characters` for SW4 character work. The source under
`empires-sw4-ujiyasu` preserves the earlier experiment, including its existing
movement and Musou work. Port its focused changes into `empires-rex10`; do not
replace the latest XL source with the older fork. Recheck added officer slots,
campaign deployment, dialogue, cutscenes and battle results after integration.

## Optional gameplay track

Use `feature/optional-gameplay` for the requested changes documented in
`empires-rex10/docs/QOL-ROADMAP.md`. This includes player/AI ATK and DEF rules,
leader defeat protection, troop aggression, reinforcement routing and visibility.
Those notes contain both requests and unresolved design choices. Creating this
branch does not implement them or approve unspecified values.

Every gameplay adjustment needs an explicit option with its original behavior
available. Keep these options off in the standard profile. Content-only users
must not inherit balance changes merely because both tracks are merged.

## Integration and saves

Shared correctness fixes belong on `main`, then merge into both feature branches.
Use focused commits to make merges reviewable. When feature work is ready, test
standard, SW4-only, gameplay-only and combined profiles before updating releases.
These are intended profiles, not four builds already created today.

Git merges source. It does not merge game archives or save files. Keep test
profiles and saves separate. Do not overwrite the normal release while testing.
Retain the existing launchers and known build hashes for rollback.

## Source publication

The repository has a root allowlist. Add authored source deliberately; do not
remove that protection to upload extracted assets or build directories. Review
`git diff --cached --stat` and the tracked-file inventory before publishing.
