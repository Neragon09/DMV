# DMV — ChatGPT head mission

Date: 2026-12-07. Owner direction in ChatGPT: "Anh muốn em kế thừa và phát triển xong phần đầu. đấy là mục tiêu cuối của em."

## Objective
Deliver an editable, reusable, visually accepted native DMV head, prioritizing identity origin (1), inheriting the strongest verified local and cloud results instead of rebuilding a separate character. Proposed head scope: face and skull, eyes/corneas/lids/lashes, nose/lips/teeth/oral structures, ears/jaw, scalp/hair/brows, head materials and facial controls. Preserve the existing rig and compatibility with the full actor.

## Coordination
The existing local DMV_COLLABORATION.json v3 and DMV_GOAL.md still name Gemini as the sole producer, including head. The new owner instruction assigns ChatGPT the head mission; this separate record is intended for synchronization with the local team. It does not silently change or execute the local dispatch configuration. Local agent acknowledgment and task/branch reconciliation are still needed before both sides write overlapping head changes. Use isolated branches and immutable input hashes. No automatic merge of whole .blend scenes.

## Baseline and boundaries
- canonical v791: study.blend SHA-256 250cde080edeae5fb645534c3e09e5a5c5e4cbd25930672971e9532762c97bbb, Release v016-baseline. Review v016 is a comparison source, not an approved Master.
- Identity origin (1) SHA-256 43969462d7f60b39c00a00545ce06137c6d036add04ed7bd26fc50e01a354aab; retain priority over generated design references. Secondary views are useful only if accessible and verified.
- Profile v002 remains 165 cm, 92/58/94 cm, 49 kg metadata. Preserve existing body and garments.
- Inherit collaboration interface v1: world metres, +Z up, -Y front; head edits on Body strictly above Z=1.39 m; neck band 1.36–1.39 m frozen; frozen world delta <= 3 micrometres; evaluated Body topology/index ordering preserved; crown of Body at/above 1.645 m frozen, armature rest pose/world frozen. Do not assume these rules apply identically to separate head/hair objects without checking dependencies. If needed, request a versioned interface revision before changing it.
- Preserve protected baseline. Do not replace a full scene from the other lane; deliver reproducible head-only operations/deltas and a separate candidate with hashes. No new private reference data in public Git.

## Acceptance
1. Validate native read/edit/save/reopen on a disposable copy, with source SHA unchanged.
2. Inspect actual head front/profile/three-quarter render from v791, review past accepted/rejected modules and prioritize visible defects. No AI-generated preview substitution.
3. Iterate isolated fixes with A/B renders, topology and frozen-domain QA; separately assess eyes, lashes, hair collision and material/UV/rig preservation. Numerical fit is not proof of identity.
4. Provide editable head source plus reproducible patch and QA; verify compatible full-actor integration, expressions and five-view review. Distinguish head acceptance from whole DMV Master acceptance.
5. Owner approves final visual result. No self-promotion to Approved or Master.

## Current execution capability
Native execution bridge run 47856563480: both jobs completed successfully, review Cycles render step succeeded; artifact 16077045576 available at verification time. Edit/save/reopen and head-specific QA are not yet validated. The next concrete task is a disposable native roundtrip followed by a real head baseline audit and defect register.
