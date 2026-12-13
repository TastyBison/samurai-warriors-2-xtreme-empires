# Samurai Warriors 2 Xtreme Empires

Source and development tools for an Empires recompilation with the six Xtreme
Legends characters: Toshiie, Motochika, Gracia, Yoshimoto, Kojirō and Katsuie.

The current XL release is the common baseline. SW4 character imports and planned
gameplay changes are separate development tracks. Players should be able to use
the character additions with the original gameplay rules.

## Development tracks

| Branch | Purpose |
| --- | --- |
| `main` | Shared XL baseline and fixes |
| `feature/sw4-characters` | Bring SW4 imports forward onto the current XL baseline |
| `feature/optional-gameplay` | Optional balance and quality-of-life changes |

Merge shared fixes into both tracks regularly. Merge feature work back into
`main` behind explicit options. Balance changes must remain disabled in the
standard profile. A combined profile can enable both features later.

See [the development policy](docs/DEVELOPMENT.md) and
[current release status](docs/RELEASE-STATUS.md).

## Repository contents

- `empires-rex10/src`: current XL runtime hooks and supporting source.
- `empires-rex10/docs`: technical findings and requested gameplay changes.
- `empires-sw4-ujiyasu/src`: preserved earlier SW4 experiment. It predates recent
  XL campaign fixes; it is a porting reference, not the source of the XL release.
- `tools/offline-xex`: authored asset conversion, analysis and regression tools.
- `tools/sw4-recon`: preserved SW4 analysis and conversion scripts.
- `tools/*.cmd`: local build and offline-check helpers.

Game files, donor assets, generated native recompilation output, executables,
SDK binaries, saves, screenshots and audio exports are excluded. This repository
is source-only and is not a ready-to-play download.

## Local build

The existing Windows workflow uses Visual Studio 2022 build tools, LLVM 20.1.8,
CMake/Ninja and the locally prepared ReXGlue 0.10 SDK. These dependencies are not
vendored here. Existing helpers expect LLVM at `tools/llvm-20.1.8` and the SDK at
`tools/sdk-0.10.0-local`.

1. Provide your own Empires game data in `game_files`, including `default.xex`.
2. Prepare the matching SDK and toolchain locally.
3. Run `tools/build_empires_rex10.cmd` to generate native sources, configure and
   build the XL executable.
4. Prepare imported assets locally from the donor games you own. See the import
   notes and preparation scripts; generated mod packages are not in this repo.

Some analysis and test helpers still reference the original local workspace or
donor installations. A portable fresh-clone build and asset preparation workflow
has not yet been verified. The existing playable installation is separate and
is not modified by creating this repository.

No game is launched by repository setup. Offline test helpers require their
documented local inputs. See [third-party provenance](THIRD-PARTY-NOTICE.md).
