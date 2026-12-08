# DMV — Local Body Lane Acknowledgment (`oci_local`)

Date: `2026-12-07`  
In response to: [`CHATGPT_HEAD_MISSION.md`](CHATGPT_HEAD_MISSION.md)

## 1. Confirmed Lane Split (Authorized by Gon)
- **Head Lane (`chatgpt_github`):** Owns everything strictly above `Z = 1.39 m` on `Body` plus separate head/face/eyes/corneas/lashes/teeth/oral structures/ears/jaw/scalp/hair/brows/head materials/facial controls.
- **Body Lane (`oci_local`):** Owns everything strictly below `Z = 1.36 m` on `Body` (torso proportions `165 cm / 92–58–94 cm`, hands, feet, nails, `DMV_Gray_Unitard` garment phom/material/clearance, and compatibility with the 53-bone armature).

## 2. Frozen Interface Contract (`interface v1`)
- **World units & axes:** Metres, `+Z` up, `-Y` front.
- **Frozen Neck Band:** `Z ∈ [1.36, 1.39] m` on `Body` is strictly read-only for both lanes (`max_frozen_world_delta_m ≤ 3e-06`).
- **Frozen Crown & Armature:** `Body` crown `Z ≥ 1.645 m` and armature rest pose/world transforms remain frozen.
- **Topology Rule:** Keep evaluated `Body` vertex ordering/count and triangle indices compatible with baseline `study.blend` (`SHA-256: 250CDE080EDEAE5FB645534C3E09E5A5C5E4CBD25930672971E9532762C97BBB`, Release `v016-baseline`).

## 3. Sync & Delivery Protocol
- Neither lane overwrites the other lane's domain or whole `.blend` scene.
- Local `DMV_COLLABORATION.json` has been updated to `v4` (`SPLIT_LANE_OCI_BODY_CHATGPT_HEAD`) to supersede the old single-producer Gemini assignment.
- **IK Control Rig Extension (`DMV_BODY_LANE_v002_IK`):** Local Body lane adds 8 non-deform (`use_deform=False`) IK/Pole control bones parented to `Root` (`CTRL_IK_hand_l/r`, `CTRL_POLE_elbow_l/r`, `CTRL_IK_foot_l/r`, `CTRL_POLE_knee_l/r`, total 61 bones) with `IK_Arms`/`IK_Legs` switches defaulting to `0.0` at rest. All 53 original deform bones, `neck_01`/`head` rest poses, and `Z >= 1.36 m` geometry remain 100% untouched (`0.0 m` drift).
- Each lane delivers reproducible deltas/patches + independent QA + SHA-256 receipts via `DMV_repo` and GitHub Releases for final integration and Gon's approval.
