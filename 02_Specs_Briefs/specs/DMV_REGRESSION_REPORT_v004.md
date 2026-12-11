# Báo cáo Regression (`v001` → `v002` → `v003` → `v004`)

> **Ngày kiểm toán:** `2026-12-09` (WP-07)

| Phiên bản | Bước tiến chính | Hồi quy / Lỗ hổng được phát hiện | Cách khắc phục ở phiên bản kế tiếp |
|---|---|---|---|
| **`v001`** | Khóa số đo lõi `165 / 92–58–94`, lưu bảng 2D `v005`, 4 pose chuẩn (`hip_tilt_hand_on_hip`) | Trộn 2D có tay/tóc (`CONF-01/02`), thiếu giao thức đo 3D chuẩn hóa | Chuyển sang `v002` (10 lớp DNA + tách Tech/Acceptance) |
| **`v002`** | Mở rộng 10 lớp DNA, tách Tech & Acceptance, xây script QA `v002` | **6 hồi quy (`REG-01`–`REG-06`)**: mất `neck/hand/foot`, mất pose `hip_tilt`, mâu thuẫn tay áo unitard (`CONF-09`), lỗi đo `underbust` tụt xuống `Z=110 cm`, lỗi `v002` mesh có `femur < tibia` (`1.234`) & `2,068` BVH overlaps | Chuyển sang `v003` (14 trường quản trị, 31 landmark, 205 mặt cắt, QA 10 lớp) + dựng mesh `v003` |
| **`v003`** | Dựng mesh `v003` đạt **`14 PASS / 0 FAIL`** (`165.00 / 92.03–57.97–94.00`, `0` BVH nghỉ, `0.0000` lem ngực, `crural 0.926`, unitard tay ngắn) | Chưa tách hẳn `Target Geometry` khỏi `Observed` `v002`, chưa có Silhouette Overlay thực, kiểm thử động học mới dừng ở `zero_area_faces == 0` | Chuyển sang **`v004`** (WP-01..07): chẩn đoán tách lỗi bone/protocol/mesh, 7 vùng Regional Atlas, Target Geometry + Silhouette Overlay thực, Identity Lock + Local Contract, và 6 chuỗi quét động học đo thể tích 3D + biến dạng cạnh |
| **`v004`** | Hoàn tất bộ đặc tả mục tiêu, khóa nhận diện & bằng chứng kiểm định động học thực | Còn **7 vấn đề mở** (ghi đầy đủ tại [`DMV_OPEN_ISSUES_v004.json`](DMV_OPEN_ISSUES_v004.json)): trôi thể tích `5.79%` khi cúi `70°`, giãn cạnh nách `> 6×` ở `120°`, BVH khi squat sâu, dáng nâng cực trên ngực & cổ tròn sát hơn theo overlay `v005` | Chờ Gon định hướng ưu tiên xử lý ở vòng mesh `v004` hoặc chốt `v003` để sang ghép Làn Đầu |
