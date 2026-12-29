# Santa Hats R10 verification

| Item | Result |
| --- | --- |
| Package | [deadlock-santa-hats-r10.vpk](../deadlock-santa-hats-r10.vpk) |
| SHA-256 | `af56d5c6096a0434ca4effae70d84db74c1457ef3ce1cbbf5d6ef2a3436da96d` |
| Size | 278,108,282 bytes |
| Baseline | Merged PR #5 at `19ca9cb` (R9) |
| Coverage | 44 hero models, four other forms and four utility models |
| Attachments | 57 full-detail hats and 35 chess miniatures |
| Status | Offline candidate for Windows testing. [Fit scores and remaining issues](quality.md) |

## Three revised fits

All three reached 9.5 in offline visual review. The [revision check](../tools/motion/README.md#revision-check) found 54 byte-identical resources on the same 57 paths, including Violet, Apollo, Victor, Seven, Sinclair, Graves, Wraith, Rat King and all five shared appearance resources. The three replacement hats keep their triangle order, UVs, weights, pivots, solver settings and visibility masks.

| Fit | Adjustment | Remaining limitation |
| --- | --- | --- |
| Bebop | Shaped the inner bend over the shoulder stud, turned the fall from −87° to −91° and limited travel from 2.32 to 2.16 units for the optional front gun. | The taller arch is firmer than Violet’s. The plate crosses the fixed crown and fur as it retracts. Lining can show in the distant eye opening. |
| Calico | Swept the loose fold away from the shoulder cat and indented the seated fabric near its eye. Both presets cover the bun. Travel stays at 1.80 units. | The cat can still poke an ear through the fixed crown during takeoff and cross the seat in a slide. The separate cat transformation is unchanged. |
| Ivy | Moved the fold forward of both wing spurs. The pom hangs lower at −77°. Travel is 1.70 units, down from 3.20. | The lower profile has less bounce available. Wings can obscure the pom from behind even while the fabric clears them. |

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
- The Python suite passed 62 tests. All 15 Node tests, six synthetic export cases, the smoke test, joint checks, packaged mesh checks and cloth verification passed. See the [reproduction instructions](../tools/README.md).

## Private visual and motion review

The gallery contains 92 attachment views and 16 alternate groups. Each has 24 directions at eye level, 32° above and 28° below, giving 7,776 views per build. Matched comparisons, close-ups, rear perspective, sampled poses and 374 detail-level comparisons supplement the turnarounds. Character geometry is shaded gray in the studio. The camera is a perspective estimate. Game shaders, surface properties and some external morph textures were unavailable. Paige’s additional face group exported no separate mesh.

The [fixed-pose sweep](../tools/motion/README.md) covered 7,040 moving samples plus 2,048 alternate-head samples. No crown crossed itself. The ten fits in the R9 regression set, including all three revised here, cleared 128 deflections each with positive conservative pom gaps. Apollo’s approved longer swing still touches the body in 6 of 128 trials. Seated fabric and contacts with the hat’s own fur are separate from these body checks.

### Animation results

The broad review covered 434 model clips, 479 attachment and clip pairs and 4,871 matched times. Neutral contacts with the moving fold or pom fell from 78 to 55. Including 12 forced directions, affected times fell from 198 to 175. The three changes account for the entire difference. The other 54 full-detail fits matched R9. Thirteen of 57 had neutral contacts and 23 had one including extremes. Another 88 alternate-mask samples had zero neutral and 20 forced contacts. Board and held-piece studies covered 212 and 131 times respectively.

The [animation regression test](../tools/motion/README.md#animation-regressions) reads the VPK independently. It found **zero moving contacts at 2,309 authored key times across 43 clips**. The three revised heroes account for 1,398 keys in 30 clips. All 12 forced swing directions at each of those keys also cleared. These checks overlap the broad sample. They do not cover every clip in that sample.

| Action | Affected keys, R9 → R10 | Moving triangles crossing the body, R9 → R10 | Projected length of visible crown crossings, R9 → R10 |
| --- | ---: | ---: | ---: |
| Bebop cast | 18 / 21 → 0 / 21 | 1,882 → 0 | 1,557.52 → 1,438.80 |
| Calico jump | 7 / 21 → 0 / 21 | 175 → 0 | 295.31 → 245.37 |
| Ivy zipline | 33 / 33 → 0 / 33 | 5,584 → 0 | 1,103.65 → 0 |

The last column includes the stationary velvet. It sums [estimated exposed lengths](../tools/motion/README.md#visible-intersections) over eight views and all neutral keys for that clip. Bebop’s moving share fell from 878.76 to zero, but his fixed share rose from 678.76 to 1,438.80. Combined visible crossings fell by about 8%. The lower cuff is outside this estimate. Calico’s cat touches cloth over the bun even where the moving fold clears. Ivy’s wings can still block the view.

Bebop’s default cast also cleared 140 intermediate times where R9 touched at 123. An earlier R10 trial cleared the default cast but caught the optional front gun at 10 of 641 times under forced swing. The final version clears this separate gun test at all 641 times, each checked at rest and in 48 forced directions. The gun is forced visible for this check. The test makes no assumption about its live visibility.

The wider motion study also uses an enclosing sphere as an early warning. On two cast poses the sphere could not establish clearance for every possible swing direction (Bebop −0.127 units and Calico −0.166). The actual triangle tests found no moving contact in those sampled directions. The result leaves uncertainty between samples.

Dynamo is unchanged. A separate earlier study of 432 keys found the gun crossing the crown at three consecutive stomp keys between 0.53 and 0.60 seconds. The pom stayed clear. The smaller sample in the fit table missed all three.

Some helper poses force body groups into view. Additive recoil and flight blending are approximations. The studio cannot confirm live camera visibility, hero-select states, cloth timing, recovery, transparency or shading. The [Windows check](../README.md#install-on-windows) focuses on Bebop’s shoulder.

## Rollback

Keep the merged R9 VPK outside the loaded folders. Its verified size is 278,108,279 bytes and SHA-256 is `c8bf44b8e4c04a1b32bf304d13c8f5b90e626dba8fafd54f2adc77e1d3510e8c`. Close Deadlock and replace the R10 file in the same slot to revert.
