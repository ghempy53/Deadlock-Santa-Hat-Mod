# Santa Hats R8 verification

| Item | Result |
| --- | --- |
| Package | [deadlock-santa-hats-r8.vpk](../deadlock-santa-hats-r8.vpk) |
| SHA-256 | `eb0a7d6cdd5952743b76cb11ccb7d32b80a54e4c43b313718dbf0c00b6007de4` |
| Size | 278,108,280 bytes |
| Baseline | Merged PR #3 at `b9478fb` (R7) |
| Coverage | 44 hero models, four other forms and four utility models |
| Attachments | 57 full-detail hats and 35 chess miniatures |
| Status | Offline candidate for Windows testing. [Fit scores and remaining issues](quality.md) |

## Visible changes

R8 changes 17 models on the same 57 paths. The other 40 resources are byte-identical to R7. They include Violet, all five shared appearance files, Graves, Wraith, Rat King with his shoulder mouse, Apollo, Baba, Billy, Viscous, Victor and Sinclair. The pigeon and biting mouse use separate models.

- Seven’s brim sits higher to clear the metal edge, with the socket still meeting the fur at all four detail levels. The head and electrical deck retain all original draws.
- Drifter and Nurse Harrow fold farther back. Her pom stays visible from behind but disappears head-on. Dynamo’s pom moves to the opposite side so it clears the raised arm and stays visible from the front and rear. A 2.45-unit swing limit clears six sampled contacts seen with his previous 2.90-unit travel on the same new fold.
- Calico’s bun stays covered. The cat clears both slide clips but still crosses the hat during some jumps and casts. Ivy clears jump start but her wings can reach the fold on the zipline. Bebop’s retracting head still meets the hat during a cast.
- Fourteen cuffs turn inward to hide more of the red underside. A steep view through a gap in Bebop’s simplified eye geometry can still reveal the lining. The original eye geometry is intact.
- The perched owl and carried turret have more clearance from their own cuffs. The biting mouse has a more visible rear pom.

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
- The only non-model resources are the existing hat material and four hat textures. No character texture, game table, particle, script or UI file is supplied. None of the paths overlapped 35 other local packages checked. A skin that overrides the same model can still conflict.
- Original-model comparison retained 2,128 vertex blocks, 1,253 index blocks, 955 mesh metadata blocks, 28 morph blocks and 117 original material slots. Original animation, sequence and animation group blocks survived on all 52 models. Separate rotation, weight, attachment and visibility checks covered 955 meshes and 1,888 draws.
- The Python suite passed 60 tests. All 15 Node tests, six synthetic export cases, the smoke test, joint checks, packaged mesh checks and cloth verification passed. See the [reproduction instructions](../tools/README.md).

## Private visual and motion review

The gallery contains 92 attachment views and 16 alternate groups. Each has 24 directions at eye level, 32° above and 28° below, giving 7,776 views per build. Matched comparisons, close-ups, rear perspective, sampled poses and 374 detail-level comparisons supplement the turnarounds. Character geometry is shaded gray in the studio. The camera is a perspective estimate. Game shaders, surface properties and some external morph textures were unavailable. Paige’s additional face group exported no separate mesh.

The [fixed-pose sweep](../tools/motion/README.md) covered 7,040 moving samples plus 2,048 alternate-head samples. No crown crossed itself. At wide deflections the pom touched the body on Apollo (6/128), Baba (13), Billy (9) and Viscous (16). These approved swings remain intact. The 14-view exposure probe also sees Billy’s horns, Viscous’s outline, cuff contact with some hardware and fur, and optional flame hair at the brim.

Separately, offline animation sampling covered 434 distinct model clips, 479 attachment and clip pairs and 4,871 sampled times. The moving fits also used 12 forced swing directions per time. Across the same sampled times, neutral crossings fell from 147 on R7 to 95 on R8. Including forced extremes the counts fell from 515 to 413. Of 57 fits, 18 showed a neutral contact and 29 showed one including extremes. No fit increased either count in this sample. A further 88 samples covered alternate masks.

The [animation regression test](../tools/motion/README.md#animation-regressions) replays nine selected clips at every exported key time. These were chosen because R7 showed problems. R7 had 311 contact times out of 618. R8 had zero. This narrower result covers only the moving part at neutral swing. It overlaps the broader sample and should be read separately.

A separate check at all 432 exported key times for Dynamo found the gun crossing the crown at three consecutive stomp keys between 0.53 and 0.60 seconds. Both versions had three full-crown contacts. Two reached the moving fold in R7 and three in R8. The gun obscures much of this overlap. The pom stayed clear. None of these keys appeared in the smaller sample used in the fit table.

A collision can occur inside the rim or on a helper the game hides. Perched owl and carried turret tests sometimes force these meshes on. Additive recoil and flight blending are approximations. Live camera visibility, hero-select states, cloth timing, recovery, transparency and shading remain unverified. The first [Windows check](../README.md#install-on-windows) focuses on Dynamo.

## Rollback

Keep the merged R7 package outside loaded folders. Its size is 278,108,288 bytes and SHA-256 is `0ed289fb86a39b3dca384eb58a34af85709e91c6fa0b788107a0053b4d28f933`. Close Deadlock and swap the packages to roll back. Load only one Santa Hats version.
