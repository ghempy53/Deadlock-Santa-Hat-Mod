# v6 package verification

| Item | Value |
| --- | --- |
| Package | `deadlock-santa-hats-r6-final.vpk` |
| SHA-256 | `2edf341554afe7498ffab6738b1cf87f0147b280ef4c43b60b75ba3801ecdad1` |
| Size | 271,919,524 bytes |
| Resources | 52 patched models, one original hat material and four hat textures |
| Attachments | 57 full-detail hats and 35 chess miniatures |
| Inputs | 44 hero models, four alternate models and four utility models from the reviewed Windows exports |
| Status | Offline checks complete. Windows gameplay and live shading unverified. |

## What changed

The utility build retains all 53 resources from the earlier v6 candidate byte for byte. It adds four model overrides. The equipped ability slots and their model references are checked by [helpers.py](../source/helpers.py). No game tables, particle effects, hero textures or UI files ship in the package.

| Ability | Attachment and scope |
| --- | --- |
| McGinnis sentry | The deployed hat follows `camera_flap`, above the lens. The cuff clears the folding hinge. Placement and destruction use the original state materials. The carried case has a separate hat. |
| Rat King Nibble | The attached biting mouse has a hat on `nibbler_head_0`. The emitter creates one per effect. Simultaneous targets can each have one. Rat Armor references the same effect. The swarm, generic minions and neutral rat models are unchanged. A single shoulder mouse also wears a hat. |
| Sinclair Hex | The small rigid hat follows `Head` between the ears. The same model is referenced by Solomon’s transformation and the hideout rabbit, so they may inherit the hat. |
| Sinclair Spectral Assistant | The hat follows the assistant’s own `head` joint. The cuff curves around the hairpins and the pom swings on the opposite side. |

The rest of the roster includes Silver’s wolf, Calico’s cat, both of Grey Talon’s owls, the pigeon transformation and inflated Viscous. The flying owl and chess miniatures use rigid bindings.

## Offline evidence

- Two independent builds produced identical bytes. Source 2 Viewer verified the entry CRCs, read all 57 resources and exported all 52 models. Each full-size hat matched the intended positions, joint weights, material links and atlas. The local shader was unavailable for live rendering.
- The original-model comparison retained 2,128 vertex blocks, 1,253 index blocks, 955 mesh metadata blocks, 28 morph blocks, 117 original material entries and all original animation blocks. No paths overlapped the 32 unrelated local VPKs checked.
- The Python suite passed 45 tests, the Node suite passed 15, and the smoke check and all six synthetic ZIP fixtures passed.
- The offline swing test sampled 7,040 poses on 55 moving hats and 1,664 more on 13 alternate head presets. All 384 samples for the three moving utility hats cleared their models. No crown crossed itself. The rabbit follows its head without a cloth solver.
- Separate animation studies covered 331 turret frames and 411 combined rabbit and assistant frames. The firing study approximated additive recoil. Game timing, particle visibility and material effects still require Windows testing.

## Limits to check in game

Apollo, Baba, Billy and Viscous retain their approved movement. At large deflections, their poms can touch the head or clothing. Rem’s sleeve touches his cuff on hero select. A little original trim can show from below. Wraith’s feather and Billy’s horns remain visible by design. Paige’s extra face preset had no separate exported mesh to inspect.

Start with the [turret deployment check](../README.md#install-on-windows). Loading an older package at the same time or another skin for these models can obscure the result. Verify with only the intended Santa Hats version active.
