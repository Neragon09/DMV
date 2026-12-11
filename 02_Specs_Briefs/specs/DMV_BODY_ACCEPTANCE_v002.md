# DMV Body Acceptance Standard (`v002`)

> **Tài liệu song song (JSON máy đọc):** [`DMV_BODY_ACCEPTANCE_v002.json`](DMV_BODY_ACCEPTANCE_v002.json)  
> **Bộ kiểm định tự động thực thi:** [`audit_dmv_body_dna_v002.py`](../tools/audit_dmv_body_dna_v002.py)  
> **Phạm vi:** Tiêu chuẩn nghiệm thu định lượng và cổng phê duyệt cho **Làn Thân (`Z < 1.36 m`)** — tách biệt hoàn toàn với định nghĩa giải phẫu ([`DMV_BODY_DNA_v002.md`](DMV_BODY_DNA_v002.md)) và tiêu chuẩn kỹ thuật ([`DMV_BODY_TECH_STANDARD_v002.md`](DMV_BODY_TECH_STANDARD_v002.md)).

---

## 1. Nguyên tắc Cầm cân Nảy mực (Verdict Governance)

1. **Không có bằng chứng thực thi — CẤM báo `PASS`:** Mọi kết luận `PASS` bắt buộc dựa trên tệp JSON do `audit_dmv_body_dna_v002.py` chạy trực tiếp trên đúng tệp `.blend` ứng viên **và** việc mở xem trực tiếp ảnh render bằng `read_file`. Cổng nào chưa chạy phải ghi rõ `NOT_EXECUTED`.
2. **Cô lập tuyệt đối các chỉ số `CXM`:** Mọi thông số mang trạng thái `CXM` hoặc `CXM_PROVISIONAL_BUILD_TARGET` (như vòng chân ngực `73–77 cm`, rộng vai, chiều dài đũng, tỷ số tiết diện `W/D`) được đo và đối chiếu theo dải tạm thời nhưng **không bao giờ** tự động nâng cấp thành `LOCKED PASS` nếu chưa có xác nhận của Gon.
3. **Trung thực với sai lỗi vi mô:** Nếu kiểm tra BVH phát hiện tiếp xúc/giao cắt vi mô giữa da và vải (dù mắt thường không thấy lộ xuyên), báo cáo phải ghi trung thực số cặp giao cắt và đánh **`FAIL`** ở cổng nghiêm ngặt thay vì giấu lỗi.

---

## 2. Ánh xạ 5 Trụ cột Chất lượng vào 7 Cổng Nghiệm thu

| Trụ cột | Cổng Kiểm định Ánh xạ |
|---|---|
| **Identity** | `G1_PROPORTION` (`WHR`, `WBR`), `G2_LANDMARKS_AND_CROSS_SECTION`, `G6_VISUAL_QA` (đối chiếu 5 góc với `v005`) |
| **Anatomy** | `G2_LANDMARKS_AND_CROSS_SECTION` (cao độ mốc Z & tiết diện W/D), `G4_SKELETAL_AND_WEIGHTS` (đối xứng xương & chống kéo ngực), `G6_VISUAL_QA` (zoom 4×–6×) |
| **Proportion** | `G1_PROPORTION` (165 cm, 92–58–94 cm đã khóa + theo dõi `CXM`) |
| **Topology** | `G3_TOPOLOGY` (100% Quad, 0 tris/ngons/non-manifold/poles ≥ 6, ≥ 97% Valence-4, đối chiếu `.obj`) |
| **Deformation** | `G4_SKELETAL_AND_WEIGHTS`, `G5_CLEARANCE_AND_DEFORMATION` (stress test 4 pose + BVH), `G6_VISUAL_QA` |

---

## 3. Bảng Ngưỡng Định lượng các Cổng Tự động (`G1` – `G5`)

### Cổng `G1_PROPORTION` (Giao thức `M1`, `M2`, `M3`)
| Chỉ số | Phân loại | Giá trị chuẩn / Dải | Sai số cho phép | Điều kiện `PASS` |
|---|---|---|---|---|
| Chiều cao tổng (`height_cm`) | `LOCKED` | `165.0 cm` | `± 0.20 cm` | Trong `[164.80, 165.20]` |
| Vòng ngực (`bust_cm`) | `LOCKED` | `92.0 cm` | `± 0.50 cm` | Trong `[91.50, 92.50]` |
| Vòng eo (`waist_cm`) | `LOCKED` | `58.0 cm` | `± 0.50 cm` | Trong `[57.50, 58.50]` |
| Vòng mông (`hip_cm`) | `LOCKED` | `94.0 cm` | `± 0.50 cm` | Trong `[93.50, 94.50]` |
| Tỷ số `WHR` (Eo/Mông) | `LOCKED` | `0.617` | `± 0.010` | Trong `[0.607, 0.627]` |
| Tỷ số `WBR` (Eo/Ngực) | `LOCKED` | `0.630` | `± 0.010` | Trong `[0.620, 0.640]` |
| Vòng chân ngực (`underbust_cm`) | `CXM_PROVISIONAL` | `[73.0, 77.0] cm` | Theo dõi `CXM` | Ghi nhận `CXM_IN_RANGE` / `CXM_OUT_OF_RANGE` |
| Rộng vai (`shoulder_width_cm`) | `CXM_PROVISIONAL` | `[35.0, 38.5] cm` | Theo dõi `CXM` | Ghi nhận `CXM_IN_RANGE` / `CXM_OUT_OF_RANGE` |
| Chiều dài đũng (`inseam_cm`) | `CXM_PROVISIONAL` | `[74.5, 79.0] cm` | Theo dõi `CXM` | Ghi nhận `CXM_IN_RANGE` / `CXM_OUT_OF_RANGE` |

### Cổng `G2_LANDMARKS_AND_CROSS_SECTION` (Giao thức `M3`, `M4`)
- **Hard checks:** Thứ tự cao độ giải phẫu nghiêm ngặt `hip_z < waist_z < underbust_z < bust_z`, với `bust_z ∈ [117, 126] cm`, `waist_z ∈ [101, 112] cm`, `hip_z ∈ [82, 98] cm`.
- **CXM tracked:** Tỷ số rộng/sâu tiết diện ngang (`W/D`) tại ngực (`[1.05, 1.35]`), eo (`[1.15, 1.45]`), mông (`[1.20, 1.55]`).

### Cổng `G3_TOPOLOGY`
- `Body` (và `Unitard` nếu có): **`100.0%` Quad**, **`0` triangles**, **`0` n-gons**, **`0` non-manifold edges**, **`0` zero-area faces**, **Valence-4 `>= 97.0%`**, **`0` cực bậc `>= 6`**.
- Nếu truyền thêm `--obj`: tệp `.obj` xuất ra cũng phải đạt **`100.0%` Quad**.

### Cổng `G4_SKELETAL_AND_WEIGHTS`
- Đúng **`53` xương** (`game_engine`).
- Đối xứng xương trái/phải **`<= 0.5 mm` (`0.0005 m`)**.
- Trọng số lem của `upperarm_l + upperarm_r` trên vùng ngực giữa **`<= 0.01`**.
- Vành đai cổ `Z ∈ [1.36, 1.39] m` tồn tại nguyên vẹn; nếu truyền tệp `.blend` tham chiếu biên cổ, độ lệch tối đa **`<= 3 µm` (`0.000003 m`)**.

### Cổng `G5_CLEARANCE_AND_DEFORMATION` (Giao thức `M5`, `M6`)
- **`0` mặt diện tích bằng 0** (`< 1e-10 m²`) ở cả tư thế nghỉ và khi chạy `--run-poses` qua 4 tư thế chuẩn (`Arms_Raised_80deg`, `Elbow_Bend_90deg`, `Forward_Bend_45deg`, `Squat_Hip65_Knee75`).
- **BVH Clearance (da–vải):** Ngưỡng nghiêm ngặt `= 0` cặp giao cắt. Mọi giá trị `> 0` phải bị báo **`FAIL`** trung thực cùng vị trí/số cặp giao cắt để đưa vào Defect Ledger.

---

## 4. Cổng Kiểm định Trực quan (`G6`) & Phê duyệt của Gon (`G7`)

- **Cổng `G6_VISUAL_QA` (Độc lập bởi `qa-reviewer`):** Mở xem trực tiếp `five_views.png`, `anatomy_closeups.png`, `deformation_4poses.png` theo [`.agents/skills/visual-qa/SKILL.md`](../../../.agents/skills/visual-qa/SKILL.md), đối chiếu với `DMV_body_turnaround_5views_v005.png` và `DMV_unitard_gray_ghost_mannequin.jpg` (tiêu chí nhận diện khuôn mặt/tóc `Z > 1.39 m` được loại trừ khỏi phạm vi Làn Thân).
- **Cổng `G7_GON_SIGN_OFF`:** Chỉ khi Gon xem trực tiếp và phê duyệt rõ ràng thì `archivist` mới được phép nâng trạng thái tài sản sang `P<N>_<Project>/05_Approved/` hoặc `02_Masters/`.
