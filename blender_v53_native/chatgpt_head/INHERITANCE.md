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
