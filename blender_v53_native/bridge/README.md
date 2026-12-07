# DMV Blender Native Execution Bridge

Purpose: prove the two original v016-baseline release scenes open in Blender 5.3.0 on GitHub-hosted Linux, without promoting any candidate or modifying the Windows production workflow.

- Runtime: official Linux x64 Blender 5.3.0 archive, checked against official SHA-256 list. Build hash is recorded; it may differ from the Windows build in the local API notes.
- Source: immutable release assets pinned by size and SHA-256. Disable embedded Python auto-execution; no save operation; source hashes verified before and after.
- Audit: Blender Python reads scene objects, meshes and evaluated mesh counts, material slots, modifiers, rig bone count, image packing and linked-library count.
- Preview: review scene's existing camera, Cycles CPU, 4 threads, 8 samples, long edge 768 px. Render settings changed in memory only. No generated substitute image.
- [Workflow](../../.github/workflows/dmv-native-execution.yml) / [first execution](https://github.com/Neragon09/DMV/actions/runs/47856563480). Artifacts contain only audit JSON and review preview/receipt, retained 3 days. Repo is public; do not put new private reference photos or full scene copies in these artifacts.
- Run from Actions > DMV Blender 5.3 native execution bridge > Run workflow. Verify each job and the actual report/receipt rather than treating a commit or exit code alone as evidence.

Acceptance scope: runtime installation, open/evaluate existing scene, preview rendering. This is not a geometry collision check, a rig pose validation, proof of edit/save roundtrip, or facial likeness approval. Local v791 and WIP v016 remain untouched. Do not automatically rebase the DMV v4.x branch or bypass the existing production gates.
