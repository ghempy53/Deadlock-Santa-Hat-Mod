# Santa Hats motion audit

Run from the Santa Hats project root. Use the same Python environment as the builder and a C++17 compiler. The Mac launcher uses Xcode’s SDK and builds the triangle tester in a temporary directory. The only other inputs are the packaged VPK and a full model export from that same VPK.

```sh
VPK=deadlock-santa-hats-r15.vpk
mkdir -p private
MODELS=$(mktemp -d "$PWD/private/motion.XXXXXXXX")
"$S2V" -i "$VPK" -o "$MODELS" -e vmdl_c --gltf_export_format glb --threads 4
sh tools/motion/run.sh "$VPK" "$MODELS" source/fits.json --count 32 --steps 0 .25 .5 .75 1 --out "$MODELS/motion.json"
sh tools/motion/run.sh "$VPK" "$MODELS" source/fits.json --count 32 --steps 0 .25 .5 .75 1 --menu --out "$MODELS/heads.json"
```

Set `PYTHON` to select another interpreter. Add `--select hero_fencer hero_familiar` to focus on particular heroes. Before rebuilding, `--proposal` overlays generated fits on the previous package’s bodies. Omit this option for package verification. Use a fresh export folder for each VPK.

The first pass includes the active body and available head variants, visible equipment, and individual helper groups. The second pass switches eligible alternate head and hero-select groups independently and checks hat visibility. A named group with no separate geometry is reported and skipped. The two passes cover 57 full-detail hats and 16 alternate masks, including sleeping Rem, flame hair and shadow form. The swing bound ignores collapsed headwear triangles. Verify the 35 chess miniatures separately with `tools/verify_export.py` for topology and `python3 -B tools/verify_chess.py "$MODELS"` for seating and visible crossings above the hem.

## Reading the swing results

- The two gaps are the lower bounds on pom clearance at rest and over the ideal rod travel, in model units. A sphere enclosing the pom moves on a spherical cap. Adaptive triangle subdivision bounds the closest separation within 0.003 model units. A negative bound signals a possible overlap.
- The tester independently rotates the packed, weighted cloth using the minimum rotation from the rest rod. By default it samples 24 directions at half, three-quarter and full displacement. Use `--count 32 --steps 0 .25 .5 .75 1` for a denser pass. The angle starts toward local down.
- `rest` counts affected faces. `hits` counts sampled poses with each contact. `motion` records the largest face count per pose. Each first contact pair stores the displacement fraction and direction index.
- Review `body_pom`, `body_fold`, `body_mid` and any `self_*` results visually. Normal attachment, seated fabric and cuff contacts appear separately. A pom can brush its own cuff. The algorithm skips triangles sharing a vertex and tests proper non-coplanar crossings. Crossings may be concealed by the brim.
- This stress test uses exported LOD 0 triangles in a fixed pose. Live character animation, procedural equipment, soft solver limits and visibility still need in-game testing.

## Animation regressions

With `S2V` set to the Source 2 Viewer CLI executable, run the following from the repository root. The tester exports just the required clips into a temporary directory. It uses the same compiler and Python environment as the swing test.

```sh
sh tools/motion/run.sh --poses deadlock-santa-hats-r15.vpk
```

[verify_poses.py](verify_poses.py) reads the packaged draw, checking the exported positions against its vertex buffer and the packed triangle order and skin weights against the mesh template. It skins the visible full-detail body in the attachment joint’s rest frame. The owl and carried turret appear alongside the default body. Each clip uses the union of its channel times.

The test requires all **2,670 key times in 57 clips**. A single contact with the loose crown or pom at neutral fails. At 2,049 of those times, the test also requires clearance in 12 directions at full travel for Bebop, Calico, Ivy, Graves, Mirage, Nurse Harrow, Paige, Celeste and Lady Geist. For Bebop’s cast and Calico’s jump, each of the 20 intervals per clip also gets seven intermediate poses with the same 12 directions. Lady Geist’s slide recovery adds seven intermediate poses to each of its 15 intervals. The interpolation uses linear translation and scale and shortest-arc rotation. Report authored keys and intermediate poses separately.

The default Bebop mesh has no front gun. A separate stress test adds the front gun alone and checks the whole cast at 32 subdivisions per interval, yielding 641 times at neutral and 48 full swing directions. This deliberately forces an optional body group into the cast. It does not predict when the game shows it.

### Visible intersections

A raised fold can simply transfer a crossing to the seated crown. For three clips, [exposure.py](exposure.py) measures the moving fold, seated velvet and entire cuff against the entire visible body group. It samples intersection segments at intervals of at most 0.15 model units. Each sample contributes its projected length only where the body and hat do not block the view. Eight orthographic cameras look down 12° at 45° increments around the posed head. The first faces forward and the middle three cover the rear.

| Action | Velvet, all eight | Fur, all eight | Velvet, rear three | Fur, rear three |
| --- | ---: | ---: | ---: | ---: |
| Bebop cast | 1,142 | 554 | 449 | 60 |
| Calico jump | 168 | 657 | 91 | 75 |
| Ivy zipline | 0 | — | 0 | — |

Each limit applies to the neutral pose summed over all authored keys in the clip. A dash indicates a measurement without a limit. Compare builds on the same clip. The estimate treats both sides of each triangle as opaque. It includes the inside of the cuff, so a short visible seam can contribute even when the outer fur looks clean. It omits coplanar contact, transparency, changing morphs, clip blending and live spring motion. The built-in fixture checks foreshortening and occlusion by both the hat and the body.

For the cast and jump, the test also isolates crossings with the moving obstacle. It sums the fixed velvet and cuff together at all 161 times per move. The peak is the largest sum across cameras at any one time. Both the total and the peak must pass for all eight headings and for the rear three.

| Obstacle | Total | Rear total | Peak | Rear peak |
| --- | ---: | ---: | ---: | ---: |
| Bebop’s shoulder assembly | 12,256 | 3,742 | 102 | 38 |
| Calico’s shoulder cat | 1,834 | 1,062 | 59.2 | 23.5 |

Calico’s obstacle is the `cat_v2` mesh. For Bebop, the mean weight of the three triangle vertices on joints starting with `shoulder` or `armUpperAtClavicle` must exceed 50% in total. The complete body still blocks sightlines in both tests. The fixture includes a surface excluded from the count that hides a selected crossing.

The same 161 poses also have limits for the small parts that pierce the fixed velvet. The stud must stay at or below 67 projected units in total and 19.5 at the worst instant, with no visible crossings at authored keys. The two ears together must stay at or below 108 in total and 18 at the worst instant.

The stud’s cap and shaft are rigid parts of the shoulder plate. At the last key, select shoulder triangle centers more than 7.3 units above the hat center and within 1.5 horizontal units of the offset (2.56, 1.74). Track those same 144 triangles throughout the cast. For the ears, select triangles with at least one vertex receiving more than 1% combined weight from `cat_ear_0_*` and `cat_ear_1_*`. All 1,405 must belong to the cat. If either count changes, review the selection before interpreting the numbers.

## Revision check

Keep the merged R14 VPK in an unloaded location and set `HEROES` to the original hero ZIP used by the builder. Run this after exporting the candidate into `$MODELS` as above.

```sh
sh tools/motion/run.sh --revision private/deadlock-santa-hats-r14.vpk "$VPK" "$MODELS" --heroes "$HEROES"
```

[verify_revision.py](verify_revision.py) requires the merged R14 digest and exactly one changed payload among the same 57 paths. It rebuilds Bebop from the pinned original, then checks the R14 hat bytes, stock blocks, three alternate head index streams and their mesh bindings. The pose test also rejects any rendered triangle influenced by `headCable_jiggle` on Bebop’s default model. Run the same test on R14 as a negative control to reproduce that failure.

All 18 regression fits must clear 32 directions at four nonzero displacements with positive conservative pom clearance. Run [original-model verification](../README.md) separately to check all stock draws against the independent triangle masks.
