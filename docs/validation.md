# Santa Hats R7 verification

| Item | Result |
| --- | --- |
| Package | [deadlock-santa-hats-r7.vpk](../deadlock-santa-hats-r7.vpk) |
| SHA-256 | `0ed289fb86a39b3dca384eb58a34af85709e91c6fa0b788107a0053b4d28f933` |
| Size | 278,108,288 bytes |
| Baseline | Merged PR #2 at `a3eb4c4` |
| Coverage | 44 hero models, four other forms and four utility models |
| Attachments | 57 full-detail hats and 35 chess miniatures |
| Status | Offline candidate for Windows testing. [Fit scores and remaining issues](quality.md) |

## Visible changes

The same 57 paths are overridden. Of those, 25 models changed and 32 resources stayed byte-identical. Violet’s model, her motion and all five shared appearance files match the merged package. Graves, Wraith, Rat King, Seven, Apollo, Baba, Billy, Viscous and Victor also retain their original hero model bytes from that build.

The main changes are headwear replacement, fuller fur along the inside of the brim, shaping around Calico’s bun, deeper rear coverage for Mirage, and clearance for the moving end on Silver’s wolf, Danny, Mo and Rem. The knight caps on B1, G1, B8, G8 and the held piece now cover the ears without an exposed crossing.

### Headwear exceptions

Alternate index streams collapse only reviewed triangles. The original blocks remain intact. Input digests, selections and final streams are checked across detail levels. The [developer guide](development.md) describes how to audit a replacement.

| Wearer | Replaced surfaces and boundaries |
| --- | --- |
| Wraith | PR #2 fedora, feather and hat cards. Coat and hand cards remain intact. |
| Holliday | Cowboy hat and brim. Both earrings and hair remain. |
| The Doorman | Uniform cap with its own strap and buttons. Curls and both heads remain. |
| Drifter | Cap, visor and cap fasteners above the mantle. |
| Mo | Dedicated flat cap on the joint model. Krill retains his separate fit. |
| Ivy | Beret. Ears, horns and wings remain. |
| Infernus | Original hat draw. The alternate flame hair remains visible. |
| Rem | Seasonal hat and both nightcap variants, including sleeping and menu groups. |
| Sinclair | Disconnected top hat only. Four levels retain the porcelain head, including vertices above the hat threshold. Its face needs the game material to display correctly. |
| Warden | Helmet shell. The chin strap remains. |

These account for 31 general streams, 13 on Rem and six on Wraith. Seven has no headwear exception. His socket meets the fur and all original draws remain active. Integrated shapes on locked fits, such as Violet’s covered beret and Rat King’s concealed crown, remain underneath.

## Other attachments

- Both owls, inflated Viscous, the cat, pigeon and wolf have individual placements. The deployed turret follows the camera flap above the lens. The carried case has a separate cap.
- Rat King has one shoulder mouse and one hat per biting mouse effect. Swarm, generic minions and neutral rats are unchanged.
- Sinclair’s rabbit follows the head between the ears. Other appearances of the same rabbit model can inherit the hat. The Spectral Assistant has an independent moving fold.
- The flying owl, rabbit and 35 chess miniatures follow rigid joints. All 32 board caps and three held caps match their piece’s original joint and weight. No active hat pair crossed above the board at 212 sampled key times across three games. Captured pieces can coincide below the board.

## Package and preservation

- Two fresh builds matched byte for byte. Each used two Modlock pack passes. Source 2 Viewer verified the entry CRCs, read 57 resources and exported all 52 models from the resulting VPK.
- The only non-model resources are the existing hat material and four hat textures. No character texture, game table, particle, script or UI file is supplied. None of the paths overlapped 34 other local packages checked. A skin that overrides the same model can still conflict.
- Original-model comparison retained 2,128 vertex blocks, 1,253 index blocks, 955 mesh metadata blocks, 28 morph blocks and 117 original material slots. Original animation, sequence and animation group blocks survived on all 52 models. Separate rotation, weight, attachment and visibility checks covered 955 meshes and 1,888 draws.
- The Python suite passed 59 tests. All 15 Node tests, six synthetic export cases, the smoke test, joint checks, packaged mesh checks and cloth verification passed. See the [reproduction instructions](../tools/README.md).

## Private visual and motion review

The gallery contains 92 attachment views and 16 alternate groups. Each has 24 directions at eye level, 32° above and 28° below, giving 7,776 views per build. Matched comparisons, close-ups, rear perspective, sampled poses and 374 detail-level comparisons supplement the turnarounds. Character geometry is shaded gray in the studio. The camera is a perspective estimate. Game shaders, surface properties and some external morph textures were unavailable. Paige’s additional face group exported no separate mesh.

The [fixed-pose sweep](../tools/motion/README.md) covered 7,040 moving samples plus 2,048 alternate-head samples. No crown crossed itself. At wide deflections the pom touched the body on Apollo (6/128), Baba (13), Billy (9) and Viscous (16). These approved swings remain intact. The 14-view exposure probe also sees Billy’s horns, Viscous’s outline, cuff contact with some hardware and fur, and optional flame hair at the brim.

Separately, offline animation sampling covered 434 distinct model clips, 479 attachment and clip pairs and 4,871 sampled times. The moving fits also used 12 forced swing directions per time. Neutral crossing counts fell from 250 to 147 across all samples. Including the extremes they fell from 687 to 515. Of 57 fits, 22 showed a neutral contact and 33 showed one including extremes. A further 88 samples covered alternate masks. Dense checks found no tether contact on Danny and two light skating contacts on Kelvin despite his clear sparse sample.

A collision can occur inside the rim or on a helper the game hides. Perched owl and carried turret tests sometimes force these meshes on. Additive recoil and flight blending are approximations. Live camera visibility, hero-select states, cloth timing, recovery, transparency and shading remain unverified. The first [Windows check](../README.md#install-on-windows) focuses on Sinclair.

## Rollback

Keep the merged v6 package outside loaded folders. Its size is 272,273,091 bytes and SHA-256 is `fc8ee5046f595bf85f845bd5887716aff4b738857bcaa2b57a27d8573a8e49ad`. Close Deadlock and swap the packages to roll back. Load only one Santa Hats version.
