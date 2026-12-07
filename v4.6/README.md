# DMV v4.6 — preliminary MakeHuman head candidate

Status: actual hm08 geometry, preliminary numerical fitting only. No full-body replacement. v4.4 body is unchanged and remains the fallback.

## Source
- MakeHuman hm08 `makehuman/data/3dobjs/base.obj`, upstream commit `a8bc2d54ff0ac92e78ff71431b1023eda42bf482`, blob `d26635e9326e3cca30778fd7b9c00062b03cce09`; CC0 asset header verified. Original source: https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data/3dobjs/base.obj
- Crop body group above source Y=5.9424883, exclude helper groups. Retain quad connectivity, discard source UV indices in this crop.
- Target: 600 sampled points from v4.5 target_head_points.npz (306092 vertices from v4.4); not new measurements from the original photo. Quantized to 1 mm, 25 height bands and 24 angular bins. Coordinate system meters, Z up, -Y forward for output OBJ.

## Reproduce
Run `node v4.6/pipeline/fit_head.mjs` from repository root. See `qa/fit_report.json`. The workflow `.github/workflows/dmv-v46-qa.yml` is configured, not yet verified to have run successfully. Preview `preview/head_orthographic.svg` is a simple polygon render, not a Blender render.

## Gate
Numerical fit to sampled target improved from 11.477 to 10.893 mm average nearest-sample distance (not facial recognition accuracy). Max deformation 0.824 mm; cut boundary fixed. 50 open boundary edges. No semantic landmark fit, intersection/collision assessment, UV preservation, neck weld, or visual acceptance. Do not promote to full body or v5 until these are verified. Google Drive historical versions unchanged.
