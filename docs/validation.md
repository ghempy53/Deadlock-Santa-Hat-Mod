# Santa Hats R12 verification

| Item | Result |
| --- | --- |
| Package | [deadlock-santa-hats-r12.vpk](../deadlock-santa-hats-r12.vpk) |
| SHA-256 | `a277a74224d17713f6f382f2840adcd4c90c8796df36a84b62eda8a12867c7ce` |
| Size | 279,865,373 bytes |
| Baseline | Merged PR #7 at `367a4bd` (R11) |
| Coverage | 44 hero models, four other forms and four utility models |
| Attachments | 57 full-detail hats and 35 chess miniatures |
| Status | Offline candidate for Windows testing. [Fit scores and remaining issues](quality.md) |

## Two revised hats

Bebop’s lower velvet sits higher and the cuff tapers around the dome. A small drop in the lining covers the front seam on the third detail level. Calico’s cuff follows the side of her hair more closely and the lower fold gives the cat more room to rise. The bun stays covered in both her regular and shadow appearances.

The [revision check](../tools/motion/README.md#revision-check) found exactly two changed models. The other 50 models, including Violet and Calico’s separate cat form, and all five shared appearance resources match R11 byte for byte. The only differences within the two models are the refitted hat vertices and derived bounds. Their triangle order, UVs, skin weights, moving vertex positions, anchors, physics, visibility groups and original character data are unchanged.

### Cast and jump

The [visibility test](../tools/motion/README.md#visible-intersections) isolates the shoulder assembly in Bebop’s cast and the cat in Calico’s jump. It sums the projected length of their visible crossings with the fixed velvet and fur at 161 evenly spaced times per move. This includes all 21 keys and seven samples between each pair. Eight views surround the posed head. Three face the back. The peak is the largest single-time sum across the chosen views.

| Obstacle | Eight views, R11 → R12 | Rear three | Peak, eight views | Peak, rear three |
| --- | ---: | ---: | ---: | ---: |
| Shoulder | 14,767.07 → 12,656.22 | 4,584.65 → 3,946.75 | 122.41 → 108.86 | 40.65 → 37.84 |
| Cat | 2,221.14 → 1,881.12 | 1,304.81 → 1,072.97 | 65.81 → 59.47 | 25.76 → 23.60 |

Bebop’s shoulder crossing fell **14.3%** across the cast. The eight-view sum dropped at all 161 sampled times. The plate can still hide much of the brim. The stud still crosses the fixed velvet between keys 11 and 12, around 0.39 seconds. Calico’s cat crossing fell **15.3%** across the jump. Its ears still break through the velvet at takeoff. Some individual views or instants show more of the stud or ear. These figures describe the sampled geometry. Live camera framing, clip blending and cloth response can change the result.

The whole-body check below includes the contact between the cuff and the head. It sums just the 21 authored keys so it can be compared with earlier releases. The loose fold and pom had zero contacts in both moves at neutral and at each of the twelve tested full swings.

| Move | Seated velvet, R11 → R12 | Cuff, R11 → R12 | Rear velvet | Rear cuff |
| --- | ---: | ---: | ---: | ---: |
| Bebop cast | 1,346.58 → 1,189.31 | 714.25 → 552.04 | 517.47 → 473.20 | 126.55 → 59.22 |
| Calico jump | 184.21 → 174.24 | 680.36 → 655.61 | 100.00 → 91.85 | 91.52 → 73.19 |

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
- The only non-model resources are the existing hat material and four hat textures. No character texture, game table, particle, script or UI file is supplied. None of the paths overlapped 37 other local packages checked. A skin that overrides the same model can still conflict.
- Original-model comparison retained 2,128 vertex blocks, 1,253 index blocks, 955 mesh metadata blocks, 28 morph blocks and 117 original material slots. Original animation, sequence and animation group blocks survived on all 52 models. Separate rotation, weight, attachment and visibility checks covered 955 meshes and 1,888 draws.
- The Python suite passed 66 tests. All 15 Node tests, six synthetic export cases, the smoke test, joint checks, packaged mesh checks and cloth verification passed. See the [reproduction instructions](../tools/README.md).

## Private visual and motion review

The gallery contains 92 attachment views and 16 alternate groups. Each has 24 directions at eye level, 32° above and 28° below, giving 7,776 views per build. Matched comparisons, close-ups, rear perspective, sampled poses and 374 detail-level comparisons supplement the turnarounds. The two revised fits also have synchronized R11 and R12 views at each of the 161 samples. The animation and detail sheets for unchanged models were retained after verifying the model bytes against R11. Character geometry is shaded gray in the studio. The camera is a perspective estimate. Game shaders, surface properties and some external morph textures were unavailable. Paige’s additional face group exported no separate mesh.

The [fixed-pose sweep](../tools/motion/README.md) covered 7,040 moving samples plus 2,048 alternate-head samples. No crown crossed itself. The 17 regression fits cleared 128 deflections apiece with positive conservative pom clearance. Apollo’s approved longer swing still touches the body in 6 of 128 trials.

### Animation results

- **Bebop and Calico.** The loose folds and poms cleared all 594 authored times for Bebop and 504 for Calico across 20 clips, at neutral and twelve full swings. Calico’s shadow preset also cleared all 161 jump samples. The separate front gun cleared Bebop’s moving fabric at 641 cast times with neutral and 48 forced directions.
- **Repository regression suite.** The selected 56 clips passed at 2,654 neutral key times. Of these, 1,930 also passed at twelve forced directions. The cast and jump each cleared 140 additional intermediate poses. The merged R11 control failed only the new cast and jump limits.
- **Roster sample.** The moving geometry is unchanged. Across 434 model clips, 479 attachment and clip pairs and 4,871 sampled times there were 52 neutral contacts and 170 affected times including forced swings. Another 88 alternate-mask samples had zero neutral and 20 forced contacts. The board and held-piece studies covered 212 and 131 times respectively.

Dynamo is unchanged. A separate earlier study of 432 keys found the gun crossing the crown at three consecutive stomp keys between 0.53 and 0.60 seconds. The pom stayed clear. The smaller sample in the fit table missed all three.

Some helper poses force body groups into view. Additive recoil and flight blending are approximations. The studio cannot confirm live camera visibility, hero-select states, cloth timing, recovery, transparency or shading. The [Windows check](../README.md#install-on-windows) focuses on the cat at takeoff.

## Rollback

Keep [merged R11](https://github.com/ghempy53/Deadlock-Santa-Hat-Mod/blob/367a4bd3ceab9eef789ea7f564773be783071982/deadlock-santa-hats-r11.vpk) outside the loaded folders. Its verified size is 279,865,374 bytes and its SHA-256 is `fb04132d3c887b163fb517b706e0b05f3b8742d13c139257a94b52bc74565b66`. To revert, close Deadlock and replace R12 in the same slot.
