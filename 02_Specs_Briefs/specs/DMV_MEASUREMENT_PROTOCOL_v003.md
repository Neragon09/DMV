# DMV Measurement Protocol Standard (`v003` — WP-02)

> **JSON máy đọc đồng bộ:** [`DMV_MEASUREMENT_PROTOCOL_v003.json`](DMV_MEASUREMENT_PROTOCOL_v003.json)  
> **Phạm vi:** Tiêu chuẩn tái lập phép đo duy nhất cho toàn bộ `DMV Body DNA v003`, 3D Landmark Atlas, Cross-sectional Geometry Atlas và trình QA tự động (`audit_dmv_body_dna_v003.py`).

---

## 1. Hệ tọa độ & Tư thế Đo chuẩn

- **Hệ tọa độ (`DMV_WORLD_METRIC_ZUP_YNEG_FRONT`):**
  - Hệ trục vuông góc tay phải (Blender World Space), đơn vị thế giới **`m`**.
  - `+X`: Trái giải phẫu của nhân vật | `-X`: Phải giải phẫu.
  - `-Y`: Mặt trước (**Anterior**) | `+Y`: Mặt sau (**Posterior**).
  - `+Z`: Hướng lên (**Superior**); **mặt sàn `Z = 0.0000 m`** được chuẩn hóa theo đỉnh thấp nhất bàn chân trần (`min_z(Body)`).
  - Đơn vị báo cáo: nhân trắc (`cm`), bước cắt & độ hở (`mm`), diện tích mặt cắt (`cm²`), góc khớp (`deg`), bất đối xứng (`mm` & `%`).
- **Tư thế đo chuẩn (`DMV_NEUTRAL_STANDING_REST`):** Đứng thẳng chân trần, toàn bộ xương Armature ở góc xoay `0°`, hai tay buông tự nhiên, đã `Apply Scale`, **chỉ đo trên lưới `Body`** (không đo gộp trang phục/tóc).
- **Trạng thái lưới đánh giá (khắc phục lỗi `REG-04` của `v002`):**
  - `FINAL_EVALUATED_MESH`: Lưới sau toàn bộ modifier (`Armature + CorrectiveSmooth + Subdivision`) — dùng đo chiều cao cuối (`MP-01`) và `BVH` (`MP-08`).
  - `PRE_SUBSURF_DEFORMED`: Lưới sau `Armature + CorrectiveSmooth` (tạm bỏ qua `Subdivision` trong bộ nhớ để giữ chỉ số đỉnh 1:1 với vertex group xương) — dùng đo vòng thuần thân (`MP-02`), chân ngực (`MP-03`) và cắt lát tách bộ phận (`MP-04`).
  - `BASE_CAGE_MESH`: Lưới gốc `obj.data` — dùng kiểm định 100% Quad, Valence-4, cực và trọng số (`MP-07`).

---

## 2. Danh mục 9 Giao thức Đo chuẩn (`MP-01` – `MP-09`)

| Mã giao thức | Tên phép đo | Trạng thái lưới | Tóm tắt thuật toán tái lập |
|---|---|---|---|
| **`MP-01`** | Chiều cao đứng chân trần | `FINAL_EVALUATED_MESH` *(kèm đối chiếu `PRE_SUBSURF`)* | `(max_z - min_z) × 100.0` (cm); chuẩn hóa sàn `z_floor = min_z`. |
| **`MP-02`** | Vòng đo thuần thân (`Convex Hull`) | `PRE_SUBSURF_DEFORMED` | Lọc bỏ đỉnh có nhóm xương chính thuộc tay/ngón/đầu; cắt cạnh-mặt phẳng ngang `Z`; tính chu vi bao lồi 2D (`bust` max `[117–126]`, `waist` min `[101–112]`, `hip` max `[82–98]` cm). |
| **`MP-03`** | Vòng chân ngực tại nếp IMF | `PRE_SUBSURF_DEFORMED` | Tìm `bust_apex_z` trước; chỉ quét dưới đỉnh ngực `[bust_z - 7.5, bust_z - 4.0]` cm (kẹp cứng `[111.5, 116.0]` cm, **không tụt xuống eo `Z ≤ 110.5` cm**); lấy điểm gãy thu vào phía trước của đáy ngực. |
| **`MP-04`** | Atlas mặt cắt liên tục tách bộ phận | `PRE_SUBSURF_DEFORMED` | Bước cơ sở **`10 mm`** (`Z = 10..1360 mm`), tăng mật độ **`5 mm`** tại 6 vùng phức tạp (cổ chân, gối, đũng–mông–hông, eo, chân ngực–ngực, xương đòn–biên cổ). Tách 5 bộ phận (`TORSO`, `ARM_L`, `ARM_R`, `LEG_L`, `LEG_R`) để không bao giờ gộp nhầm thân + tay hoặc 2 đùi; xuất `contour`, `width`, `depth`, `perimeter`, `area`, `centroid`, `curvature`, `asymmetry`. |
| **`MP-05`** | Trích xuất 3D Landmark | `FINAL_EVALUATED_MESH` + Armature | Trích xuất XYZ chuẩn hóa theo sàn từ khớp xương & cực trị bề mặt. **Bắt buộc lưu là `observed_value`**, không bao giờ tự ghi đè thành Ground Truth. |
| **`MP-06`** | Khoảng cách tuyến tính & góc trục | `FINAL_EVALUATED_MESH` + Armature | Khoảng cách Euclid / chiếu trục giữa các landmark (rộng vai bideltoid & biacromial, inseam, góc nghiêng xương đòn, tỷ lệ đùi/cẳng chân). |
| **`MP-07`** | Kiểm tra lem trọng số cánh tay vào ngực | `BASE_CAGE_MESH` | Lọc **thuần đỉnh nhóm xương thân** trong vùng ngực giữa (`Z ∈ [1.10, 1.26] m`, `Y < -0.02 m`, `|X| < 0.11 m`), kiểm tra `max(upperarm_l + upperarm_r) <= 0.01`. |
| **`MP-08`** | Kiểm tra độ hở da–vải (`BVH`) | `FINAL_EVALUATED_MESH` | Xây `BVHTree` tam giác hóa trong bộ nhớ cho `Body` và `Unitard`, đếm trung thực số cặp giao cắt. |
| **`MP-09`** | Stress-test 5 tư thế động học | `FINAL_EVALUATED_MESH` *(tạm thời, không lưu file)* | Chạy 5 pose chuẩn (`Arms_Raised_80deg`, `Elbow_Bend_90deg`, `Hip_Tilt_Hand_On_Hip`, `Forward_Bend_45deg`, `Squat_Hip65_Knee75`), đếm mặt diện tích bằng 0 và giao cắt BVH. |
