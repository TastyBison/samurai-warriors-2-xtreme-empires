# SW4 DX content into SW2 Xtreme Empires: feasibility assessment

Inspected 2026-11-26. Source: `D:/SteamLibrary/steamapps/common/SAMURAI WARRIORS 4 DX`. Steam app2719200. Read-only source inspection. No game launched, no installed game assets modified, no importer or playable SW4 character implemented.

## Verified local evidence

Universal Modder0.2.0 scanner: native unmanaged x64 executable; no known generic engine signature, installed loader, mod folder or anti-cheat files detected. This is a file scan, not proof about every runtime feature. Its local knowledge-base search for Samurai Warriors returned no notes.

Seven Data archives use little-endian header0x00102A49, entry count, alignment2048 and reserved word. Embedded index entries sampled as uint64 sector,uint32 stored length,uint32 unpacked length. Entry positions and lengths were checked against archive size in the prefix survey. Compressed samples expose a total-size word, a compressed-block length and zlib data. Only the first compression block was decoded: this is NOT a complete extraction or verified full archive writer.

Archive counts: 1ST8018, 1ST_LANG_ENG1626, 1ST_LANG_JP1626, 2ND348, A68, B6757, C1178. Prefix survey saved in archive-prefix-survey.json. Signature counts describe entries whose sampled prefixes contain magic values, not total model/animation counts.

Actual sample signatures:
- SW4 G1M model magic `_M1G`, version bytes `7300` (little-endian representation of0037), also an older0036 sample. Geometry chunk `GM1G` version0044, platform DX11; skeleton `SM1G` version0032. A skeleton-bearing sample has118 in its skeleton count field; its first G1M is largely a skeleton stub, so it is not established to be a complete renderable character model.
- SW4 textures `GT1G`, version0060.
- SW4 animations `_A1G`, version0042. LINKDATA_B entry78 is itself an84-entry embedded archive, and the first three children have G1A magic. Character identity and gameplay meaning of those clips remain unverified. Facial/weapon-only clips must not be mistaken for a full moveset.
- Empires and XL reference Yukimura model files are byte-format-compatible G1M0030 with G1MG0030, G1MS0030, G1MM0020, COLL0012 and NUNO0021. Their action archives contain big-endian G1A0040 clips.

This explains why XL->Empires was relatively tractable and SW4->Empires is a new conversion task. It needs more than swapping byte order or version numbers.

## Assessment

| Work | Assessment | What still needs proving |
|---|---|---|
| Locate/read source archives | Low-to-moderate; first-block reads proven | Complete bounded block decompression and nested archive catalog |
| Portraits/textures | Probably easiest content slice | Decode texture formats, resize and encode host layout |
| Body/weapon models | Substantial conversion | Vertex formats, skin weights, bone palette, bind transforms, materials and cloth |
| Animation clips | Substantial conversion | G1A0042 decoding, retargeting or donor skeleton support, root motion and frame units |
| Full functional moveset | Hardest | State transitions, hit timing/volumes, damage events, projectiles, sound, grabs and specials |
| Extra roster entries | Separate host-engine task | Extend all identity-indexed tables and save/UI code consistently |

The PC recomp gives us editable host-side hooks and private data tables. It does not make the older game's asset readers automatically understand SW4 formats. Two plausible routes: convert donor assets to host formats, or add donor-format readers feeding host render/animation structures. Choose after one model and idle clip are decoded. Prefer the smallest host-facing representation; avoid replacing the whole runtime.

## Hyper attacks / standalone charge input

The official SW4 DX control sheet distinguishes a standalone Hyper attack chain from normal attacks followed by Power attacks. For an Empires adaptation, keeping the normal-X chain and its charge-Y branches is feasible as a design, but the state/event conversion is unimplemented.

User proposal: map standalone Y (C1) to the fourth charge-combo attack (commonly XXXY/C4). This is a reasonable prototype mapping, not an established automatic transplant. The chosen segment must have an appropriate entry pose, hit windows, movement and recovery when entered directly from idle. Copying an entire C4 may duplicate XXXY and may depend on earlier combo state.

Alternative: select one short Hyper segment or finisher per character and remove its chain continuation, retaining it as standalone C1. This preserves an extra distinct move but requires deciding damage, guard behaviour, travel and recovery. Do not commit the same solution for every character before reviewing their donor attacks. Record precise inputs rather than ambiguous 'fourth triangle' terminology.

## First implementation slice, if requested later

1. Build a reproducible read-only catalog and identify one named donor body, matching skeleton, weapon and idle clip.
2. Show that body and weapon in a separate Empires test build; verify bind pose, skinning and host officers unchanged.
3. Import idle/walk and one normal hit, with explicit collision damage and correct recovery.
4. Implement one charge branch and a standalone C1 choice; verify actual hits, root motion, camera-facing and repeated mission loading.
5. Only then expand the moveset, effects, audio, portraits and weapon tiers. Independent roster expansion stays separate from asset conversion.

Source-to-host contract: Empires owns input, actor positions, collision/damage, AI and saves. Donor supplies decoded meshes, textures and animation channels. Converter must explicitly map axes/scale, bone IDs and bind pose, root-motion ownership, frame time, attack events and resource IDs. Imported assets use private entries; do not globally replace a shared spear or model asset. Private local conversion reads the user's own install. A distributable package should contain conversion code and mappings rather than bundled game assets.

## Tools and primary sources

- Universal Modder game-recon, reverse-engineering and mashup-mods workflows used locally; no SW4 knowledge-base entry found.
- Project-G1M is a Noesis G1M plugin: https://github.com/Joschuka/Project-G1M . Its SW4-II animation issue47 reports a version-specific animation crash; this is a caution about that tool/version, NOT proof SW4 DX itself is broken: https://github.com/Joschuka/Project-G1M/issues/47 . No tool binary installed or executed.
- Cethleann documents its KTGL data research purpose: https://github.com/neptuwunium/Cethleann . Its support for these exact DX archives was not verified by running it.
- GokonSoftworks official supported-games list currently omits SW4 DX: https://github.com/PythWare/GokonSoftworks . Do not describe it as a verified direct converter.
- Official Hyper/Power controls: https://www.koeitecmoamerica.com/manual/sw4dx/en/sw4dx_operation_e.pdf .

No time estimate is claimed before one named model plus matching animation has been converted successfully. Feasibility is promising; a working import is unproven.
