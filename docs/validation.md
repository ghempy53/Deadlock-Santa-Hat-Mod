# Santa Hats R14 verification

| Item | Result |
| --- | --- |
| Package | [deadlock-santa-hats-r14.vpk](../deadlock-santa-hats-r14.vpk) |
| SHA-256 | `45febb8abc5e1d421814629a84365298aea4a27c80b70d7c74f17af4ac205951` |
| Size | 282,245,716 bytes |
| Baseline | Merged PR #9 at `568e5b7` (R13) |
| Coverage | 44 hero models, four other forms and four utility models |
| Attachments | 57 full-detail hats and 35 chess miniatures |
| Status | Offline candidate for Windows testing. [Fit scores and remaining issues](quality.md) |

## Six revised hats

The [revision check](../tools/motion/README.md#revision-check) compared all 57 resource payloads with R13. Only these six hero models changed. The other 46 models, including Violet and Calico’s separate cat form, and all five shared material and texture resources matched byte for byte.

| Hero | Change measured on the packaged mesh |
| --- | --- |
| Bebop | The red crest above the highest fur fell from 10.640 to 8.274 model units (22.2%). The pom sits 3 units lower. Its travel limit fell from 2.16 to 1 to keep the tip away from the shoulder and gun. |
| Calico | The same crest measurement fell from 8.689 to 7.176 (17.4%). The pom sits 0.4 units lower and keeps 1.8 units of travel. Both shorter hats retain every vertex of the R13 cuff. |
| Graves | The rear edge reaches 1.56 units farther back over the hair. Both heads retain the previous bun masks. |
| Lady Geist | The green comb is hidden. The cuff follows the swept hair without the old notch. The tip now hangs to the side and clears the shawl during the tested recovery. |
| Celeste | The rear cuff drops 3.83 units near the centerline. The front arches around the horn. A 1.45-unit travel limit and a closer tip clear the raised arm in the zipline test. |
| Paige | The rear cuff drops 3.98 units near the centerline. The band sits over the remaining hair and clears the glasses. |

### Cast and jump

The [visibility test](../tools/motion/README.md#visible-intersections) sums visible intersection lengths for the shoulder or cat against the fixed red fabric and fur. The same 161 poses and eight cameras were used for each version. A smaller total means less exposed crossing in these views. It cannot establish what will be visible from a live camera.

| Obstacle | Eight views, R13 → R14 | Rear three | Peak, eight views | Peak, rear three |
| --- | ---: | ---: | ---: | ---: |
| Shoulder | 12,253.17 → 12,050.22 | 3,738.99 → 3,727.64 | 100.81 → 100.81 | 37.76 → 37.76 |
| Cat | 1,826.79 → 1,752.35 | 1,057.95 → 997.62 | 58.75 → 58.35 | 23.24 → 22.28 |

| Crossing with fixed velvet | Eight views, R13 → R14 | Peak | Affected poses |
| --- | ---: | ---: | ---: |
| Shoulder stud | 65.73 → 51.87 | 19.05 → 15.68 | 6 → 6 |
| Both cat ears | 106.81 → 98.00 | 17.16 → 17.49 | 9 → 9 |

The stud still crosses between cast keys 11 and 12. It clears all 21 authored keys. The cat’s ear still shows at takeoff. Total ear exposure fell, but its brief peak rose. A denser check with 641 poses per move found the same tradeoff. The ear total fell from 446.45 to 411.40 while the peak rose from 27.05 to 28.43. Stud exposure fell from 291.79 to 235.70. Compare totals only within the same grid.

The original whole-body test includes deliberate contact with the head. Both loose ends cleared the cast and jump at neutral and all twelve tested swings.

| Move | Seated velvet, R13 → R14 | Cuff | Rear velvet | Rear cuff |
| --- | ---: | ---: | ---: | ---: |
| Bebop cast | 1,139.99 → 1,115.80 | 552.04 → 552.04 | 446.96 → 446.18 | 59.22 → 59.22 |
| Calico jump | 166.62 → 155.53 | 655.61 → 655.61 | 89.45 → 81.49 | 73.19 → 73.19 |

### Headwear exceptions

Alternate index streams collapse only reviewed triangles. The original blocks remain intact. Input digests, selections and final streams are checked across detail levels. The [developer guide](development.md) describes how to audit a replacement.

| Wearer | Replaced surfaces and boundaries |
| --- | --- |
| Lady Geist | Only the nine connected pieces of the green comb on the clothes draw. All three levels keep the hair, face, shawl and earrings. |
| Celeste | Rear ponytail, four ornaments and the bow with trailing ribbons across four levels. Top hair, horn, star clips, earrings and jacket stay intact. |
| Paige | Twenty rear locks and three tie pieces across four levels. The scalp, front curls, glasses, lenses, eyes and face remain. |
| Wraith | PR #2 fedora, feather and hat cards. Coat and hand cards remain intact. |
| Graves | Only disconnected buns and wisps in the hair draw. Scalp, long locks, fringe, face and both preset heads remain. The four masks cover 2,158, 1,290, 425 and 243 triangles. |
| Rat King | Five detached metal crown points in the gear draw. The four masks cover 2,220, 1,968, 1,358 and 427 triangles. The base, ears and other equipment remain. |
| Holliday | Cowboy hat and brim. Both earrings and hair remain. |
| The Doorman | Uniform cap with its own strap and buttons. Curls and both heads remain. |
| Drifter | Cap, visor and cap fasteners above the mantle. |
| Mo | Dedicated flat cap on the joint model. Krill retains his separate fit. |
| Ivy | Beret. Ears, horns and wings remain. |
| Infernus | Original hat draw. The alternate flame hair remains visible. |
| Rem | Seasonal hat and both nightcap variants, including sleeping and menu groups. |
| Sinclair | Disconnected top hat only. Four levels retain the porcelain head, including vertices above the hat threshold. Its face needs the game material to display correctly. |
| Warden | Helmet shell. The chin strap remains. |

These account for 39 general streams, 19 new hair and accessory streams, 13 on Rem and six on Wraith. Seven has no headwear exception. His socket meets the fur and all original draws remain active. Violet’s covered beret remains intact.

## Other attachments

- Both owls, inflated Viscous, the cat, pigeon and wolf have individual placements. The deployed turret follows the camera flap above the lens. The carried case has a separate cap.
- Rat King has one shoulder mouse and one hat per biting mouse effect. Swarm, generic minions and neutral rats are unchanged.
- Sinclair’s rabbit follows the head between the ears. Other appearances of the same rabbit model can inherit the hat. The Spectral Assistant has an independent moving fold.
- The flying owl, rabbit and 35 chess miniatures follow rigid joints. All 32 board caps and three held caps match their piece’s original joint and weight. No active hat pair crossed above the board at 212 sampled key times across three games. Captured pieces can coincide below the board.

## Package and preservation

- Two fresh builds matched byte for byte. Each used two Modlock pack passes. Source 2 Viewer verified the entry CRCs, read 57 resources and exported all 52 models from the resulting VPK.
- The only non-model resources are the existing hat material and four hat textures. No character texture, game table, particle, script or UI file is supplied. None of the paths overlapped 40 other local packages checked. A skin that overrides the same model can still conflict.
- Original-model comparison retained 2,128 vertex blocks, 1,253 index blocks, 955 mesh metadata blocks, 28 morph blocks and 117 original material slots. Original animation, sequence and animation group blocks survived on all 52 models. Separate rotation, weight, attachment and visibility checks covered 955 meshes and 1,888 draws.
- The Python suite passed 70 tests. All 15 Node tests, six synthetic export cases, the smoke test, joint checks, packaged mesh checks and cloth verification passed. See the [reproduction instructions](../tools/README.md).

## Private visual and motion review

The private gallery covers 92 attachments and 16 alternate groups. Each has 24 directions at three elevations, giving 7,776 views per build. The review also includes 374 detail-level comparisons. Sheets for unchanged geometry were retained after checking the packed bytes. Bebop and Calico have synchronized R13 and R14 animation views. The six revised fits and their two alternate looks passed 14-angle depth checks at 25 detail-level views. Across 74 active mask and detail combinations the only exposed contacts were at the seating seam. Six Calico states with the hat disabled stayed disabled.

The [fixed-pose sweep](../tools/motion/README.md) covered 7,040 moving samples and 2,048 alternate-head samples. No crown crossed itself. All 18 regression fits cleared 128 deflections apiece with positive conservative pom clearance. Apollo’s unchanged longer swing still touches the body in 6 of 128 trials.

### Animation results

- **Cast and jump.** The loose folds and poms cleared 594 authored times for Bebop and 504 for Calico across 20 clips at neutral and twelve full swings. Calico’s shadow preset cleared 161 jump samples. The optional front gun cleared the moving fabric at 641 cast times with neutral and 48 forced directions.
- **Regression suite.** All 57 selected clips passed at 2,670 neutral key times. Of these, 2,049 also passed at twelve forced directions. The cast and jump each cleared 140 additional poses and Lady Geist’s slide recovery cleared 105.
- **Hair and accessories.** The four other fits cleared 279 sampled times in 26 clips. Earlier trials hit Celeste’s raised jacket and Lady Geist’s shawl. After adjusting the tips, the final package cleared 409 zipline poses and 61 slide recovery poses at neutral and 48 forced directions. Celeste’s conservative sphere bound still overlaps by 0.151 units in the zipline clip, so contact between samples remains possible.
- **Roster sample.** Across 4,871 sampled times, 51 had neutral contact and 158 had contact including forced swings. These counts include unchanged fits and differ from the targeted regression suite. The board and held-piece studies cover 212 and 131 times respectively.

Dynamo is unchanged. An earlier study found the gun crossing the crown at three consecutive stomp keys between 0.53 and 0.60 seconds. The pom stayed clear.

The studio uses gray character geometry. Game shaders, live animation blending, some morph textures, camera framing and cloth recovery need Windows testing. Paige’s additional face group exported no separate mesh. The [Windows check](../README.md#install-on-windows) focuses on Calico at takeoff.

## Rollback

Keep [merged R13](https://github.com/ghempy53/Deadlock-Santa-Hat-Mod/blob/568e5b7ebc936d1abc1c853f17ccf0c571c4d180/deadlock-santa-hats-r13.vpk) outside the loaded folders. Its verified size is 279,865,373 bytes and its SHA-256 is `b2504e80b54128bde42bf5c117c93b8e94ccbb945b1e9e21d4d608a15b6625f4`. To revert, close Deadlock and replace R14 in the same slot.
