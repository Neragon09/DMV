# DMV v4.7.1 — advanced facial sculpt candidate

Status: numerical improvement only; visual identity not approved. No body/neck integration.

Input: v4.7 OBJ Git blob `472d851ee66a62086a744fbe8c987a6c0e4d87e6` and v4.7 fit_report.json. Original photo `DMV_orgin_face_model (1).jpg` (612x915), SHA256 `43969462d7f60b39c00a00545ce06137c6d036add04ed7bd26fc50e01a354aab`, inspected for 7 additional manual constraints: upper/lower eyelid, upper/lower lip, 3 low-weight far cheek/jaw silhouette approximations. Photo is not included. The eight inherited anchors and existing camera are retained. Correspondence remains approximate.

Method: bounded regularized least squares on mirrored Gaussian deformation fields, X/Z only, fixed depth and neck below 1.417 m. Maximum displacement 6 mm from v4.7. Reject geometric gate failures. Preserve original quad connectivity and vertex IDs.

Reproduce from repo root: `python v4.7.1/pipeline/sculpt.py v4.7/mesh/DMV_Head_candidate.obj v4.7/qa/fit_report.json /tmp/dmv471`. Requires numpy, scipy, trimesh. Render with `python v4.7.1/pipeline/render_review.py v4.7/mesh/DMV_Head_candidate.obj /tmp/dmv471/DMV_Head_candidate.obj /tmp/review.png` (Pillow and DejaVu fonts). Run locally in Python; no Blender runtime test. Preview compares actual mesh, same framing and light. Not an AI portrait.

Results: all 15 weighted anchors RMSE 4.2501 → 2.2998 px, original eight 1.1904 → 1.1637 px, new seven 7.0323 → 3.5650 px. 4,264 vertices; 4,238 quads; 50 open boundary edges; 0 edges incident to more than two faces; 0 degenerate triangulated faces and normal flips vs baseline. Fixed neck boundary and depth. The body v4.4 is not modified. QA report records per-anchor errors.

Limitations: in-sample improvement is not a likeness score. One oblique image does not determine depth or hidden regions. Approximate silhouette constraints can bias the jaw. Actual preview still looks generic, with no separate eyes, teeth, hair, texture, expression reconstruction, self-intersection/collision or Blender checks. Keep v4.8 blocked; next candidate should improve real geometry using more independent visible landmarks and, if available, a second verified source view. Do not infer a true profile from this photo alone.
