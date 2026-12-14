# Baseline recorded 2026-12-13

The existing regular-play XL package is `empires-xl`, launched by
`Play-Empires.cmd` through `Play Empires - XL.cmd`. The desktop Play Empires
shortcut points to that normal launcher.

All six XL characters are included and generals-only. Gracia and Yoshimoto start
unlocked. Ujiyasu remains in a separate SW4 experiment. No planned balance
changes are being added as part of repository setup.

Recorded executable SHA256:
`AA6FA4C7316B43CC137735691E5EFDE556A21C0531BE507EFBECA10B5970BED2`.

The package has independent game data and copied saves. Git does not include
them. Latest additional cutscene coverage passed offline checks but still needs
live testing. The historical narrow-defeat crash is not confirmed fixed.

This source snapshot records the working development state. It does not claim
that a new clone can reproduce the release without the external local SDK,
generated code and privately prepared donor assets.

## Presentation update: 2026-12-14

The normal XL package now includes Toshiie and Motochika strategy portraits,
49 authored strategy lines each, cutscene identity, subtitles, facial references
and event weapon handling. Gracia/Yoshimoto coverage is retained. Shared fixes
belong on all development tracks; no planned gameplay adjustments are enabled.

Current executable SHA256:
`4f18cad19768a89a366941095c9a4307893460885ff265d12ac23827775f74ea`.

The earlier hash above records the original baseline. Previous normal XL files
are backed up locally. Saves were verified unchanged. Offline checks and the
release build passed; live scene confirmation remains pending.

## Custom XL movesets: 2026-12-14

The normal XL build now exposes all six XL styles in the New Officer Weapon
list for male and female custom characters. Their own body, colours and voice
settings are retained. Styles use the matching imported equipment and existing
weapon progression. The existing custom-officer save format is unchanged.

Current executable SHA256:
`b4abf930eb022dc5061c5a0e3b79693bc1e7e21b5835305c53d95af535459a93`.

Release build and native offline save/reload/preview checks passed. Live editor
and battle confirmation remains pending. Native save and character sidecars
were verified unchanged during installation. Play Empires is still the launcher.
