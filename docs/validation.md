# Santa Hats R13 verification

| Item | Result |
| --- | --- |
| Package | [deadlock-santa-hats-r13.vpk](../deadlock-santa-hats-r13.vpk) |
| SHA-256 | `b2504e80b54128bde42bf5c117c93b8e94ccbb945b1e9e21d4d608a15b6625f4` |
| Size | 279,865,373 bytes |
| Baseline | Merged PR #8 at `a9425d0` (R12) |
| Coverage | 44 hero models, four other forms and four utility models |
| Attachments | 57 full-detail hats and 35 chess miniatures |
| Status | Offline candidate for Windows testing. [Fit scores and remaining issues](quality.md) |

## Two revised hats

Bebop’s fixed fold tapers around the moving shoulder. The top row of that taper leaves room for the stud at full retraction. Calico’s fold changes on the side where the cat emerges. Her bun stays covered in the regular and shadow presets. The refit moved 154 fixed vertices on Bebop and 45 on Calico. Both cuffs stayed in place across all three detail levels.

The [revision check](../tools/motion/README.md#revision-check) found exactly two changed models. The other 50 models, including Violet and Calico’s separate cat form, and all five shared appearance resources match R12 byte for byte. The only differences within the two models are the refitted hat vertices and derived bounds. Their triangle order, UVs, skin weights, moving vertex positions, anchors, physics, visibility groups and original character data are unchanged.

### Cast and jump

The [visibility test](../tools/motion/README.md#visible-intersections) isolates the shoulder assembly in Bebop’s cast and the cat in Calico’s jump. It sums the projected length of their visible crossings with the fixed velvet and fur at 161 evenly spaced times per move. This includes all 21 keys and seven samples between each pair. Eight views surround the posed head. Three face the back. The peak is the largest single-time sum across the chosen views.

| Obstacle | Eight views, R12 → R13 | Rear three | Peak, eight views | Peak, rear three |
| --- | ---: | ---: | ---: | ---: |
| Shoulder | 12,656.22 → 12,253.17 | 3,946.75 → 3,738.99 | 108.86 → 100.81 | 37.84 → 37.76 |
| Cat | 1,881.12 → 1,826.79 | 1,072.97 → 1,057.95 | 59.47 → 58.75 | 23.60 → 23.24 |

The whole shoulder crossing fell **3.2%** and the cat crossing fell **2.9%** on this grid. Looking only at the stud and ears shows where the visible difference comes from.

| Crossing with fixed velvet | Eight views, R12 → R13 | Peak | Samples with a visible crossing |
| --- | ---: | ---: | ---: |
| Shoulder stud | 93.71 → 65.73 | 21.00 → 19.05 | 7 → 6 |
| Both cat ears | 111.72 → 106.81 | 21.96 → 17.16 | 9 → 9 |

**Bebop.** The stud crosses the velvet between keys 11 and 12. The test found no visible crossing at sample 95, about 0.396 seconds, or at any authored key. It still shows briefly around sample 93. In rear views the plate can hide the entire cuff.

**Calico.** From the side, the separate fleck above the ear nearly disappears at sample 4, about 0.017 seconds. The main ear at time zero remains prominent. The rear view can hide it behind the cat. Some instants show more of the cat.

**Between samples.** A second comparison used 32 subdivisions per interval, or 641 poses per move. The total stud crossing fell from 404.57 to 291.79 and the ear total fell from 449.14 to 446.45. The ear peak fell from 29.04 to 27.05. The whole cat’s total fell from 7,508.14 to 7,311.00, but its brief peak rose from 68.02 to 68.77 at roughly 0.005 seconds. Compare totals only within the same sampling grid. The camera, blending and cloth response in the game remain untested.

The whole-body check below includes the contact between the cuff and the head. It sums the 21 authored keys for comparison with earlier releases. The loose fold and pom had zero contacts in both moves at neutral and at each of the twelve tested full swings.

| Move | Seated velvet, R12 → R13 | Cuff, R12 → R13 | Rear velvet | Rear cuff |
| --- | ---: | ---: | ---: | ---: |
| Bebop cast | 1,189.31 → 1,139.99 | 552.04 → 552.04 | 473.20 → 446.96 | 59.22 → 59.22 |
| Calico jump | 174.24 → 166.62 | 655.61 → 655.61 | 91.85 → 89.45 | 73.19 → 73.19 |

### Headwear exceptions

Alternate index streams collapse only reviewed triangles. The original blocks remain intact. Input digests, selections and final streams are checked across detail levels. The [developer guide](development.md) describes how to audit a replacement.

| Wearer | Replaced surfaces and boundaries |
| --- | --- |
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

These account for 39 general streams, 13 on Rem and six on Wraith. Seven has no headwear exception. His socket meets the fur and all original draws remain active. Violet’s covered beret remains intact.

## Other attachments

- Both owls, inflated Viscous, the cat, pigeon and wolf have individual placements. The deployed turret follows the camera flap above the lens. The carried case has a separate cap.
- Rat King has one shoulder mouse and one hat per biting mouse effect. Swarm, generic minions and neutral rats are unchanged.
- Sinclair’s rabbit follows the head between the ears. Other appearances of the same rabbit model can inherit the hat. The Spectral Assistant has an independent moving fold.
- The flying owl, rabbit and 35 chess miniatures follow rigid joints. All 32 board caps and three held caps match their piece’s original joint and weight. No active hat pair crossed above the board at 212 sampled key times across three games. Captured pieces can coincide below the board.

## Package and preservation

- Two fresh builds matched byte for byte. Each used two Modlock pack passes. Source 2 Viewer verified the entry CRCs, read 57 resources and exported all 52 models from the resulting VPK.
- The only non-model resources are the existing hat material and four hat textures. No character texture, game table, particle, script or UI file is supplied. None of the paths overlapped 38 other local packages checked. A skin that overrides the same model can still conflict.
- Original-model comparison retained 2,128 vertex blocks, 1,253 index blocks, 955 mesh metadata blocks, 28 morph blocks and 117 original material slots. Original animation, sequence and animation group blocks survived on all 52 models. Separate rotation, weight, attachment and visibility checks covered 955 meshes and 1,888 draws.
- The Python suite passed 67 tests. All 15 Node tests, six synthetic export cases, the smoke test, joint checks, packaged mesh checks and cloth verification passed. See the [reproduction instructions](../tools/README.md).

## Private visual and motion review

The gallery contains 92 attachment views and 16 alternate groups. Each has 24 directions at eye level, 32° above and 28° below, giving 7,776 views per build. Matched comparisons, close-ups, rear perspective, sampled poses and 374 detail-level comparisons supplement the turnarounds. The two revised fits also have synchronized R12 and R13 views at each of the 161 samples. The animation and detail sheets for unchanged models were retained after verifying the model bytes against R12. Character geometry is shaded gray in the studio. The camera is a perspective estimate. Game shaders, surface properties and some external morph textures were unavailable. Paige’s additional face group exported no separate mesh.

The [fixed-pose sweep](../tools/motion/README.md) covered 7,040 moving samples plus 2,048 alternate-head samples. No crown crossed itself. The 17 regression fits cleared 128 deflections apiece with positive conservative pom clearance. Apollo’s approved longer swing still touches the body in 6 of 128 trials.

### Animation results

- **Bebop and Calico.** The loose folds and poms cleared all 594 authored times for Bebop and 504 for Calico across 20 clips, at neutral and twelve full swings. Calico’s shadow preset also cleared all 161 jump samples. The separate front gun cleared Bebop’s moving fabric at 641 cast times with neutral and 48 forced directions.
- **Repository regression suite.** The selected 56 clips passed at 2,654 neutral key times. Of these, 1,930 also passed at twelve forced directions. The cast and jump each cleared 140 additional intermediate poses. The merged R12 control failed only the new cast and jump limits.
- **Roster sample.** The moving geometry is unchanged. Across 434 model clips, 479 attachment and clip pairs and 4,871 sampled times there were 52 neutral contacts and 170 affected times including forced swings. Another 88 alternate-mask samples had zero neutral and 20 forced contacts. The board and held-piece studies covered 212 and 131 times respectively.

Dynamo is unchanged. A separate earlier study of 432 keys found the gun crossing the crown at three consecutive stomp keys between 0.53 and 0.60 seconds. The pom stayed clear. The smaller sample in the fit table missed all three.

Some helper poses force body groups into view. Additive recoil and flight blending are approximations. The studio cannot confirm live camera visibility, hero-select states, cloth timing, recovery, transparency or shading. The [Windows check](../README.md#install-on-windows) focuses on the cat at takeoff.

## Rollback

Keep [merged R12](https://github.com/ghempy53/Deadlock-Santa-Hat-Mod/blob/a9425d0c765a265ead816d064aa0eca70666a6b6/deadlock-santa-hats-r12.vpk) outside the loaded folders. Its verified size is 279,865,373 bytes and its SHA-256 is `a277a74224d17713f6f382f2840adcd4c90c8796df36a84b62eda8a12867c7ce`. To revert, close Deadlock and replace R13 in the same slot.
