# DMV v4.8 — integration preflight (blocked)

Input: v4.7 verified Actions artifact #16068052953 (OBJ Git blob 472d851ee66a62086a744fbe8c987a6c0e4d87e6), v4.4 body OBJ from DMV_MASTER_v4.4.zip on Drive. SHA-256 values in qa/neck_preflight.json. Both archives passed CRC. Meshes parsed locally by trimesh; no geometry modified.

The previously shown photorealistic three-view portrait was generated illustration, not a render of the candidate OBJ. Do not use that portrait as visual approval. Actual v4.7 geometry is shown in the existing v4.7/preview/head_review.svg; a new smooth-shaded raster preview was generated locally directly from the verified OBJ. The actual head is still generic and has no hair, texture or separate eyeballs. Identity acceptance remains outstanding.

## Findings
- Head boundary consists of 50 edges, nonplanar (Z 1398.843–1416.293 mm); v4.4 body is closed and watertight.
- Body cross section at Z=1.398 m: 265.022 mm perimeter, bbox 82.082 × 86.989 mm.
- Head cross section at Z=1.417 m: 314.106 mm perimeter, bbox 94.511 × 98.953 mm; center offset posterior +28.320 mm vs body, perimeter +49.083 mm (+18.52%). These are different provisional cut planes, not a measured anatomical circumference or registration error.
- Higher cuts near 1.425 m intersect broader chin region; 1.43 m has two loops. Do not blindly join.

## Required sequence
1. Improve/approve actual head appearance with geometry previews, independent of texture or AI illustration.
2. Confirm source mapping and suitable trim above the body lock plane without damaging chin. Plan resampling/collar topology while preserving original body vertices at Z<=1.398 m (54,991 vertices).
3. Create separate seam candidate; validate winding, single connected skin, boundary/watertightness, self-intersection, neck transition, measurements and Blender runtime before promotion.
4. Preserve v4.4 and v4.7 fallbacks. No weld or full-body candidate released in this preflight.
