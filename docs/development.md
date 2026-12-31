# Developing Santa Hats

<!-- deadlock-mod: santa-hats -->

The [player guide](../README.md) covers installation. The [build guide](../tools/README.md) describes how to verify the package with your own game files. [Validation notes](validation.md) distinguish offline measurements from in-game observations.

## Current review

The player approved the R14 fits on Windows and reported clipping at the back of Bebop’s head in third person. R15 targets only that cable. Merged R14 at `d1f35f9` is the verified rollback. The player merges and installs manually. Verify the merged download before recommending it.

The [revision check](../tools/motion/README.md#revision-check) locks every other resource and the complete R14 hat. Check the [rear cable](validation.md#bebops-rear-cable) separately from the shoulder stud at cast keys 11 and 12. Windows still needs to confirm the rear view during movement.

## Where to make a change

| Goal | Start here |
| --- | --- |
| Change the common crown, fur or pom | [hat.py](../source/hat.py) and [model.py](../source/model.py) |
| Adjust a hero or an alternate form | [fits.json](../source/fits.json) and [forms.json](../source/forms.json) |
| Fit a summoned unit | [utility.json](../source/utility.json) and [helpers.py](../source/helpers.py) |
| Move the tip independently of the seated cuff | [drape.py](../source/drape.py) and [tailor.py](../source/tailor.py) |
| Check head binding, visibility or movement | [skin.py](../source/skin.py), [motion.py](../source/motion.py) and [motion checks](../tools/motion/README.md) |
| Adjust Solomon’s 35 miniatures | [chess.py](../source/chess.py) |
| Trace how the VPK is assembled | [build.py](../source/build.py) |

## Fit a model

Start from an unmodified Windows export. A source hash mismatch stops the build. Check the active model, mesh group, head joint and bind transform against the new game files before reviewing any new hash. The older fit tables used by the builder preserve approved silhouettes and identify cached originals.

Violet is the locked reference. Her low, tilted oval has radii 7.89, 8.10 and 7.40. Pitch, yaw and roll are −15°, 8° and 12°. The fur follows the temple and the back of the skull while the fringe remains visible. Keep the broad base, soft turn in the upper fold, off-center fullness and a pom readable beyond the rear silhouette. The [velvet and faux fur reference](https://www.santaslittleworkshop.co.uk/collections/christmas-hats/products/velvet-santa-hat-classic-beige-faux-fur) illustrates the contrast between the thick cuff and the softer folded cloth.

Violet’s −118° fall gives a 10.92-unit arm. The 2.20-unit limit corresponds to 11.56° with 0.64 units of estimated clearance in the fixed pose. The cuff follows the head. The loose end uses gravity 360, point damping 0, force and vertex attraction 0.091125 and 0.10988, and goal relaxation 0.85. These are solver settings. Live bounce and recovery depend on the game. Apollo is the secondary reference for longer swings with an 8.85-unit arm and about 23° of travel. The [motion study](motion-study.mp4) shows the original standalone hat.

- `center` and `radii` are expressed in model units. The three angles are pitch, yaw and roll in degrees.
- `fall` is the direction of the loose end, measured from model forward toward the left. At 180° the pom faces the rear.
- `reach` and `lift` move the free end horizontally and vertically. The cuff stays fixed. Each `relief` entry contains a center relative to the fit, a spread along each axis and a local offset.
- `lining` pulls the inner fur rows inward along both horizontal axes and under the brow. Maintain a continuous surface and matching normals at both UV seams.
- `turnback` adds a second inward fold to a lined cuff. Its two values set the fraction of the remaining radius to tuck in and the drop in model units. It leaves the visible outer roll, crown and pom in place. Inspect the temples and nape from below at every detail level.
- Bebop’s `cinch` gives two taper fractions, three local offsets and the lower and peak cloth coordinates. The [custom bend](../source/tailor.py) then raises the inner arc over the stud. Include the gap between cast keys 11 and 12 when checking clearance.
- Calico’s `side_fold` uses sixteen cross sections on rows 7–22. Shape the lower rows around the ear without disturbing the bun or either head preset.
- Ivy’s fold uses a separate pass before normal generation. Move the pom with the knot and smooth the top of the velvet across its UV seam. Check the zipline and slide together.
- `travel` caps the pom’s displacement. The solver also caps it at 40% of the arm length. A rigid attachment follows its original joint.

Compare the front, both profiles and the rear. Check placement during animation and hero select. Make room in the hat for hair, gear and ears. Preserve all original draws, morphs, skin weights and material assignments at every detail level. Verify the exported package again after each change.

### Protecting reviewed fits

The builder compares Apollo and Victor with their exact Round 3 base placements. For Baba, Billy and normal Viscous it accepts only the measured [clearance adjustments](../source/build.py) on those same placements. Keep the inflated form separate. A file can contain more than one hat. The [revision check](../tools/motion/README.md#revision-check) compares the other draw’s geometry, visibility and motion controls when only one fit changes.

### Hair and accessories

[Hair selectors](../source/hair.py) operate on connected pieces of specific draws. Keep the full stock buffers and use [alternate indices](../source/headwear.py) on the reviewed meshes. Paige’s tie and ponytail occupy different draws of one stream, alongside the glasses. Celeste needs three separate streams at each detail level. Her horn, top hair and earrings stay visible. Lady Geist’s comb is in the clothes draw. Preserve the neighboring earrings.

Pin each complete replacement stream and check the changed triangles independently in [verify_original.py](../tools/verify_original.py). Inspect the original, the cut without the hat and the finished model from front and rear. Include Celeste’s zipline and Lady Geist’s slide recovery in any motion change. A standing pose missed both contacts during R14 development.

### Bebop’s head cable

The rear loop and the hinge below it share draw 4 of `bebop_head.vmat` on `body`, `body_lod1` and `body_lod2`. The [selector](../source/hair.py) finds the loop from its highest point and follows its connected faces through the UV seams to both ends. On a new export, independently find the component containing vertices weighted to `headCable_jiggle`. Check its bounds and the separate hinge before updating either set of digests. Inspect both with the hat hidden. Keep the stock cable joint and its physics.

### Graves and Rat King

Graves’s two buns and Rat King’s five metal crown points use the second index stream at all four detail levels. Keep the whole strand or gear component whenever any part extends outside its reviewed region. The independent verifier checks the material, stream, draw and exact hidden triangles. A change to either source requires a new comparison. For Graves, inspect the rear hairline and the Grim preset without the cap as well. For Rat King, check the base of each ear and the shoulder mouse with the smaller crown in place.

### Wraith’s fedora

The fedora shares a draw with the coat. [wraith.py](../source/wraith.py) uses Source 2 Viewer CLI to decode the reviewed body at three levels of detail. It enables those levels only in a temporary export. It appends two alternate index buffers per level, one for the hat cards and one for the clothing. Only the fedora, feather and hat cards collapse to zero-area triangles. The original index blocks stay intact. The hand cards have their own mesh.

A different model hash, unexpected draw layout or changed clothing indices stops the build. Check the face, hair, coat and hand cards in the exported model before accepting a new source. [verify_original.py](../tools/verify_original.py) independently checks the exact triangle selections, all original buffers and the six changed bindings. [headwear.py](../source/headwear.py) and [millinery.py](../source/millinery.py) apply the same principle to the masks listed in the [validation notes](validation.md). Dedicated hat draws can be hidden in full. Shared draws use connected components with a reviewed selection per detail level. Rem has separate seasonal and sleeping groups. The builder pins the input and output digests, and the verifier checks the exact changed triangle sets against the original draws. Changing a pinned hash requires a new inspection.

For Sinclair, retain the entire connected porcelain head even where it reaches into the top hat’s height range. For Seven, preserve the original socket, head and electrical deck. Never remove material slots or filter an entire body mesh to solve an overlap. The packaged Violet model and all five shared appearance resources have independent byte locks.

## Release workflow

Use a fresh branch from the verified default branch. Keep raw exports, extracted game resources and local renders in `private/` or `build/`. Rebuild in a separate directory, check the actual VPK and review the file list before committing. Keep one root VPK tracked by Git LFS and update the filename, digest and size together. Submit the branch for review and leave merging to the maintainer.
