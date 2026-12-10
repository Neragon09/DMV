# Changelog

## 2026-12-10 — Chắt lọc Head vào main

- Nguồn `b2a4a3e9fc12f4e2fa53d72bb5a7eeb103256fa7`, tag `archive/chatgpt-head-20261210`; tiếp nhận chọn lọc thành một commit trên main, không merge lịch sử thử nghiệm.
- Giữ DNA v002 dạng draft/CXM, registry Gold riêng với crop local, kết luận nghiên cứu và chỉ dẫn hiện hành; nhập classifier + Linux runtime kit cùng test.
- Không nhập 13 workflow thử nghiệm, script từng vòng, DNA v001 hay Body v005/v006; lịch sử đầy đủ ở tag. Bảo toàn các file Body/FACE009 và nội dung riêng đã có trên main.
- Chưa xác minh lại ảnh/asset, tỷ lệ R01–R12, native Blender hay kết quả IR08; không công nhận neutral identity, facial rig, hair system hoặc Head Master. Phê duyệt của chủ dự án cho đợt này chỉ áp dụng phạm vi chắt lọc và xóa nhánh đã lưu tag.

- v4.8 experimental batch: v4.7.2 curve fit (15 anchors + 73 heuristic samples), v4.7.3 eye preflight incomplete, v4.7.4 identity gate not accepted, v4.8 separate welded candidate. Numeric topology and body measurement gates pass; visible neck kink, no collision/Blender validation. Not production.
- v4.7.1: constrained X/Z sculpt with 15 manual photo anchors; RMSE 4.2501 → 2.2998 px (same set and camera); actual comparison render and mesh committed. Neck and body unchanged. Identity still not approved; v4.8 blocked.
- v4.8 preflight: read verified v4.7 OBJ and v4.4 body, measure neck sections; integration blocked pending actual visual acceptance and neck transition. No geometry changed.
- v4.7: 8 manual semantic 2D landmarks từ ảnh gốc; camera cố định khi shape fit, 10 vòng lặp chấp nhận, RMSE 3.945 → 1.190 px. Head candidate giữ topology v4.6, chưa duyệt identity, chưa nối cổ.
- v4.6.1: consolidation, import lịch sử văn bản nguyên byte, manifest 209 member, Drive bổ sung v4.5; không thay đổi mesh.
- v4.6: hm08 thật, crop đầu/cổ, fitting sơ bộ trên 600 điểm từ v4.4, candidate riêng; Actions build #2 thành công. Chưa duyệt identity.
- v4.5: kit tự tải/tách/fit, test fixture tổng hợp; nguồn tải bị chặn tại thời điểm phát hành.
- v4.4: làm mượt mesh v4.3, kit template; fallback full-body.
- v4.3: local facial topology prototype.
- v4.2: reference-based facial fitting prototype.
- v4.1: facial refinement prototype.
- v4.0: facial sculpt prototype.
- v3.0: anatomical body mesh.
- v2.0: human base mesh.
- v1.0: reconstruction dataset.

Các bản v1.0–v4.5 là snapshot nhập lại; không phải lịch sử commit nguyên bản. Xem README và QA theo từng phiên bản để phân biệt kết quả và giới hạn.
