# Santa Hats R11 verification

| Item | Result |
| --- | --- |
| Package | [deadlock-santa-hats-r11.vpk](../deadlock-santa-hats-r11.vpk) |
| SHA-256 | `fb04132d3c887b163fb517b706e0b05f3b8742d13c139257a94b52bc74565b66` |
| Size | 279,865,374 bytes |
| Baseline | Merged PR #6 at `46c8671` (R10) |
| Coverage | 44 hero models, four other forms and four utility models |
| Attachments | 57 full-detail hats and 35 chess miniatures |
| Status | Offline candidate for Windows testing. [Fit scores and remaining issues](quality.md) |

## Nine revised hats

The [revision check](../tools/motion/README.md#revision-check) found exactly nine changed models. The other 43 models and all five shared appearance resources match R10 byte for byte. That includes Violet, Ivy, Seven, Wraith and all separate utility and transformation files. The nine caps retain triangle order, texture coordinates, joint weights, travel limits, solver settings and visibility masks. Rat King’s shoulder mouse shares a model with him. Its hat draw, anchors and solver match R10 exactly.

Dimensions compare the packed meshes in their bind poses. Width follows the model’s side axis and height measures the vertical span. Hat dimensions include the pom unless a part is specified.

| Hero | Change from R10 | Remaining limitation |
| --- | --- | --- |
| Bebop | A closer cuff and a recess for the shoulder stud keep the stud covered when the plate retracts. | The plate crosses the lower fabric at 0.367 s in the cast. Lining can show through a distant eye opening. |
| Calico | Tucked the cuff and seated velvet away from the shoulder cat. Both head presets still cover her bun. | An ear still pierces the velvet at takeoff. The cat can cross the seat during a slide. |
| Graves | Hid both buns and their loose wisps. The wider cuff now comes down over the back of her head in both presets. | Check the rear hairline with live hair shading. |
| Celeste | The hat is 12.8% taller. The raised fold leaves the horn and ribbon clear. | Full swings can still reach her raised arm on the zipline. |
| Mirage | The red crown is 10.1% narrower. The hat is 6.3% narrower overall and 4.7% lower. | The rear roll remains broad enough to enclose the hair knot. |
| Rat King | Lowered the hat by 34.7% and narrowed the cuff by 8%. Tucked the red tip inside the pom. | His shoulder armor can obscure the hat in a hunched pose. |
| Nurse Harrow | Narrowed the brim by 10.8% while retaining room for the pin at the back. | The rear pom is hidden head-on. |
| Sinclair | Enlarged the cuff by 10.2% across the head. Both ears remain clear. | His wand still crosses the moving fold at 0.400 s in the melee clip. |
| Paige | Narrowed the cuff by 4% and lowered it over the brow. The rear follows the bun. | The additional face group has no separately exported mesh. |

### Cast and jump

For each move, the [visibility test](../tools/motion/README.md#visible-intersections) sums the projected length of visible intersections at 21 authored times from eight directions. A lower number means less visible overlap in these views. The rear three cameras are a subset. Compare each column within a move.

| Move | Seated velvet, R10 → R11 | Cuff, R10 → R11 | Rear velvet | Rear cuff |
| --- | ---: | ---: | ---: | ---: |
| Bebop cast | 1,438.80 → 1,346.58 | 889.33 → 714.25 | 542.78 → 517.47 | 161.21 → 126.55 |
| Calico jump | 245.37 → 184.21 | 783.25 → 680.36 | 146.05 → 100.00 | 133.76 → 91.52 |

Both hats keep their anchors and moving parts. The loose fold and pom cleared every sampled cast and jump pose in both versions. The improvements are in the fixed fabric. A lower total does not imply that every frame improved. In particular the ear is still visible on Calico’s first jump frame.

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
- The Python suite passed 65 tests. All 15 Node tests, six synthetic export cases, the smoke test, joint checks, packaged mesh checks and cloth verification passed. See the [reproduction instructions](../tools/README.md).

## Private visual and motion review

The gallery contains 92 attachment views and 16 alternate groups. Each has 24 directions at eye level, 32° above and 28° below, giving 7,776 views per build. Matched comparisons, close-ups, rear perspective, sampled poses and 374 detail-level comparisons supplement the turnarounds. Character geometry is shaded gray in the studio. The camera is a perspective estimate. Game shaders, surface properties and some external morph textures were unavailable. Paige’s additional face group exported no separate mesh.

The [fixed-pose sweep](../tools/motion/README.md) covered 7,040 moving samples plus 2,048 alternate-head samples. No crown crossed itself. The 17 regression fits, including all nine revised primaries, cleared 128 deflections apiece with positive conservative pom clearance. Apollo’s approved longer swing still touches the body in 6 of 128 trials. The new seam test checks the fabric tip inside the pom on each revised cap. It caught a small red point on Rat King before the final build.

### Animation results

- **Roster sample.** Across 434 model clips, 479 attachment and clip pairs and 4,871 sampled times, neutral moving contacts fell from 55 to 52. Including twelve forced swing directions, affected times fell from 175 to 170. Twelve of 57 fits had neutral contacts and 22 had a contact including extremes. Another 88 alternate-mask samples had zero neutral and 20 forced contacts. The board and held-piece studies covered 212 and 131 times respectively.
- **Nine primary hats.** The denser replay covered all 4,389 authored times in 81 exported clips at neutral and twelve full swings. Neutral contacts fell from 37 to one. Including extremes, affected times fell from 170 to 109. Mirage cleared 34 neutral zipline contacts, Rat King cleared one sprint contact, and Sinclair’s melee contacts fell from two to one. With forced swings Sinclair went from four to six affected keys, and Celeste still had a contact at one or more extremes at each of 103 zipline keys. These are possible positions, not predictions of live motion.
- **Repository regression suite.** The selected 56 clips passed at 2,654 neutral key times. Of these, 1,930 also passed at twelve forced directions. Bebop cleared 140 additional intermediate cast poses. His optional gun cleared the moving fabric across 641 cast times at neutral and 48 forced directions. The merged R10 control failed the new cast, jump and Mirage zipline checks as expected.

Dynamo is unchanged. A separate earlier study of 432 keys found the gun crossing the crown at three consecutive stomp keys between 0.53 and 0.60 seconds. The pom stayed clear. The smaller sample in the fit table missed all three.

Some helper poses force body groups into view. Additive recoil and flight blending are approximations. The studio cannot confirm live camera visibility, hero-select states, cloth timing, recovery, transparency or shading. The [Windows check](../README.md#install-on-windows) focuses on Graves’s rear hairline.

## Rollback

Keep [merged R10](https://github.com/ghempy53/Deadlock-Santa-Hat-Mod/blob/46c867127fc2cea90016896b40784bbb3f1d895e/deadlock-santa-hats-r10.vpk) outside the loaded folders. Its verified size is 278,108,282 bytes and its SHA-256 is `af56d5c6096a0434ca4effae70d84db74c1457ef3ce1cbbf5d6ef2a3436da96d`. To revert, close Deadlock and replace R11 in the same slot.
