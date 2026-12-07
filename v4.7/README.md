# DMV v4.7 — semantic landmark fitting candidate

## Status
Candidate only. The original 612×915 photo was opened and manually re-annotated; eight 2D landmarks correspond to approximate MakeHuman surface vertices selected from the actual v4.6 frontal render. Far eye, jaw silhouette, hairline, ear and lip-opening expression excluded. Photo stays in Drive historical archives, not embedded here. SHA-256 and coordinates in source/landmarks_photo.json. v4.6 candidate remains unchanged; full body fallback v4.4 unchanged.

## Method and results
Fit scaled orthographic camera on eight weighted points, then hold camera fixed. Local symmetrized X/Z Gaussian deformation with 4 mm max displacement, fixed boundary vertices; no new depth inference. Ten accepted shape iterations. Weighted in-sample reprojection RMSE 3.945 → 1.190 px. Connectivity identical to v4.6 (4,264 vertices, 4,238 quads). 0 degenerate triangles and 0 normal flips relative to v4.6; 50 open boundary edges; 0 edges incident to >2 faces. Edge ratio 0.711–1.581; boundary displacement 0 mm.

## Reproduction
From repo root: node v4.7/pipeline/fit_semantic.mjs
- mesh/DMV_Head_candidate.obj — real candidate, metres, Z-up, -Y forward.
- qa/fit_report.json — per-anchor reprojections and geometry gates.
- preview/head_review.svg — same-scale baseline/front/profile polygon renders (not Blender).
- preview/landmark_reprojection.svg — 2D target vs projected points, no photo.
- .github/workflows/dmv-v47-qa.yml — separate numerical QA; v4.6 workflow preserved.

## Remaining acceptance gates
No independent landmark validation; manually estimated semantic correspondence can be wrong. Low error on fitted anchors is not a facial likeness score. Single oblique photo cannot constrain depth/hidden areas; no eyeball, lip expression, self-intersection, collision, weld, or Blender runtime checks. Visual review required before moving to v4.8; no full-body mesh released. No update of locked body measurements; they remain v4.4 measurements.
