# DMV — Hồ sơ Model Master, Trạng thái & Bộ công cụ Hiện hành

> Chuẩn tham chiếu hiện hành: [references/INDEX.md](01_References/INDEX.md). Thứ tự nhận diện và vai trò ảnh lấy từ INDEX; chỉ dẫn nguồn cũ trái INDEX được thay thế. Báo cáo thử nghiệm giữ nguyên nguồn, kết quả và trạng thái QA lịch sử.

> Tài liệu hợp nhất duy nhất cho người mẫu chuẩn **DMV** trong `P1_DMV_Model/` (`trjumph_project`).  
> Mọi tài liệu/lịch sử các vòng thử nghiệm cũ (`v001`–`v392`, `EXP-001`) và sản phẩm review đã được gom về [`06_Archive/DMV_Reviews_And_Archive/`](06_Archive/DMV_Reviews_And_Archive/).

<a id="dmv-four-file-architecture"></a>
## Kiến trúc nguồn DMV: bốn file chính

Đây là nguồn chuẩn duy nhất về cách chia file thiết kế DMV. Một cấu hình nhân vật gồm **Full DMV, Body, Head không tóc và Hair**. Các tên dưới đây là mẫu đặt tên theo vai trò và phiên bản, không xác nhận asset đã được tạo hoặc nghiệm thu.

| File chính | Nội dung và nơi chỉnh sửa |
|---|---|
| **Full DMV** — `DMV_FULL_vNNN.blend` | File lắp ráp: liên kết Body + Head + Hair, quản lý cảnh, camera, đèn và điều khiển sử dụng/tạo dáng của tổ hợp. Dùng để kiểm tích hợp, render và xuất nhân vật đầy đủ. |
| **Body** — `DMV_BODY_vNNN.blend` | Nguồn thân, tay, chân, rig cơ thể và vùng nối cổ theo hợp đồng tích hợp. Mô-đun Body không mang một bản đầu hoặc tóc hiển thị thứ hai khi lắp vào Full. |
| **Head không tóc** — `DMV_HEAD_vNNN.blend` | Nguồn đầu–mặt, da đầu giải phẫu, mắt, mí, mi, chân mày, hàm, môi, răng, lưỡi/khoang miệng và rig/điều khiển mặt. Không chứa kiểu tóc trên đầu. |
| **Hair** — `DMV_HAIR_vNNN.blend` | Nguồn kiểu tóc: sợi/khối tóc, bề mặt gắn tóc phục vụ groom, vật liệu và điều khiển tóc. Đổi kiểu tóc bằng thành phần Hair tương thích, giữ hình dạng và nhận diện Head. |

**Full là nơi lắp ráp, không phải bản sao thứ tư để chỉnh hình học độc lập.** Sửa hình học, vật liệu, rest rig, trọng số và morph tại file thành phần sở hữu chúng; Full dùng liên kết tới phiên bản cụ thể của ba nguồn. Sau khi nguồn thay đổi phải nạp lại liên kết và kiểm lại tổ hợp. Pose/action và override cần cho sử dụng được quản lý ở Full; thay đổi cấu trúc nguồn quay về file thành phần.

Bốn file là bốn vai trò nguồn chính của một cấu hình, không giới hạn toàn workspace chỉ có bốn tệp. Các phiên bản, kiểu tóc khác, trang phục, script, texture, ảnh review và bản xuất là tài sản liên quan. Mesh ghép/weld, bake hoặc bản đóng gói tự chứa để render/xuất chỉ là kết quả dẫn xuất có thể tái tạo từ ba nguồn; không sửa chúng thành một nguồn cạnh tranh với Body/Head/Hair.

Quy ước không tự cắt/đổi tên các file cũ, không làm các rig tự tương thích và không phê duyệt Full, tóc hoặc Master. Asset nguồn/intake còn chứa cả đầu–thân phải được phân biệt với mô-đun đã tách và kiểm đạt. Giao diện cổ, bind/pose, biểu cảm, tóc bám đầu và phụ tải phải được kiểm trên tổ hợp thực trước nghiệm thu. Quy trình liên kết, nạp lại và tạo bản dẫn xuất nằm tại [skill Blender — lắp ghép DMV](../.agents/skills/blender-garment-3d/SKILL.md#dmv-linked-assembly-workflow).

---

## 1. Nhận diện & Hồ sơ Số đo Chuẩn (`v002`)

- **Con trỏ hiện hành:** [`DMV_profile_current.json`](DMV_profile_current.json)
- **Hồ sơ chi tiết:** [`DMV_profile_v002.json`](DMV_profile_v002.json)
- **Đặc tả đầu–mặt–tóc tập trung:** [Head DNA v002](02_Specs_Briefs/specs/head/DMV_HEAD_DNA_v002.md); [JSON dữ liệu nghiên cứu](02_Specs_Briefs/specs/head/DMV_HEAD_DNA_v002.json) (draft/CXM, chưa duyệt Head Master). Cấu hình `WORKLOAD.json`, `STATUS.json` và helper cần dùng nằm cùng thư mục `specs/head/`; các thư mục điều phối theo tên agent đã được rút khỏi luồng hiện hành.
- **Hồ sơ ảnh tham chiếu chuẩn:** [`references/INDEX.md`](01_References/INDEX.md) *(đã hợp nhất toàn bộ ảnh gốc nhận diện `01_original_references/`, bộ pose `02_pose_references/` và các bảng tổng hợp `03_reference_sheets/`)*
- **Ảnh gốc nhận diện lõi (đã duyệt):** Ưu tiên **#1** [`references/01_original_references/DMV_face_origin_06_night_front_crop.png`](01_References/01_original_references/DMV_face_origin_06_night_front_crop.png); ưu tiên **#2** [`references/01_original_references/DMV_face_origin_01_corset.jpg`](01_References/01_original_references/DMV_face_origin_01_corset.jpg) *(cùng bộ `(01)`–`(06)` trong `references/01_original_references/`)*
- **Infographic thiết kế tổng hợp (legacy):** [`references/03_reference_sheets/DMV_design_infographic_legacy_v002.png`](01_References/03_reference_sheets/DMV_design_infographic_legacy_v002.png)

| Thông số | Giá trị áp dụng (`v002`) | Ghi chú |
|---|---|---|
| **Chiều cao** | **165 cm** | Kiểm chứng trên mesh theo protocol convex-hull |
| **Cân nặng** | **49 kg** | Thuộc tính metadata hồ sơ (không suy từ mesh) |
| **Ba vòng** | **92 – 58 – 94 cm** | Ngực 92 cm / Eo 58 cm / Mông 94 cm |
| **Chiều dài trong chân (`Inseam`)** | **79.0 cm** *(chốt 10/12/2026)* | Đo từ đáy háng xuống sàn (`Z = 0`), đã chốt vào `DMV_BODY_DNA_v005` |
| **Vòng chân ngực** | **73 – 77 cm** *(giả định tạm — CXM)* | Tạm dùng để dựng DMV trước, hiệu chỉnh sau nếu cần (quyết định 08/12/2026) |
| **Trang phục Baseline (Unitard)** | **Unitard xám mỏng bó sát (`v012`)** | Đã được Gon chấp nhận giữ nguyên thiết kế bó sát mỏng như `v012` (quyết định 10/12/2026) |
| **Mục tiêu lõi Body trần (Nông + Sâu)** | **Body trần chuẩn người thật (ưu tiên phôi Genesis Starter → Blender 5.3)** | Chốt `10/12/2026`: cởi hết vải vẫn đạt cả Tầng Nông (số đo/dáng) + Tầng Sâu (xương–cơ–mô mềm–JCM); luôn nghiệm thu bằng Body trần 5 góc (Clay + Da thật) trước khi mặc đồ (xem [`DMV_BODY_DNA_v005.md`](02_Specs_Briefs/specs/DMV_BODY_DNA_v005.md)) |
| **Ngoại hình & Dấu hiệu** | Mặt trái xoan, tóc nâu đen uốn sóng, da sáng ấm, nốt ruồi nhỏ bên má | Tạm bỏ lắc chân bạc; hình xăm bướm + chữ *"chiếc Vy"* sẽ bổ sung sau |

---

## 2. Trạng thái Mới nhất (Cập nhật `11/12/2026`)

- **Nhánh Dựng 4 File Chính (`03_Working/` — Thế hệ Genesis 9):**
  - **Body (`DMV_BODY_v001.blend` — đánh số lại từ ứng viên `v013`):** Đang hoàn thiện bản Body trần đạt cả Tầng Nông + Tầng Sâu (`165.00 cm`, `91.92–58.00–94.05 cm`, `Inseam 79.0 cm`, bờ vai ngoài da `38.26 cm`, xương quai xanh, rốn & đầu ti HD3, `95 JCMs`); xem review 5 góc + cận cảnh tại [`04_Reviews/DMV_BODY_v001/`](04_Reviews/DMV_BODY_v001/).
  - **Head (`DMV_HEAD_v001.blend`):** Bản hình khối trung tính đầu tiên (`04_Reviews/DMV_HEAD_v001/`, chưa duyệt Head Master).
  - **Hair & Full:** Sẽ tạo tiếp (`DMV_HAIR_v001.blend`, `DMV_FULL_v001.blend`) sau khi Body và Head hoàn thiện.
- **Lịch sử đời trước (đã gom về `06_Archive/`):** Toàn bộ nhánh cũ (`v001`–`v012`, `LANE_v001..006`, `BASELINE_v005`, `DYNAMIC_v005`, `MPFB2_v001`, `NATIVE_PROGRESS_v016`) nằm tại [`06_Archive/`](06_Archive/).
- **Định nghĩa mục tiêu & Kế hoạch chạy tiết kiệm:** [`specs/DMV_WORKLOAD.json`](02_Specs_Briefs/specs/DMV_WORKLOAD.json) & [`specs/DMV_WORKLOAD.md`](02_Specs_Briefs/specs/DMV_WORKLOAD.md).

---

## 3. Cấu trúc Thư mục `P1_DMV_Model/`

| Thành phần | Nội dung |
|---|---|
| `README.md` | Tài liệu hợp nhất này |
| `DMV_profile_v002.json`, `DMV_profile_current.json` | Hồ sơ thông số thiết kế & con trỏ hiện hành |
| [`references/`](01_References/) | Hồ sơ ảnh tham chiếu chuẩn (`01_original_references/`, `02_pose_references/`, `03_reference_sheets/`, [`INDEX.md`](01_References/INDEX.md)) |
| [`specs/`](02_Specs_Briefs/specs/) | Bộ đặc tả hiện hành **`v004` (Anatomical Correction, Target Geometry & Identity Lock)**: [`DMV_BODY_DNA_v004.md`](02_Specs_Briefs/specs/DMV_BODY_DNA_v004.md) / [`.json`](02_Specs_Briefs/specs/DMV_BODY_DNA_v004.json), [`DMV_WP01_WP02_DIAGNOSIS_AND_CORRECTION_v004.md`](02_Specs_Briefs/specs/DMV_WP01_WP02_DIAGNOSIS_AND_CORRECTION_v004.md), [`DMV_REGIONAL_ANATOMY_ATLAS_v004.md`](02_Specs_Briefs/specs/DMV_REGIONAL_ANATOMY_ATLAS_v004.md) / [`.json`](02_Specs_Briefs/specs/DMV_REGIONAL_ANATOMY_ATLAS_v004.json), [`DMV_TARGET_GEOMETRY_ATLAS_v004.json`](02_Specs_Briefs/specs/DMV_TARGET_GEOMETRY_ATLAS_v004.json), [`DMV_GEOMETRY_DEVIATION_MAP_v004.json`](02_Specs_Briefs/specs/DMV_GEOMETRY_DEVIATION_MAP_v004.json), [`DMV_IDENTITY_LOCK_REGISTRY_v004.json`](02_Specs_Briefs/specs/DMV_IDENTITY_LOCK_REGISTRY_v004.json), [`DMV_LOCAL_GEOMETRY_CONTRACT_v004.json`](02_Specs_Briefs/specs/DMV_LOCAL_GEOMETRY_CONTRACT_v004.json), [`DMV_REGRESSION_REPORT_v004.md`](02_Specs_Briefs/specs/DMV_REGRESSION_REPORT_v004.md), [`DMV_OPEN_ISSUES_v004.json`](02_Specs_Briefs/specs/DMV_OPEN_ISSUES_v004.json); kế thừa các Atlas & Protocol của `v003` (`DMV_LANDMARK_ATLAS_v003.json`, `DMV_CROSS_SECTION_ATLAS_v003.json`, `DMV_MEASUREMENT_PROTOCOL_v003.*`, `DMV_CXM_REGISTER_v003.json`) và tách riêng Tech/Acceptance Standard (`DMV_BODY_TECH_STANDARD_v002.*`, `DMV_BODY_ACCEPTANCE_v002.*`) |
| [`tools/`](02_Specs_Briefs/tools/dmv_legacy_tools/) | Bộ công cụ hiện hành: **`diagnose_v004_wp01_wp02.py`**, **`generate_v004_deviation_and_overlay.py`**, **`validate_dmv_dynamic_v004.py`** *(6 chuỗi quét động học đo thể tích 3D & giãn cạnh)*, **`audit_dmv_body_dna_v003.py`**, **`build_dmv_body_quad_v003.py`**, **`extract_dmv_atlases_v003.py`** |

---

## 4. Lệnh Chạy & Kiểm tra Nhanh

- **Kiểm tra bộ test đơn vị của pipeline DMV:**
  ```powershell
  python -m unittest discover -s P1_DMV_Model/02_Specs_Briefs/tools/dmv_legacy_tools -p "test_dmv_*.py"
  ```
- **Chạy kiểm định tự động `DMV Body DNA v003` trên Blender 5.3 (10 lớp DNA + 5 pose, báo riêng `PASS/FAIL/NOT_TESTED/CXM`):**
  ```powershell
  & "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" `
    --background --factory-startup -t 4 <candidate.blend> `
    --python P1_DMV_Model/02_Specs_Briefs/tools/dmv_legacy_tools/audit_dmv_body_dna_v003.py -- `
    --dna P1_DMV_Model/02_Specs_Briefs/specs/DMV_BODY_DNA_v003.json `
    --run-poses --out <report_v003.json>
  ```
- **Chạy kiểm định hình học body (Blender 5.3 — legacy):**
  ```powershell
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File P1_DMV_Model/02_Specs_Briefs/tools/dmv_legacy_tools/validate_dmv_body.ps1
  ```
- **Chạy workload tiết kiệm (`DMV_WORKLOAD.json`):**
  ```powershell
  python P1_DMV_Model/02_Specs_Briefs/tools/dmv_legacy_tools/run_dmv_workload.py
  ```

---

## 5. Kế hoạch Bước 3 — Tạo Mốc cơ sở (Baseline) để So sánh

> Bám theo quy trình 7 bước tại [`README.md` (gốc)](../README.md#L197-L199) và đặc tả [`specs/DMV_TARGET_DEFINITION_v001.json`](02_Specs_Briefs/specs/DMV_TARGET_DEFINITION_v001.json). Mục tiêu là tạo ra **một Mốc cơ sở (Baseline) duy nhất, nhất quán và kiểm chứng được** làm thước đo chuẩn trước khi sang Bước 4 (thử trang phục `G01`–`G15`, đổi pose, đổi cảnh).

### 5.1. Đầu vào (Inputs — đã khóa ở Bước 1 & Bước 2)
1. **Model Master (DMV):**
   - Khuôn mặt: Ưu tiên **#1** [`DMV_face_origin_06_night_front_crop.png`](01_References/01_original_references/DMV_face_origin_06_night_front_crop.png), ưu tiên **#2** [`DMV_face_origin_01_corset.jpg`](01_References/01_original_references/DMV_face_origin_01_corset.jpg) cùng các góc bổ sung và bảng 3 góc [`DMV_head_3views_camera.png`](01_References/03_reference_sheets/DMV_head_3views_camera.png).
   - Số đo ([`DMV_profile_v002.json`](DMV_profile_v002.json)): **165 cm / 49 kg / 92–58–94 cm**, vòng chân ngực giả định tạm **73–77 cm (`CXM`)**, không lắc chân, chưa gắn hình xăm.
2. **Garment:** **Lightweight Matte 4-Way Stretch Gray Unitard** — theo ảnh costume [`DMV_unitard_gray_ghost_mannequin.jpg`](01_References/03_reference_sheets/DMV_unitard_gray_ghost_mannequin.jpg) và phom mặc trên [`DMV_body_turnaround_5views_v005.png`](01_References/01_original_references/DMV_body_turnaround_5views_v005.png).
3. **Pose & Góc nhìn:** Đứng thẳng 5 góc (`FRONT`, `FRONT 3/4`, `RIGHT`, `BACK`, `REAR 3/4`), hai tay buông tự nhiên, chân trần + 3 góc cận đầu–mặt–vai (`FRONT`, `FRONT 3/4`, `RIGHT PROFILE`).
4. **Scene:** Studio nền xám trung tính, ánh sáng mềm đều.

### 5.2. Kế hoạch thực thi 4 chặng
- **Chặng 3.1 — Dựng / Tạo bản Baseline đồng nhất:** Dựng bản cơ sở từ đúng 4 đầu vào trên sao cho mọi góc nhìn đều nhất quán cùng 1 nhân vật, cùng tỷ lệ và cùng bộ unitard xám mỏng co giãn 4 chiều (chọn trục **3D Blender 5.3 native** kế thừa `v016` hoặc tạo **bộ ảnh Baseline 2D** làm mốc nhanh theo chỉ định của Gon).
- **Chặng 3.2 — Kiểm chứng kỹ thuật độc lập:** Đo lại kích thước hình học (`165 cm`, `92–58–94 cm`, ghi nhận trị số vòng chân ngực so với giả định `73–77 cm`), kiểm tra tiếp xúc da–vải (`0` xuyên da / `0` tự giao cắt) và độ sạch rig (với bản 3D).
- **Chặng 3.3 — Kiểm định hình ảnh phản biện (Visual QA):** Đối chiếu trực tiếp từng góc với mặt ưu tiên #1/#2, bảng `v005` và ảnh costume ghost-mannequin; zoom cận mặt, tay, chân và vùng căng vải ngực–eo–hông; lập bảng lỗi (**Defect Ledger**) trung thực.
- **Chặng 3.4 — Đóng gói gửi Gon duyệt Mốc cơ sở:** Xuất trọn bộ vào `P1_DMV_Model/04_Reviews/<BASELINE_VER>/` (chưa chuyển sang `P<N>_<Project>/05_Approved/` hay `02_Masters/`).

### 5.3. Đầu ra bắt buộc (Outputs — `P1_DMV_Model/04_Reviews/<BASELINE_VER>/`)
1. **Bộ ảnh cơ sở:** 1 bảng **5 góc đứng thẳng** + 5 ảnh lẻ độ phân giải cao; 1 bảng **3 góc cận mặt–đầu–vai**.
2. **Tệp nguồn tái sử dụng** *(nếu chạy trục 3D)*: Full DMV cùng ba file thành phần theo [kiến trúc bốn file](#dmv-four-file-architecture), đủ phụ tải và bản xuất `.obj` / `.glb`. Unitard, rig sử dụng và camera studio được lắp/quản lý trong tổ hợp; bản xuất không thay thế các nguồn chỉnh sửa.
3. **Bộ hồ sơ kiểm chứng & truy nguyên:** Báo cáo đo kích thước độc lập (`independent_dimensions.json`), kiểm tra độ hở vải (`garment_clearance.json`), biên bản Visual QA (kèm Defect Ledger / ảnh zoom đối chiếu) và **hồ sơ truy nguyên 7 trường**.

### 5.4. Điều kiện qua cổng sang Bước 4 (Exit Gate)
- **Gon xem trực tiếp và xác nhận** bản này **đủ dùng làm Mốc cơ sở (Baseline)** — đúng nhận diện DMV, đúng tỷ lệ, đúng bộ unitard xám mỏng matte, không lỗi giải phẫu. Nếu chưa đạt thì giữ trạng thái *Nháp* để chỉnh tiếp trước khi sang Bước 4.
