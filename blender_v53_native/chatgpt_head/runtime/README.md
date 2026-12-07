# Runtime outage checkpoint (2026-12-07)

H06-B run [47871907636](https://github.com/Neragon09/DMV/actions/runs/47871907636) failed twice before Blender execution: official archive URL returned HTTP 403. No model test result exists for H06-B. Do not repeatedly retry the same failing download.

## Staged recovery
1. Owner/Oci obtains original Linux archive and official checksum list, transfers unchanged bytes using the agreed release tag blender-runtime-5.3.0 (or authorized storage). Do not upload Windows installer; do not change repository visibility.
2. Verify the checksum entry against a trusted official source or owner-supplied official checksum evidence; record origin, archive SHA-256 and checksum-file SHA-256. Release metadata is transport verification only.
3. Fill runtime/runtime_lock.json, set VERIFIED_PIN only after verification. Bootstrap refuses pending pins, checks cached archive bytes on every use, prefers release transport, checks checksum list against the independent pin, and verifies Blender 5.3.0 build 02f0899d78e3 before use.
4. Migrate H06-B workflow to the helper and add archive cache keyed by pinned hashes; never cache an executable as a substitute for verification. Keep source .blend pinned and read-only.
5. Retry H06-B once verified. No production promotion.

## Independent work during outage
- contact_geometry.py: pure Python strict transverse triangle intersection classifier for existing BVH candidate pairs. Distinguishes separate, degenerate, ambiguous contacts and transverse segment length. It does not measure penetration depth or continuous collisions. Synthetic tests and offline runtime trust tests run in the new offline workflow. Integration with actual native gaze/contact data is still pending runtime.
- No edits to baseline, head mesh, body lane, or active native workflow triggers. No new visual result.
- FACE009 still blocked by mismatched source hash; Local has not provided a composite or exact source in the checked release/main snapshot. See CHATGPT_HEAD_INTAKE_ACK.md in main.

## Recovery intake update
Owner supplied [runtime release](https://github.com/Neragon09/DMV/releases/tag/blender-runtime-5.3.0). Archive metadata size 406944100 and SHA-256 dacb8264197a3f7fda6001285a5a506fc97ee943881261c2c3bd63c882f22e05 match the OpenBenchmarking test package listing; the same digest is pinned in the BlenderGrid image metadata. The official checksum endpoint could not be independently fetched. The checksum list is owner-supplied; its release digest is pinned separately, and the bootstrap requires its actual archive entry to agree with the independently corroborated archive digest before extraction. Runtime lock commit 91238ab; offline QA run 47874111264 succeeded. H06-B workflow commit e62e53e now uses release-first verified bootstrap and hash-keyed archive cache. Recovery run [47874154378](https://github.com/Neragon09/DMV/actions/runs/47874154378); actual install and pose QA pending at this checkpoint. No other native workflow has been migrated yet.

Recovery checkpoint: run 47874154378 has passed pinned runtime installation and immutable scene verification. H06-B native pose/contact step is in progress; actual pose verdict and cache save/reuse not yet verified. Prior 403 blocker is cleared for this run.
