# DMV Body DNA `v003` — Deep Geometric & Anatomical Specification

> **JSON máy đọc đồng bộ:** [`DMV_BODY_DNA_v003.json`](DMV_BODY_DNA_v003.json)  
> **Thay thế:** [`DMV_BODY_DNA_v002.md`](DMV_BODY_DNA_v002.md) *(giữ lại để truy nguyên)*  
> **Phạm vi:** **Làn Thân (`Z < 1.360 m`)** — loại trừ Làn Đầu (`Z > 1.390 m`); vành đai cổ `1.360–1.390 m` đóng băng (`≤ 3 µm`).  
> **Nguyên tắc phân tách kiến trúc:**
> - **Body DNA (`v003` — tệp này):** Thuần hình học, giải phẫu, động học và nhận diện da.
> - **Technical Implementation Standard:** [`DMV_BODY_TECH_STANDARD_v002.md`](DMV_BODY_TECH_STANDARD_v002.md) *(modifier, topology, Cycles BSDF shader, xuất tệp)*.
> - **Acceptance Standard:** [`DMV_BODY_ACCEPTANCE_v002.md`](DMV_BODY_ACCEPTANCE_v002.md) *(ngưỡng nghiệm thu & cổng phê duyệt Gon)*.

---

## 1. Bản đồ Bộ Hồ sơ `v003` (9 Đầu ra Liên kết)

| Đầu ra | Tệp | Vai trò |
|---|---|---|
| **1–2. Body DNA `v003`** | [`DMV_BODY_DNA_v003.md`](DMV_BODY_DNA_v003.md) / [`.json`](DMV_BODY_DNA_v003.json) | 10 lớp giải phẫu sâu, quản trị **14 trường/thuộc tính** |
| **3. 3D Landmark Atlas (WP-03)** | [`DMV_LANDMARK_ATLAS_v003.json`](DMV_LANDMARK_ATLAS_v003.json) | **31 mốc 3D** (khớp xương + cực trị bề mặt) trích xuất làm `observed_value` |
| **4. Cross-Section Atlas (WP-04)** | [`DMV_CROSS_SECTION_ATLAS_v003.json`](DMV_CROSS_SECTION_ATLAS_v003.json) | **205 mặt cắt liên tục** (`10 mm` cơ sở / `5 mm` vùng phức tạp), tách 5 bộ phận (`TORSO`, `ARM_L/R`, `LEG_L/R`) |
| **5. Measurement Protocol (WP-02)** | [`DMV_MEASUREMENT_PROTOCOL_v003.md`](DMV_MEASUREMENT_PROTOCOL_v003.md) / [`.json`](DMV_MEASUREMENT_PROTOCOL_v003.json) | 9 giao thức đo tái lập `MP-01`–`MP-09`, khóa hệ tọa độ & trạng thái lưới |
| **6. Data Conflict Ledger (WP-01)** | [`DMV_DATA_CONFLICT_LEDGER_v003.json`](DMV_DATA_CONFLICT_LEDGER_v003.json) | Sổ ghi nhận & xử lý **10 mâu thuẫn** (`CONF-01`–`CONF-10`) |
| **7. CXM Register** | [`DMV_CXM_REGISTER_v003.json`](DMV_CXM_REGISTER_v003.json) | **11 hạng mục `CXM`** chưa được phép coi là Ground Truth |
| **8. Regression Audit (WP-01)** | [`DMV_REGRESSION_AUDIT_v001_v002_to_v003.md`](DMV_REGRESSION_AUDIT_v001_v002_to_v003.md) / [`.json`](DMV_REGRESSION_AUDIT_v001_v002_to_v003.json) | Kiểm toán 6 hồi quy `REG-01`–`REG-06` từ `v001` → `v002` và khắc phục ở `v003` |
| **9. Trình QA tự động (WP-11)** | [`audit_dmv_body_dna_v003.py`](../tools/audit_dmv_body_dna_v003.py) | Kiểm định cả 10 lớp DNA, xuất riêng `PASS`, `FAIL`, `NOT_TESTED`, `CXM` |

---

## 2. Quy chuẩn Quản trị Dữ liệu 14 Trường

Mọi thuộc tính trong [`DMV_BODY_DNA_v003.json`](DMV_BODY_DNA_v003.json) đều quản trị đủ 14 trường: `attribute_id`, `anatomical_definition`, `target_value`, `observed_value`, `unit`, `coordinate_system`, `measurement_method`, `source_reference`, `source_reliability`, `design_lock_status`, `tolerance`, `verification_status`, `dependencies`, `evidence`.

> **Quy tắc cấm đánh tráo:** **`Target Value`** (mục tiêu thiết kế), **`Observed Value`** (đo trên mesh hiện tại `DMV_BODY_QUAD_BASELINE_v002.blend`), và **`Verified Value`** (Ground Truth đã xác minh) **tuyệt đối không dùng thay thế cho nhau**. Toàn bộ 31 landmark và 205 mặt cắt trích xuất từ mesh `v002` đều gắn nhãn **`OBSERVED_FROM_V002_MESH_NOT_GROUND_TRUTH`**.

---

## 3. Tóm tắt 10 Lớp DNA Đào sâu (Không thêm lớp hình thức)

### Lớp 01 — Anthropometry & Body Proportion (`L01`)
- **Thông số lõi đã khóa (`T1`, giữ nguyên tuyệt đối):** Chiều cao **`165.0 ± 0.20 cm`**, Cân nặng **`49.0 kg`** *(metadata)*, Ba vòng **`92.0 – 58.0 – 94.0 cm`** (`± 0.50 cm`), `WHR = 0.617 ± 0.010`, `WBR = 0.630 ± 0.010`.
- **Khôi phục hồi quy `REG-01` từ `v001`:** Đã khôi phục đầy đủ `ANT-10` vòng cổ (`29–32 cm`), `ANT-11` chiều dài bàn tay (`15–17 cm`) & bàn chân (`22–24 cm`), cùng toàn bộ vòng chi phụ (`ANT-12`) dưới trạng thái **`CXM`**.
- **Vòng chân ngực (`ANT-04`):** `73–77 cm` *(tạm dựng `74.5 cm`)* giữ nguyên **`PROVISIONAL_BUILD_ASSUMPTION / CXM`**, đo bằng giao thức **`MP-03`** tại đúng nếp IMF (`Z ∈ [111.5, 116.0] cm`).

### Lớp 02 — 3D Anatomical Landmark DNA (`L02` — WP-03)
- Quản lý **31 landmark 3D** (`LM-01`–`LM-18L/R`) trong [`DMV_LANDMARK_ATLAS_v003.json`](DMV_LANDMARK_ATLAS_v003.json), nối giữa khớp xương (`neck_01`, `clavicle`, `upperarm`, `lowerarm`, `hand`, `spine_01`, `pelvis`, `thigh`, `calf`, `foot`) và cực trị bề mặt (`suprasternal`, `bust_apex`, `IMF`, `waist_indent`, `outer_hip`, `gluteal_apex`, `crotch`, `heel`).
- **Phát hiện giải phẫu quan trọng từ dữ liệu thực đo `v002`:** `biacromial_joint_span = 27.68 cm`, `clavicle_elevation = -8.42°`, `bust_apex_inter_distance = 20.90 cm`, **NHƯNG** `femur = 37.38 cm` ngắn hơn `tibia = 46.13 cm` (`crural_index = 1.234` so với chuẩn tự nhiên nữ `0.80–0.88`) — đã gắn cờ **`CXM-03`** để chỉnh ở bản mesh `v003`.

### Lớp 03 — Skeletal DNA (`L03` — WP-05)
- Đối xứng khớp trái/phải **`<= 0.50 mm`** (`LOCKED`); xương đòn nghiêng mềm `-12°..-3°` (`CXM`); lồng ngực dưới thon vào eo (`giảm 15–19 cm`); độ võng thắt lưng & nghiêng chậu trước tự nhiên (`10°–15°`, `CXM`); chuẩn hóa tỷ lệ đùi–cẳng chân (`SKL-05`).

### Lớp 04 — Muscular DNA (`L04` — WP-06)
- Phân vùng cơ mật độ thấp kiểu hình nữ mảnh `49 kg`: vai/cánh tay thon không u bắp (`MUS-01`), thành bụng phẳng nhẹ đường `linea alba` & rãnh sống lưng sạch (`MUS-02`), mông nâng săn + đùi mượt + bắp chân thon vuốt vào gân Achilles (`MUS-03`).

### Lớp 05 — Soft Tissue DNA (`L05` — WP-07)
- Phân vùng mô mỡ dưới da & tuyến vú: bầu ngực đặt cao tròn đầy hướng trước (`92 cm`, không bè nách — `SFT-01`), hông–mông đỉnh kép không lõm hông (*violin-free*, `94 cm` — `SFT-02`), đệm đùi trong tạo khe đùi cao thanh mảnh không tự chạm (`SFT-03`).

### Lớp 06 — Cross-Sectional Geometry DNA (`L06` — WP-04)
- **205 mặt cắt liên tục** (`Z = 10..1360 mm`, bước `10 mm` cơ sở / `5 mm` tại 6 vùng phức tạp) trong [`DMV_CROSS_SECTION_ATLAS_v003.json`](DMV_CROSS_SECTION_ATLAS_v003.json), tách riêng 5 bộ phận (`TORSO`, `ARM_L`, `ARM_R`, `LEG_L`, `LEG_R`), lưu đủ `contour_2d_mm`, `width`, `depth`, `perimeter`, `area`, `centroid`, `curvature` và `asymmetry`.
- Khôi phục tham chiếu 2D `v005` (`CS-02`) có gắn nhãn che khuất tay áo & tóc (`CONF-01/02`).

### Lớp 07 — Surface Morphology DNA (`L07` — WP-08)
- Nổi khối xương đòn & hõm ức mềm mại (`SRF-01`), bàn tay/ngón tay & bàn chân trần thanh mảnh chạm phẳng `Z=0` (`SRF-02`), quy tắc Step 3 chưa gắn lắc chân bạc và tạm hoãn hình xăm bướm + *"chiếc Vy"* (`SRF-03`, `LOCKED_FOR_STEP3`).

### Lớp 08 — Biomechanical DNA (`L08` — WP-09 Kinematics)
- Đặc tả giới hạn ROM theo **từng khớp & từng trục xoay** (`glenohumeral`, `clavicle`, `elbow`, `wrist`, `thoracolumbar`, `hip`, `knee`, `ankle` — `BIO-01`).
- Quy luật phối hợp khớp (`BIO-02`): nhịp vai–xương đòn (`0.25–0.33` khi giơ tay `> 60°`), nhịp thắt lưng–chậu khi cúi `> 35°`, nghiêng hông đối xứng thắt lưng.
- Cách ly cơ học ngực–tay (`BIO-03`): đỉnh thuần thân vùng ngực giữa có trọng số `upperarm <= 0.01` đo theo **`MP-07`**.

### Lớp 09 — Dynamic Deformation DNA (`L09` — WP-09 Tissue Mechanics)
- Bảo toàn thể tích cục bộ & nén mô khi gập khớp (`DYN-01`, `0` mặt diện tích bằng 0), phản ứng trọng lực có hướng của mô ngực/mông (`DYN-02`), và **5 tư thế kiểm thử chuẩn** (`DYN-03`, đã khôi phục **`Hip_Tilt_Hand_On_Hip`** theo `REG-02`).

### Lớp 10 — Skin Identity DNA (`L10` — WP-10)
- Tách hoàn toàn khỏi tham số shader Cycles BSDF (đẩy về Technical Standard): định nghĩa sắc da nền Đông Á sáng ấm ngà–đào (`SKN-01`), bản đồ phân vùng sắc độ sinh lý (ửng hồng nhẹ ở xương đòn/khuỷu/gối/đầu ngón — `SKN-02`), cấu trúc lỗ chân lông mịn tuổi ~25 (`SKN-03`), và hợp đồng liên tục màu da cổ với Làn Đầu (`Delta E < 2.0` qua dải `Z = 1.36–1.39 m` — `SKN-04`).
