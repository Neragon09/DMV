# Head lane: inheritance and reconciliation

Owner assigned ChatGPT the complete head scope, 2026-12-07. Development isolated on `chatgpt/head`. No changes to main or local dispatch contract. Local side must acknowledge head ownership before overlapping production or merging.

## Verified available baseline
- v791 study.blend (250cde080edeae5fb645534c3e09e5a5c5e4cbd25930672971e9532762c97bbb), release v016-baseline.
- WIP v016 (f5f23d6c0d360d66c5f37e3fe0d2079f01c6d2206b653908b4d45812b4172ebe), comparison only.
- Native runtime run 47856563480 passed both jobs. v016 rendered via actual Cycles. Head baseline/roundtrip run 47859150949 is separate.
- Origin1 locally verified SHA-256 43969462d7f60b39c00a00545ce06137c6d036add04ed7bd26fc50e01a354aab; never upload the reference to public Git.
- Existing head is not a standalone visible mesh: evaluated Body includes Boolean head replacement and Geometry Nodes. Do not blindly edit CSG head or duplicate its visible surface.

## Local gains not yet transferred
Source: DMV_RESUME_PLAN.json, DMV_WORKLOAD.json, GEMINI_HEAD/STATUS.json, OCI_HEAD/STATUS.json. Current Release list checked; only v791 and v016 available. Paths below refer to local workspace, not Git paths. The documented approval is scoped, not final visual acceptance.

| Asset | SHA-256 | Required scope |
|---|---|---|
| .runtime/dmv_gemini_head/FACE009_PHOTO_PATCH_001/face009_fit_v002.blend | 71dda20674161cb0b1f6caf91d908be94008e021908ee6b2575d1ba106d21fe8 | Accepted local lower-face geometry, integrated pilot |
| .runtime/dmv_gemini_head/FACE009_PHOTO_PATCH_001/repair_fit_photo_patched.py | 9a83a782f2ff8ba1cabf014cfaf76fd3d336f65b6f70c15c3ccc74d66458076f | Reproducible head operation |
| .runtime/dmv_gemini_head/FACE009_PHOTO_PATCH_001/face009_fit_v002_delta.npy | b903b35a39aab6fcf7d66997a459f6ef969d5254c36d9ff751312dcfcbf812d9 | Lower-face delta, source evaluated world hash 8db654be03ba3e0cb32a5780338746150d936669971cbe62584836128e8636be |
| .runtime/dmv_gemini_head/FACE002_PATCH_002/repair_direct_gain_patched.py | f994f723a8fe56de8080771c2c7803180661f80f480c3c726fcdd8ddbdfbdfa9 | Accepted eye material operation |
| .runtime/dmv_gemini_head/HEAD002_PATCH_001/head_material_candidate_v002.blend | 58679e790bce6fad34fc980443adb49a1e3484a660dee6f9a4fffd9d23ddba14 | Coordinate-gated face material, not appearance acceptance |

Request local team to reconcile current latest accepted source against this historical list, publish permitted assets or secure shared storage references plus hashes, dependent operation sources, and review JSON. Do not apply delta to mismatched vertex hash or replace the body from a different full scene.

## Avoid repeated experiments
- Prior fair_joined_jaw 1.2 mm / 2.5 mm were minor or not selected; don't repeat blindly.
- HAIR009 wave candidate rejected; hair838 rope locks and face831 extra brow tail rejected.
- Primary origin1 projection gain documented; its local shader-building dependency and accepted source not fully present in Git. Keep image bytes, shader paths and rest-coordinate compatibility, verify before use.
- Check actual render and material graph before changing geometry; eye/brow appearance, jaw crease, hair crown/flow/contact remain open.
- All changes must maintain shared neck band 1.36–1.39 m, frozen body crown >=1.645 m, unchanged evaluated Body triangle indices and rig signature; max frozen delta 3 micrometres. Scope and numerical acceptance are not facial identity acceptance.

No visual candidate promoted. Source files not altered. This is a dependency record, not a claim that local assets were opened.


## 2026-12-07 — Local acknowledgment and FACE009 partial transfer
Main commit [90980ea](https://github.com/Neragon09/DMV/commit/90980ea01f091fb091038b0e6db51a1c82babda4) provides OCI_BODY_LANE_ACK.md, collaboration v4, FACE009 delta NPY, original build script, report and scoped independent review. This supersedes the earlier missing-delta and lane-acknowledgment notes. Head/Body ownership is accepted per the explicit v4 objective/interface/status; legacy lanes/roles/direct_handoff fields still refer to Gemini and should be reconciled by Local before automation consumes them.

FACE009 is accepted for next stage only on the specific BODY005 source, not an approved head. The candidate .blend and BODY005 source .blend remain absent from Release. The manifest's suggestion to apply the script/delta directly onto v791 is not safe without a compatibility proof: the original script/report pins source scene SHA 52821716935e88d443e362ab12e9779749919d6a1a5b93ac764b927a654db19d and evaluated Body world SHA 6ccb095dd1be060586ba663b84c54cd64b2409720e8e8c2785880bbc962f7d1a. The independent review lists native_body_world_sha256 8db654be03ba3e0cb32a5780338746150d936669971cbe62584836128e8636be; confirm the role of that hash (before/after or native arithmetic witness). Available v791 Body evaluated world SHA is 975df28d35dd058928e586ea184f17d80b6a42fc211b282ec0b4e4707f46d7b2. Same topology is necessary but insufficient. No source hash guards may be bypassed.

Requested handoff from Local: exact BODY005 source or verified evaluated Body before/after arrays (float32 world coordinates plus int32 triangles, native arithmetic convention and SHA), preferably the retained FACE009 candidate scene with SHA 71dda20674161cb0b1f6caf91d908be94008e021908ee6b2575d1ba106d21fe8 in authorized shared storage. Also provide prerequisite head-only accepted deltas/operations from v791 -> BODY005, including order, source/target hashes and relevant eye/material changes, or an independently verified head-only composite delta on v791; preserve the current Body lane and neck interface. Do not publish raw reference files or change sharing. Cloud intake workflow checks actual transferred package bytes, canonical anchor differences and mask before applying anything; independently probes existing facial keys. See [run 47869576817](https://github.com/Neragon09/DMV/actions/runs/47869576817).

Local body QA is scoped, not full body acceptance: body_lane_v001_qa.json reports 165 cm and convex-hull circumferences 105.058/73.657/104.76 cm under stated fixed-plane protocol. These do not match design targets 92/58/94; measurement protocol and verdict must be reconciled by Body lane. No changes to Body lane are made here.
