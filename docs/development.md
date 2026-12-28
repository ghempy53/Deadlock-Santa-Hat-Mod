# Developing Santa Hats

<!-- deadlock-mod: santa-hats -->

The [player guide](../README.md) covers installation. The [build guide](../tools/README.md) describes how to verify the package with your own game files. [Validation notes](validation.md) distinguish offline measurements from in-game observations.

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

The reference is Apollo. A slightly oval cuff, a low crown, a five-degree backward pitch and a four-degree roll put the pom just beyond his temple. His 8.85-unit arm permits roughly 23° of travel. The other hats use the same gravity and damping with movement limited for each silhouette. The [motion study](motion-study.mp4) illustrates the original standalone hat.

- `center` and `radii` are expressed in model units. The three angles are pitch, yaw and roll in degrees.
- `fall` is the direction of the loose end, measured from model forward toward the left. At 180° the pom faces the rear.
- `reach` and `lift` move the free end horizontally and vertically. The cuff stays fixed. Each `relief` entry contains a center relative to the fit, a spread along each axis and a local offset.
- `travel` caps the pom’s displacement. The solver also caps it at 40% of the arm length. A rigid attachment follows its original joint.

Compare the front, both profiles and the rear. Check placement during animation and hero select. Make room in the hat for hair, gear and ears. Preserve all original draws, morphs, skin weights and material assignments at every detail level. Verify the exported package again after each change.

## Release workflow

Use a fresh branch from the verified default branch. Keep raw exports, extracted game resources and local renders in `private/` or `build/`. Rebuild in a separate directory, check the actual VPK and review the file list before committing. Keep one root VPK tracked by Git LFS and update the filename, digest and size together. Submit the branch for review and leave merging to the maintainer.
