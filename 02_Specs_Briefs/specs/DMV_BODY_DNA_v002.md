# DMV Body DNA `v002` — Deep Digital Human Anatomy Specification

> **Loại tài liệu:** Đặc tả Giải phẫu Số Sâu (Body DNA — tách bạch hoàn toàn khỏi Tiêu chuẩn Kỹ thuật 3D và Tiêu chuẩn Nghiệm thu).  
> **Phạm vi:** **Làn Thân (`Z < 1.36 m`)**. Làn Đầu (`Z > 1.39 m`) thuộc luồng độc lập; dải cổ `1.36–1.39 m` khóa cứng (`≤ 3 µm`).  
> **Bản JSON máy đọc đồng bộ:** [`DMV_BODY_DNA_v002.json`](DMV_BODY_DNA_v002.json)  
> **Tài liệu tách riêng đi kèm:**
> - Tiêu chuẩn Kỹ thuật 3D: [`DMV_BODY_TECH_STANDARD_v002.md`](DMV_BODY_TECH_STANDARD_v002.md) ([JSON](DMV_BODY_TECH_STANDARD_v002.json))
> - Tiêu chuẩn Nghiệm thu & QA: [`DMV_BODY_ACCEPTANCE_v002.md`](DMV_BODY_ACCEPTANCE_v002.md) ([JSON](DMV_BODY_ACCEPTANCE_v002.json))
> - Script QA tự động trên Blender 5.3: [`audit_dmv_body_dna_v002.py`](../tools/audit_dmv_body_dna_v002.py)

---

## 0. Kiểm định Tính nhất quán `v001` & Phân loại Độ tin cậy Nguồn

### 0.1. Phân loại 4 cấp độ tin cậy nguồn dữ liệu
| Cấp | Mã | Nguồn đại diện | Quyền lực trong quy trình |
|---|---|---|---|
| **Tầng 1** | `L` (`T1_LOCKED_DESIGN_SPEC`) | [`DMV_profile_v002.json`](../DMV_profile_v002.json) | **Khóa cứng** — không được tự ý thay đổi (`165 cm`, `49 kg` metadata, `92–58–94 cm`). |
| **Tầng 2** | `V1` (`T2_VISUAL_PRIMARY_REF`) | `DMV_body_turnaround_5views_v005.png`, `DMV_body_5views_aligned_check.png`, `DMV_unitard_gray_ghost_mannequin.jpg` | Tham chiếu thị giác chính về silhouette, tỷ lệ đoạn & trang phục (có sai số phối cảnh/che khuất, không phải thước đo vật lý). |
| **Tầng 3** | `V2` (`T3_DYNAMIC_POSE_REF`) | 4 ảnh pose động bodysuit xám (`02_pose_references/`) | Tham chiếu định tính cho biến dạng mô mềm & pose động; không ghi đè số đo Tầng 1. |
| **Tầng 4** | `E_CXM` (`T4_AI_UNVERIFIED_ESTIMATE`) | `DMV_anatomical_anthropometric_sheet_v005_AI_unverified.png` | Ước lượng AI chưa kiểm chứng — **luôn giữ trạng thái `CXM`**, không tự nâng thành `L`. |

### 0.2. 6 Mâu thuẫn & lỗ hổng đã phát hiện trong `v001` và cách chuẩn hóa
1. **`CONFLICT-01` (Bề rộng ngực `v001` = `39.6–40.2 cm`):** Tách nền 2D gộp cả tay áo vào bề rộng ngực, mâu thuẫn với ngang vai `35–38 cm`. → Tách riêng bề rộng thân ngực (ước tính `27.5–30.5 cm`, `CXM`) khỏi bề rộng gồm tay.
2. **`CONFLICT-02` (Độ sâu nghiêng ngực `v001` = `29.43 cm`):** Góc `RIGHT` của `v005` có mảng tóc rủ sau lưng làm dày đường viền thêm ~3–4 cm. → Ghi nhận độ sâu thân ngực thực không tóc ước tính `24.0–26.5 cm` (`CXM`).
3. **`CONFLICT-03` (Chiều dài chân `Inseam`):** Bảng AI ghi `80–83 cm` (`48.5–50.3%` chiều cao) quá kéo dài so với `v005` và giải phẫu tự nhiên. → Giữ **`CXM`**, đặt dải mục tiêu dựng tạm `74.5–79.0 cm` (mục tiêu `76.0 cm`).
4. **`CONFLICT-04` (Tỷ lệ đầu–thân):** Bảng AI ghi `6.6 đầu`, trong khi `v005` thực tế `~7.2–7.5 đầu`. → Đưa vào **`CXM`** và loại khỏi cổng kiểm Làn Thân.
5. **`CONFLICT-05` (Vòng chân ngực `73–77 cm`):** Là giả định dựng tạm được Gon đồng ý ngày 08/12/2026, không phải số đo chọn cúp sản xuất. → Gắn cứng trạng thái `CXM_PROVISIONAL_BUILD_TARGET` (`74.5 ± 1.5 cm`).
6. **`CONFLICT-06` (Chuẩn hóa giao thức đo):** Quy định thống nhất 6 giao thức đo chuẩn (`M1` Cắt mặt phẳng cạnh lồi thân loại trừ tay/bàn tay, `M2` Cao độ tổng, `M3` Khoảng cách mốc xương, `M4` Trục rộng/sâu tiết diện, `M5` BVH da–vải, `M6` Stress-test biến dạng 4 pose).

### 0.3. Phân tách Bất biến vs Động
- **Bất biến (`INVARIANT_IDENTITY`):** Số đo khóa ở tư thế nghỉ (`165 / 92 / 58 / 94`), đối xứng xương (`≤ 0.5 mm`), tỷ lệ xương đoạn, tông da gốc, độ xuôi vai & thon lồng ngực.
- **Bán bất biến (`SEMI_INVARIANT_FORM`):** Khối lượng mô mềm (ngực, mông, đùi trên) bảo toàn thể tích nhưng thay đổi hình dạng theo trọng lực/tư thế.
- **Biến thiên động (`DYNAMIC_DEPENDENT`):** Độ rủ ngực khi cúi, nếp gấp da tại khớp gập, độ căng vải theo pose, phản xạ sáng/SSS theo môi trường đèn.

---

## 1. Lớp 1 — Anthropometry & Body Proportion
- **Khóa (`L`):** Cao **`165.0 ± 0.2 cm`** (`M2`), Cân nặng **`49 kg`** *(metadata)*, Ngực **`92.0 ± 0.5 cm`** (`M1`), Eo **`58.0 ± 0.5 cm`** (`M1`), Mông **`94.0 ± 0.5 cm`** (`M1`), `WHR = 0.617 ± 0.010`, `WBR = 0.630 ± 0.010`.
- **Mục tiêu dựng tạm (`CXM`):** Chân ngực **`74.5 ± 1.5 cm`** *(dải `73–77 cm`)*, Ngang vai **`35.0–38.5 cm`** *(mục tiêu `37.5 cm`)*, Chân trong Inseam **`74.5–79.0 cm`** *(mục tiêu `76.0 cm`)*.
- **Phân đoạn chi ước tính (`E_CXM`):** Bắp tay `23–26`, Cẳng tay `19–22`, Cổ tay `13–15`, Đùi trên `51–57`, Giữa đùi `44–49`, Gối `30–34`, Bắp chân `30–34`, Cổ chân `19–22 cm`.

## 2. Lớp 2 — Anatomical Landmark DNA *(Cao độ `Z` từ sàn, tư thế đứng chuẩn `165 cm`)*
| Mốc giải phẫu | Cao độ `Z` mục tiêu (`CXM`) | % Chiều cao | Sai số chấp nhận |
|---|---|---|---|
| Hõm ức (`Suprasternal notch`) | `134.5 cm` | `81.5%` | `± 1.5 cm` |
| Mỏm cùng vai (`Acromion`) | `133.0 cm` | `80.6%` | `± 1.5 cm` |
| Đỉnh ngực (`Bust apex`) | `120.5 cm` *(dải `118.5–123.5`)* | `73.0%` | `± 2.0 cm` |
| Nếp chân ngực (`Inframammary fold`) | `112.0 cm` *(dải `110.5–114.5`)* | `67.9%` | `± 1.5 cm` |
| Eo hẹp nhất (`Natural waist`) | `105.5 cm` *(dải `103.5–108.0`)* | `63.9%` | `± 2.0 cm` |
| Đỉnh mông sau (`Gluteal apex`) | `89.5 cm` *(dải `87.0–92.5`)* | `54.2%` | `± 2.5 cm` |
| Đỉnh rộng hông ngoài (`Outer hip`) | `84.5 cm` *(dải `81.0–88.0`)* | `51.2%` | `± 3.0 cm` |
| Tâm đầu gối (`Patella`) | `49.5 cm` *(dải `47.0–53.5`)* | `30.0%` | `± 2.5 cm` |
| Mắt cá chân (`Malleolus`) | `7.1 cm` *(dải `6.5–8.0`)* | `4.3%` | `± 0.8 cm` |

## 3. Lớp 3 — Skeletal DNA
- **Đối xứng song phương (`L`):** Lệch trục `X` giữa các cặp xương trái–phải **`≤ 0.50 mm`**.
- **Đòn & vai (`V1/CXM`):** Xương đòn xuôi nhẹ `~5–10°` tạo bờ vai thanh mảnh.
- **Lồng ngực (`V1/CXM`):** Thuôn hình nón gọn về eo (chênh lệch chân ngực–eo `~14–20 cm`), không loe sườn dưới.
- **Cột sống & chậu (`V1/CXM`):** Võng lưng thắt lưng tự nhiên (`~10–15°` nghiêng chậu trước) nâng mông gọn mà không bị gãy lưng.
- **Trục chi (`V1/CXM`):** Đùi–cẳng chân thẳng cân đối (góc Q nữ tự nhiên `12–15°`, không chân chữ X/O).

## 4. Lớp 4 — Muscular DNA
- Cơ thể **săn chắc mềm, ít phì đại cơ** (phù hợp thể trạng nữ Á Đông `49 kg`, mức cơ `~0.22–0.28`): không gồ cơ delta/bắp tay vuông, bụng phẳng mượt, rãnh cột sống lưng mảnh, mông săn nâng cao và bắp chân thon chuyển mượt vào gân gót.

## 5. Lớp 5 — Soft Tissue DNA
- **Mô tuyến ngực (`L` vòng 92 / `CXM` hình thái):** Nâng cao (`Z ≈ 120.5 cm`), đầy tròn cực trên (`upper-pole fullness`), gom gọn về trước, không xệ thấp/không bè nách; bề mặt áo xám tròn mịn không lộ đầu ti nhọn.
- **Mô mỡ hông–mông (`L` vòng 94 / `CXM` hình thái):** Đường cong hông ngoài liên tục không khuyết "hip dip" gắt, kết hợp đỉnh mông sau nâng cao (`Z ≈ 89.5 cm`).
- **Đùi trong (`CXM`):** Đùi trên cong đầy tạo khe đùi cao hẹp (`~4–12 mm` ở tư thế đứng) không tự giao lưới.

## 6. Lớp 6 — Cross-sectional DNA *(Mặt cắt thân loại trừ tay/tóc — `M4`, `CXM`)*
| Mặt cắt | Rộng `X` ước tính | Sâu `Y` ước tính | Tỷ lệ `W / D` | Ràng buộc khóa (`M1`) |
|---|---|---|---|---|
| **Ngực (`Z ≈ 120 cm`)** | `27.5 – 30.5 cm` | `24.0 – 26.5 cm` | `1.08 – 1.25` | Chu vi = `92.0 ± 0.5 cm` |
| **Eo (`Z ≈ 105 cm`)** | `20.5 – 22.0 cm` | `15.5 – 16.8 cm` | `1.25 – 1.40` | Chu vi = `58.0 ± 0.5 cm` |
| **Hông (`Z ≈ 88 cm`)** | `33.0 – 35.0 cm` | `21.5 – 23.5 cm` | `1.42 – 1.60` | Chu vi = `94.0 ± 0.5 cm` |

## 7. Lớp 7 — Surface Morphology DNA
- **Xương quai xanh:** Nổi thanh nhẹ, không gầy trơ xương.
- **Bàn tay & móng:** Thon mềm, ngón tay thuôn, móng tự nhiên nhẹ, **ngón cái khép tự nhiên dọc lòng bàn tay** ở tư thế nghỉ.
- **Bàn chân & cổ chân:** Cổ chân mảnh, ngón chân thẳng đều, gót & mũi chân đặt phẳng sàn `Z = 0.000 ± 0.002 m`.
- **Dấu hiệu nhận diện Bước 3 (`L` cho Bước 3):** Tạm bỏ lắc chân bạc; hình xăm hông phải bổ sung ở giai đoạn sau.

## 8. Lớp 8 — Biomechanical DNA
- **Phối hợp vai–đòn (`V2/CXM`):** Khi nâng tay `> 60°`, xương đòn (`clavicle`) phải nâng theo `20–30%` góc cánh tay để tránh kẹp nách.
- **Giới hạn biên độ khớp (`L` chuẩn sinh lý):** Khuỷu `0–145°`, Gối `0–140°`, Hông `0–125°`, Lưng `-20° đến +55°`.
- **Cách ly trọng số ngực (`L` quy tắc kỹ thuật):** Trọng số xương `upperarm_l/r` lên vùng ngực trước/giữa bắt buộc **`≤ 0.01`** để giơ tay không làm dẹt/kéo méo bầu ngực.

## 9. Lớp 9 — Dynamic Deformation DNA *(Đối chiếu 4 ảnh pose động `02_pose_references/`)*
1. **Giơ tay `80°–160°`:** Nách mượt, ngực không bị dẹt hay lộ da.
2. **Gập khuỷu `90°`:** Nếp gấp khuỷu mượt, không sập thể tích.
3. **Cúi gập người `45°–90°`:** Lưng cong liên tục, mông tròn rõ khối, không gãy eo.
4. **Ngồi xổm sâu (`Squat`):** Gối không sập chữ V, hông không phồng cánh, đũng quần không gãy vạt.

## 10. Lớp 10 — Skin DNA
- **Tông da gốc (`V1/CXM`):** Da sáng ấm Đông Á (`Linear RGB ≈ [0.64, 0.45, 0.36]` dưới Cycles AgX), đồng bộ màu với Làn Đầu tại biên cổ `1.36–1.39 m`.
- **Subsurface Scattering:** Random Walk (`Weight 0.25`, `Scale 0.006 m`, `Radius [1.0, 0.35, 0.22]`) tạo độ ửng hồng ấm tự nhiên ở ngón tay/gối/khuỷu, không trong suốt kiểu sáp.
- **Nhám & vi lỗ chân lông:** `Roughness 0.38–0.44`, `Specular IOR 0.38`, micro-pore bump nhẹ (`≤ 0.03`), không bóng nhựa.

---

## 11. Danh sách `CẦN XÁC MINH` (`CXM` — Không tự ý khóa)
1. Vòng chân ngực (`73–77 cm` là giả định dựng tạm, chưa phải thông số đo vật lý hay size áo lót).
2. Ngang vai (`35–38.5 cm`) và chiều dài chân Inseam (`74.5–79.0 cm`, mâu thuẫn với `80–83 cm` trên infographic AI).
3. Tỷ lệ đầu–thân (`6.6` vs `7.3` đầu — thuộc Làn Đầu).
4. Toàn bộ vòng đo chi thứ cấp (bắp tay, cổ tay, đùi, gối, bắp chân, cổ chân) từ infographic AI chưa kiểm chứng.
5. Tiết diện `W × D` thực của ngực/eo/hông không bị tóc & tay áo che trên ảnh 2D.
6. Cao độ `Z` chính xác của các mốc giải phẫu (`bust apex`, `inframammary fold`, `gluteal apex`, `patella`).
7. Độ khớp màu da cổ thực tế với Làn Đầu khi ghép tại `Z = 1.36–1.39 m`.
8. Độ vừa vặn rập may vật lý (mô hình 3D không thay thế thử mẫu thật).
