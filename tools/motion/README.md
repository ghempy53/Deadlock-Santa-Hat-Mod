# Santa Hats motion audit

Run from the Santa Hats project root. Use the same Python environment as the builder and a C++17 compiler. The Mac launcher uses Xcode’s SDK and builds the triangle tester in a temporary directory. The only other inputs are the packaged VPK and a full model export from that same VPK.

```sh
VPK=deadlock-santa-hats-r8.vpk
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
sh tools/motion/run.sh --poses deadlock-santa-hats-r8.vpk
```

[verify_poses.py](verify_poses.py) checks all 618 distinct key times across nine clips. The six cases cover Drifter, Dynamo, Nurse Harrow and Celeste on ziplines, Calico sliding and getting up, and Ivy starting a jump. The test verifies the hat draw against the package, skins the default full-detail body at each sampled time, and compares it in the head’s rest frame with the moving crown and pom at neutral swing. Missing clips, changed key counts or any crossing fail the test.

These are selected trouble spots from R7. The test excludes the seated cuff, animated morphs, intermediate times between keys, animation blending and simulated spring travel. Use the swing audit separately for forced deflections.
