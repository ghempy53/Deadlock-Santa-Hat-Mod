# Santa Hats R9 verification

| Item | Result |
| --- | --- |
| Package | [deadlock-santa-hats-r9.vpk](../deadlock-santa-hats-r9.vpk) |
| SHA-256 | `c8bf44b8e4c04a1b32bf304d13c8f5b90e626dba8fafd54f2adc77e1d3510e8c` |
| Size | 278,108,279 bytes |
| Baseline | Merged PR #4 at `106c34a` (R8) |
| Coverage | 44 hero models, four other forms and four utility models |
| Attachments | 57 full-detail hats and 35 chess miniatures |
| Status | Offline candidate for Windows testing. [Fit scores and remaining issues](quality.md) |

## Ten revised fits

Seven of the ten now meet the visual target in offline review, bringing the total to **89 of 92**. The [revision check](../tools/motion/README.md#revision-check) found 47 byte-identical resources on the same 57 paths, including Violet, Apollo, Victor, Seven, Sinclair, Graves, Wraith and all five shared appearance resources. In the ten changed models, Mo, inflated Viscous, Grey Talon, McGinnis and Rat King kept their own hat draws, visibility and motion settings.

| Fit | Adjustment | Remaining limitation |
| --- | --- | --- |
| Baba | Lined the brow and lifted the side fold. Travel reduced from 3.78 to 3.60 units. | Three forced collar contacts in 67 sampled poses. The distant hood still touches the cuff. |
| Billy | Turned the pom behind the horn and tucked the inner fur over the exposed underside. Kept the 2.91-unit swing. | Horns and spikes intentionally remain visible and obscure much of the front. |
| Viscous | Widened the normal cuff by about 6% and raised it 0.58 units to contain the outline. Kept four units of travel. | The translucent surface needs the game renderer. |
| Krill | Switched sides and shaped the crown around Mo’s neck chain. | Mo still blocks some rear angles. |
| Perched owl | Switched the fold to improve the rear view during guided fire. | Wings and equipment can obscure it. Forcing the owl into unrelated animations still causes intersections. |
| Carried turret | Extended and lifted the pom off the housing. | The case crosses the body when forced visible during crouched healing. |
| Shoulder mouse | Shifted the rear fall four degrees and lifted the tip clear of the cuff. | Most of the mouse disappears into the body in the tunnel animation. A small tuft can still show. |
| Bebop | Raised the pom beyond the shoulder plate. Travel reduced from 2.45 to 2.32 units. | The plate still passes through the crown during retraction. |
| Calico | Lifted the pom to clear the casting hand. Both head presets retain bun coverage. | The cat passes across the crown during jump start. |
| Ivy | Shaped the fold for slide recovery and kept 94% of the original crown height. | The wings still pierce the crown on the zipline. A much flatter trial cleared the wings but lost the folded silhouette. |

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
- The only non-model resources are the existing hat material and four hat textures. No character texture, game table, particle, script or UI file is supplied. None of the paths overlapped 36 other local packages checked. A skin that overrides the same model can still conflict.
- Original-model comparison retained 2,128 vertex blocks, 1,253 index blocks, 955 mesh metadata blocks, 28 morph blocks and 117 original material slots. Original animation, sequence and animation group blocks survived on all 52 models. Separate rotation, weight, attachment and visibility checks covered 955 meshes and 1,888 draws.
- The Python suite passed 60 tests. All 15 Node tests, six synthetic export cases, the smoke test, joint checks, packaged mesh checks and cloth verification passed. See the [reproduction instructions](../tools/README.md).

## Private visual and motion review

The gallery contains 92 attachment views and 16 alternate groups. Each has 24 directions at eye level, 32° above and 28° below, giving 7,776 views per build. Matched comparisons, close-ups, rear perspective, sampled poses and 374 detail-level comparisons supplement the turnarounds. Character geometry is shaded gray in the studio. The camera is a perspective estimate. Game shaders, surface properties and some external morph textures were unavailable. Paige’s additional face group exported no separate mesh.

The [fixed-pose sweep](../tools/motion/README.md) covered 7,040 moving samples plus 2,048 alternate-head samples. No crown crossed itself. All ten revised fits passed 128 deflections each with a positive conservative pom gap. R8 failed the same test on Baba, Billy, Viscous and the shoulder mouse. Apollo’s approved longer swing still touches the body in 6 of 128 trials. Seated fabric, horn and cuff contacts are measured separately.

Billy’s red underside stayed hidden in 384 low-angle views across four detail levels. On the shoulder mouse, the pom touched its own cuff in six of 128 R8 swings per detail level and zero on R9. The tunnel animation still had contact at eight of 77 keys. Fewer pom triangles crossed the body, but more of the fold touched it. Combined neutral triangle counts rose from 1,909 to 1,923. A red sliver remains visible behind the armor in close-up.

### Animation results

Across 434 distinct model clips, 479 attachment and clip pairs and 4,871 matched samples, neutral contacts fell from 95 to 78. Including 12 forced directions on moving hats, the count fell from 413 to 198. Of 57 full-size fits, 16 had a neutral contact and 26 had one including extremes. No fit increased its number of affected samples. Another 88 alternate-mask samples had zero neutral and 20 forced contacts. The board check covered 212 times, with a separate 131-time check for held pieces.

The [animation regression test](../tools/motion/README.md#animation-regressions) independently reads the package at **1,118 key times across 21 clips**. This includes the original 618 clear times. R8 had 186 moving contacts, including 131 pom contacts. R9 had 58 moving contacts, none on the pom. The following table shows the seven cases that changed. These keys overlap the broader sample and should be read separately.

| Clip | Affected keys in R8 | Affected keys in R9 | Intersecting moving triangles summed across keys |
| --- | ---: | ---: | ---: |
| Baba idle | 121 / 121 | 0 / 121 | 13,430 → 0 |
| Krill sand throw | 4 / 19 | 0 / 19 | 850 → 0 |
| Calico cast | 1 / 26 | 0 / 26 | 18 → 0 |
| Ivy slide recovery | 2 / 21 | 0 / 21 | 74 → 0 |
| Bebop cast | 18 / 21 | 18 / 21 | 3,171 → 1,882 |
| Calico jump | 7 / 21 | 7 / 21 | 184 → 175 |
| Ivy zipline | 33 / 33 | 33 / 33 | 9,676 → 5,584 |

Dynamo is unchanged. The separate R8 study of 432 keys found the gun crossing the crown at three consecutive stomp keys between 0.53 and 0.60 seconds. The pom stayed clear. None of these keys appeared in the smaller sample used in the fit table.

Overlaps can be hidden inside the brim or on helpers the game hides. Additive recoil and flight blending are approximations. Rear views are studio estimates. Live camera visibility, hero-select states, cloth timing, recovery, transparency and shading remain unverified. The [Windows check](../README.md#install-on-windows) focuses on Baba’s collar.

## Rollback

Keep the merged R8 VPK outside loaded folders. Its size is 278,108,280 bytes and SHA-256 is `eb0a7d6cdd5952743b76cb11ccb7d32b80a54e4c43b313718dbf0c00b6007de4`. Close Deadlock and replace the R9 file in the same slot to revert.
