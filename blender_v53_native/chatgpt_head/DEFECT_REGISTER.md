# Head baseline visual defect register

Source: v791 close-up renders, run [47859150949](https://github.com/Neragon09/DMV/actions/runs/47859150949), artifact 16076817835; native 512x640, 12 samples, existing studio lights. Actual front / 35 degree / right. Compared visually to origin (1) locally; original photo is not added to this public repository. 12-sample previews can exaggerate shading artifacts. No photo-derived depth claim.

| ID | Observed in actual preview | Next bounded experiment / gate |
|---|---|---|
| H01 | Broad pale hair part, crown volume uneven, front lock sheet-like, rear hair clumps rigid | Inherit verified local groom and scalp guides where available; evaluate root coverage and continuous clearance. Do not repeat rejected hair838 or HAIR009. |
| H02 | Iris/pupil area appears nearly black and gaze flat; brow edge irregular | Inspect native eye/cornea shader and compare retained FACE002 patch, test controlled studio lighting and eye close-up. |
| H03 | Lower jaw/under-chin shows a strong dark double contour and surface crease; cheek-to-jaw transition angular in 35 degree view | Retrieve FACE009 accepted local lower-face delta and compatible source; distinguish geometry from albedo in clay comparison. Do not repeat rejected generic jaw smoothing. |
| H04 | Face texture looks soft/patchy; forehead and lip transitions differ from origin1 | Compare retained HEAD002 and origin1 shader; maintain packed source, head-bound rest coordinates, no lower-body color change. |
| H05 | Profile and partially hidden far eye have insufficient reference evidence | Require verified secondary views or explicitly mark inferred features; no identity score based solely on point fitting. |
| H06 | Existing rig has 53 bones, facial controls and expression behavior not independently validated | Inspect control definitions, verify deformation and compatibility after head corrections. |

HEAD-002 PASS for disposable material property edit, save, reopen and geometry/rig preservation. HEAD-003 baseline evidence obtained; identity still FAIL / not accepted. Production corrections not yet started on newer retained source. Next concrete dependency is synchronization with local head assets listed in [INHERITANCE.md](INHERITANCE.md), especially FACE009 pilot scene and its exact delta/source/review. Work continues only on isolated candidate; no full scene replacement or main merge without integration review.

## H02 iteration outcome
Run [47860716335](https://github.com/Neragon09/DMV/actions/runs/47860716335) rendered two native eye closeups. Direct iris color gain 1.5x produced minor improvement in iris readability but not eyelid shape, brow or identity. The original compound preservation assertion failed; source remained read-only, no saved candidate. Reject promotion. See [QA report](qa/H02_trial_review.json). A separate diagnostic run [47862227509](https://github.com/Neragon09/DMV/actions/runs/47862227509) records per-stage differences and renders original/clay jaw comparison to distinguish geometry from shading. No production change is claimed until actual results. Do not repeat gain-only trials for appearance without new evidence.

## H02/H03 diagnostic result
Run 47862227509 succeeded. Four explicit snapshots show unchanged original image metadata/packed bytes, actor mesh signatures, rig and source hash; the only extra image is Blender's transient Render Result. This explains the failure mechanism reproduced under the diagnostic recipe. H02 gain remains not selected (minor visual gain only). Clay comparison retains jaw/under-chin crease, native materials amplify contrast. No geometry edit or promotion. See [diagnosis](qa/H02_H03_diagnosis.json).

## H03 ridge-specific trial
Run [47863407182](https://github.com/Neragon09/DMV/actions/runs/47863407182) successfully executed measured normal-only relaxation and the retained Local head-space delta applicator. 13,810 changed vertices, max displacement 0.106584 mm, 60,808 protected Body vertices unchanged, topology and rig unchanged, zero affected triangle normal flips. Normal-Laplacian p95 proxy decreased 23.92%; the native/clay A/B image review shows minimal visible improvement, under-jaw contour remains. Not selected. No saved production scene. See [review](qa/H03_ridge_trial_review.json). Stop fine-scale smoothing-only iteration; investigate broad cross-section and Boolean seam geometry, reconcile available Local FACE009 assets. Global collision/pose/likeness QA still open.
