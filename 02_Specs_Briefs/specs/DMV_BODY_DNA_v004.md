# DMV Body DNA `v004` — Anatomical Correction & Identity Lock

> **JSON máy đọc đồng bộ:** [`DMV_BODY_DNA_v004.json`](DMV_BODY_DNA_v004.json)  
> **Kế thừa & nâng cấp từ:** [`DMV_BODY_DNA_v003.md`](DMV_BODY_DNA_v003.md) *(giữ nguyên 10 lớp DNA + lược đồ 14 trường, chuyển từ ghi nhận hiện trạng sang hình học mục tiêu, khóa nhận diện và kiểm định động học thực chất)*.  
> **Phạm vi:** **Làn Thân (`Z < 1.360 m`)** — Vành đai cổ `Z ∈ [1.360, 1.390] m` đóng băng (`≤ 3 µm`).

---

## 1. Hệ thống 9 Hồ sơ & Bằng chứng Thực thi (`WP-01` – `WP-07`)

| Hạng mục | Tệp | Trạng thái & Bằng chứng |
|---|---|---|
| **1. Body DNA `v004`** | [`DMV_BODY_DNA_v004.md`](DMV_BODY_DNA_v004.md) / [`.json`](DMV_BODY_DNA_v004.json) | Khóa lõi `165 / 92–58–94`, tách bạch `Target` vs `Observed` vs `Verified` |
| **2. Chẩn đoán & Sửa giải phẫu (WP-01/02)** | [`DMV_WP01_WP02_DIAGNOSIS_AND_CORRECTION_v004.md`](DMV_WP01_WP02_DIAGNOSIS_AND_CORRECTION_v004.md) / [`.json`](DMV_WP01_WP02_DIAGNOSIS_AND_CORRECTION_v004.json) | Chứng minh lỗi `Femur 37.38 / Tibia 46.13` ở `v002` do đặt xương + kéo mesh gối quá cao (`52.98 cm`), đã sửa ở `v003` (`47.22 cm`, `crural 0.926`, giữ dáng chân dài) |
| **3. Regional Anatomy Atlas (WP-03)** | [`DMV_REGIONAL_ANATOMY_ATLAS_v004.md`](DMV_REGIONAL_ANATOMY_ATLAS_v004.md) / [`.json`](DMV_REGIONAL_ANATOMY_ATLAS_v004.json) | 7 vùng giải phẫu đào sâu **Muscular DNA** & **Soft Tissue DNA** |
| **4. Target Geometry Atlas (WP-04)** | [`DMV_TARGET_GEOMETRY_ATLAS_v004.json`](DMV_TARGET_GEOMETRY_ATLAS_v004.json) | Tách riêng hình học mục tiêu + định lượng độ bất định 2D (`±σ`) |
| **5. Geometry Deviation Map & Silhouette Overlay (WP-04)** | [`DMV_GEOMETRY_DEVIATION_MAP_v004.json`](DMV_GEOMETRY_DEVIATION_MAP_v004.json) + [`silhouette_overlay_v003_vs_v005.png`](../../../P1_DMV_Model/06_Archive/reviews_legacy/DMV_BODY_QUAD_BASELINE_v003/v004_qa/silhouette_overlay_v003_vs_v005.png) | Đã chạy thực tế trên Blender 5.3: **`RIGHT IoU = 0.771`**, **`FRONT IoU = 0.554`** |
| **6. Identity Lock Registry (WP-05)** | [`DMV_IDENTITY_LOCK_REGISTRY_v004.json`](DMV_IDENTITY_LOCK_REGISTRY_v004.json) | Phân 4 cấp: `IDENTITY_LOCK`, `ANATOMY_LOCK`, `PROPORTION_LOCK`, `DYNAMIC_FREEDOM` |
| **7. Local Geometry Contract (WP-05)** | [`DMV_LOCAL_GEOMETRY_CONTRACT_v004.json`](DMV_LOCAL_GEOMETRY_CONTRACT_v004.json) | Khóa vùng chỉnh sửa / bảo vệ / chuyển tiếp C¹ / kiểm tra hồi quy cho từng loại thao tác |
| **8. Kiểm định Động học Liên tục (WP-06)** | [`dynamic_validation_v004_report.json`](../../../P1_DMV_Model/06_Archive/reviews_legacy/DMV_BODY_QUAD_BASELINE_v003/v004_qa/dynamic_validation_v004_report.json) | 6 chuỗi quét liên tục đo **Thể tích 3D thực (`46.74 L ≈ 49.08 kg`)**, **Biến dạng kéo giãn cạnh**, **Suy giảm Aspect Ratio**, và **BVH** |
| **9. Regression & Open Issues (WP-07)** | [`DMV_REGRESSION_REPORT_v004.md`](DMV_REGRESSION_REPORT_v004.md) + [`DMV_OPEN_ISSUES_v004.json`](DMV_OPEN_ISSUES_v004.json) | Ghi nhận trung thực **7 vấn đề chưa giải quyết** (không che giấu) |

---

## 2. Điểm Nhấn Kiểm định Thực tế `v004` (Không báo PASS khi chưa đo)

- **Thể tích 3D thực (`Rest Volume`):** Mesh kín `DMV_BODY_QUAD_BASELINE_v003` có thể tích đo trực tiếp **`46.74 L`** — tương ứng khối lượng cơ thể người ~**`49.08 kg`** *(với khối lượng riêng sinh học `1.05 kg/L`)*, khớp tự nhiên với metadata khóa **`49 kg`**!
- **Bằng chứng WP-06 vượt xa `zero_area_faces == 0`:**
  - `Elbow_Flexion (45°–125°)` và `Hip_Tilt_Asymmetric`: trôi thể tích **`<= 0.17%`**, **`0`** giao cắt `BVH`.
  - **Phát hiện giới hạn thật của Linear Skinning (đưa vào Open Issues):**
    - Khi cúi gập thân cực độ **`70°`** (`SW-04`), thể tích thân trôi **`5.79%`** (vượt ngưỡng `3.0%`).
    - Khi giơ tay cực độ **`120°`** (`SW-01`/`SW-02`), cạnh vùng hố nách bị kéo giãn cục bộ **`6.38×–7.47×`** và phát sinh `486–524` cặp `BVH` (cần Pose-Corrective Shape Keys ở bước rig nâng cao).
    - Khi squat sâu `-85°/+95°` (`SW-05`), phát sinh `1,664` cặp `BVH` ở khe gấp đùi–bụng.
- **Đối chiếu Silhouette Overlay `v003` vs `v005` (`RIGHT IoU = 0.771`, `FRONT IoU = 0.554`):**
  - Trục đứng, cao độ ngực, độ võng lưng, đỉnh mông, cao độ gối, đường bắp chân và cổ chân khớp sát `v005`.
  - Các sai lệch hình khối còn lại cần chỉnh ở vòng tiếp theo (nếu anh yêu cầu): (1) nâng nhẹ cực trên bầu ngực cho đúng dáng đẩy tròn của `v005`, (2) thu hẹp cổ áo unitard thành cổ tròn sát chân cổ hơn, và (3) hạ nhẹ góc tay/thế đứng cho khớp hơn với `FRONT v005`.
