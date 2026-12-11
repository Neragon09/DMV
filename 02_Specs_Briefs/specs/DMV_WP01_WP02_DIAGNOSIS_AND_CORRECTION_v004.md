# Báo cáo Kiểm toán Dữ liệu (WP-01) & Chẩn đoán – Hiệu chỉnh Giải phẫu Chân (WP-02) (`v004`)

> **JSON máy đọc đồng bộ:** [`DMV_WP01_WP02_DIAGNOSIS_AND_CORRECTION_v004.json`](DMV_WP01_WP02_DIAGNOSIS_AND_CORRECTION_v004.json)  
> **Script chẩn đoán thực thi:** [`diagnose_v004_wp01_wp02.py`](../tools/diagnose_v004_wp01_wp02.py)

---

## 1. WP-01 — Rà soát Tính Nhất quán Toàn hệ thống (`v003` → `v004`)

- **`INT-01` (Đồng bộ Observed vs Target):** `DMV_LANDMARK_ATLAS_v003.json` và `DMV_CROSS_SECTION_ATLAS_v003.json` đang lưu giá trị quan sát từ `v002.blend`. Trong `v004`, mọi dữ liệu đo đều gắn rõ nhãn phiên bản quan sát (`OBS_V002` vs `OBS_V003`), còn hình học mục tiêu được tách riêng sang [`DMV_TARGET_GEOMETRY_ATLAS_v004.json`](DMV_TARGET_GEOMETRY_ATLAS_v004.json) (không dùng mesh chưa duyệt làm Ground Truth).
- **`INT-02` (Nâng cấp kiểm thử động học):** `ACCEPTANCE_v002` chỉ liệt kê 4 pose và mới kiểm tra `zero_area_faces`. Trong `v004` (WP-06), bổ sung kiểm thử quét góc liên tục đơn khớp & đa khớp, đo **độ trôi thể tích 3D thực (`signed tetrahedral volume`)**, **biến dạng kéo giãn cạnh (`edge strain`)** và **suy giảm chất lượng mặt lưới (`aspect ratio`)**.
- **`INT-03` (Hiệu chỉnh mục tiêu Crural Index không máy móc):** `v003` ghi dải người thật trung bình `[0.80, 0.88]` mà chưa xét dáng chân dài thời trang của DMV (`v005`). `v004` điều chỉnh mục tiêu hợp lý giải phẫu + bảo toàn nhận diện là **`[0.85, 0.94]`** (nghiêm ngặt `femur > tibia`, giữ trạng thái `CXM`).
- **`INT-04` (Đóng `CONF-09` / `CXM-08`):** Đã chốt unitard **tay ngắn** theo quyết định ngày 09/12/2026 của Gon và đồng bộ vào mesh `v003`.

---

## 2. WP-02 — Chẩn đoán Nguyên nhân Bất thường `Femur 37.38 cm / Tibia 46.13 cm`

Phân tách 3 nguồn nguyên nhân bằng phép đo thực tế trên Blender 5.3:
1. **Lỗi giao thức đo — LOẠI TRỪ:** Đo khoảng cách Euclid 3D (`37.38 / 46.13 = 1.234`) và chiếu trục đứng `ΔZ` (`37.20 / 46.00 = 1.237`) khớp nhau trong sai số `0.3%`.
2. **Lỗi đặt khớp hông & cổ chân — LOẠI TRỪ:** Ở `v002`, `thigh_l` ở `Z = 90.18 cm` (`54.7%` chiều cao, phù hợp dáng chân dài DMV) và `foot_l` ở `Z = 6.98 cm` (`4.2%`, khớp mắt cá giải phẫu).
3. **Lỗi Bone + Kéo giãn Mesh gối — XÁC NHẬN NGUYÊN NHÂN CHÍNH:** Khớp gối `calf_l` và dải lưới quanh gối bị đẩy lên quá cao tới **`Z = 52.98 cm` (`32.1%` chiều cao)** khi kéo dài chân ở vòng dựng trước, gây đảo ngược giải phẫu (`femur < tibia`).

### Bảng Đối chiếu Giải phẫu Trước (`v002`) và Sau Hiệu chỉnh (`v003`)

| Chỉ số giải phẫu | Trước (`v002` Observed) | Sau (`v003` Observed) | Đánh giá giải phẫu & Nhận diện DMV |
|---|---:|---:|---|
| Chiều cao sau Subsurf | `164.76 cm` | **`165.00 cm`** | Khớp tuyệt đối mục tiêu khóa `165.0 cm` |
| Vòng eo (`MP-02`) | `58.87 cm` | **`57.97 cm`** | Khớp mục tiêu khóa `58.0 ± 0.50 cm` |
| Tâm khớp hông `thigh_l` (Z) | `90.18 cm` | **`90.42 cm`** | Bảo toàn tỷ lệ hông cao & dáng chân dài |
| Tâm khớp gối `calf_l` (Z) | `52.98 cm` *(quá cao)* | **`47.22 cm`** (`28.6%`) | Khớp cao độ gối tự nhiên & `v005` (`47–49.5 cm`) |
| Tâm cổ chân `foot_l` (Z) | `6.98 cm` | **`7.24 cm`** (`4.4%`) | Chuẩn mắt cá giải phẫu |
| Chiều dài `Femur` / `Tibia` | `37.38` / `46.13 cm` | **`43.36`** / **`40.13 cm`** | Hết đảo ngược (`femur > tibia`) |
| **Crural Index (`Tibia/Femur`)** | `1.234` *(bất thường)* | **`0.926`** | Đạt giải phẫu mà **không làm ngắn bắp chân DMV** |
| Lem trọng số tay vào ngực (`MP-07`) | `0.1887` | **`0.0000`** | Triệt tiêu hoàn toàn |
| Giao cắt da–vải `BVH` (nghỉ) | `2,068` | **`0`** | Triệt tiêu hoàn toàn |
