# DMV Body DNA (`v001`) — Bộ Đặc tả Hình thể, Tỷ lệ & Giải phẫu Sâu cho Làn Thân 3D

> **Phạm vi:** Làn Thân 3D (`Z < 1.36 m`, Hướng A — 100% Quad thuần 3D). Phần Đầu (`Z > 1.39 m`) thuộc Làn Đầu độc lập; dải cổ `1.36–1.39 m` khóa cứng (`≤ 3 µm`).  
> **Nguồn căn cứ trực tiếp:** [`DMV_profile_v002.json`](../DMV_profile_v002.json), [`DMV_body_turnaround_5views_v005.png`](../references/01_original_references/DMV_body_turnaround_5views_v005.png), [`DMV_body_5views_aligned_check.png`](../references/03_reference_sheets/DMV_body_5views_aligned_check.png), [`DMV_anatomical_anthropometric_sheet_v005_AI_unverified.png`](../references/03_reference_sheets/DMV_anatomical_anthropometric_sheet_v005_AI_unverified.png), [`DMV_unitard_gray_ghost_mannequin.jpg`](../references/03_reference_sheets/DMV_unitard_gray_ghost_mannequin.jpg) và 4 ảnh pose động bodysuit xám tại [`02_pose_references/`](../references/02_pose_references/).  
> **Dữ liệu máy đọc:** [`DMV_BODY_DNA_v001.json`](DMV_BODY_DNA_v001.json).

---

## 1. Trục Số đo Cốt lõi (`L` Khóa) & Phân đoạn (`E` / `CXM`)

- **Khóa cứng (`L`):** Chiều cao **`165.0 cm`** | Cân nặng **`49 kg`** *(metadata)* | Vòng ngực **`92.0 cm`** | Vòng eo **`58.0 cm`** | Vòng mông **`94.0 cm`** | `WHR = 0.617` | `WBR = 0.630`.
- **Giả định tạm (`CXM`):** Vòng chân ngực **`73–77 cm`** *(mục tiêu dựng: **`74.5 cm`**)*.
- **Phân đoạn tham chiếu (`E` / `CXM`):** Ngang vai **`35–38 cm`** | Cổ **`29–32 cm`** | Bắp tay **`23–26 cm`** | Cẳng tay **`19–22 cm`** | Cổ tay **`13–15 cm`** | Đùi trên **`51–57 cm`** | Giữa đùi **`44–49 cm`** | Gối **`30–34 cm`** | Bắp chân **`30–34 cm`** | Cổ chân **`19–22 cm`** | Chân trong (Inseam) **`75–80 cm`** | Bàn chân **`22–24 cm`**.

---

## 2. Đường cong Silhouette Định lượng (Trích trực tiếp từ `v005` quy chuẩn `165 cm`)

Đây là **bản đồ hình khối chính xác** để đối chiếu 1:1 giữa lưới 3D và ảnh `v005` (không chỉnh mò cảm tính):

| Cao độ từ sàn `Z` | Vùng giải phẫu | Bề rộng chính diện `FRONT` (`v005`) | Độ sâu nhìn nghiêng `RIGHT` (`v005`) |
|---|---|---|---|
| **132 cm** | Vai trên / Xương đòn | `35.2 cm` | `20.2 cm` |
| **128 cm** | Bờ ngoài vai (Deltoid) | `38.3 cm` | `24.0 cm` |
| **124 cm** | Cực trên bầu ngực (Upper pole) | `39.6 cm` *(gồm mép tay)* | **`27.5 cm`** *(đầy đặn cao)* |
| **120 cm** | **Đỉnh ngực (Bust Apex)** | `40.2 cm` *(gồm mép tay)* | **`29.4 cm`** *(nhô rõ)* |
| **112 cm** | **Chân ngực (Underbust)** | `31.6 cm` | **`24.4 cm`** *(thu gọn sắc nét)* |
| **104–108 cm** | **Eo hẹp nhất (High Waist)** | **`20.9 – 21.6 cm`** | **`16.0 cm`** *(rất gọn)* |
| **92–96 cm** | **Hông trên & Đỉnh mông (Gluteal Shelf)** | `29.1 – 31.6 cm` | **`22.1 cm`** *(mông nâng cao, tròn)* |
| **80–88 cm** | **Đỉnh rộng hông ngoài (Outer Hip)** | **`33.5 – 34.6 cm`** | `20.0 – 21.4 cm` |
| **44–52 cm** | Đầu gối | — | `10.9 – 11.6 cm` |
| **36 cm** | Bắp chân | — | `11.8 cm` |
| **16 cm** | Cổ chân | — | **`7.8 cm`** *(rất mảnh)* |

---

## 3. Đặc trưng Hình khối Nhận diện ("Chất riêng" của DMV — Khác mẫu 3D đại trà)

1. **Phom ngực cao, đầy cực trên & gọn giữa (`Z = 120–124 cm`):**
   - Bầu ngực DMV **nâng cao, tròn đầy ở phần ngực trên (`upper-pole fullness`)**, gom gọn hướng về trước (`depth 28.4–29.4 cm`), **tuyệt đối không xệ thấp và không bè sang hai bên nách**.
   - Khi mặc bộ unitard xám mờ, bề mặt ngực **tròn mịn liên tục** — **không để đầu ti nhô nhọn xuyên qua lớp vải**.
2. **Vai mảnh xuôi nhẹ & Tay thanh thoát:**
   - Vai gọn **`35–38 cm`**, xuôi mềm tự nhiên, lộ đường xương quai xanh nhẹ; bắp tay mảnh (`23–25 cm`) thuôn dần về cổ tay nhỏ (`13–15 cm`) và bàn tay thon, ngón cái khép tự nhiên dọc lòng bàn tay.
3. **Eo cao thắt rõ (`Z = 104–108 cm`) & Đường cong thắt lưng mềm:**
   - Eo nằm cao (`63–65%` chiều cao), rất gọn cả chiều ngang (`~21 cm`) lẫn chiều sâu (`~16 cm`), lưng dưới võng nhẹ tự nhiên chuyển mượt sang mông, không phình hông sau.
4. **Hông – Mông 2 đỉnh đặc trưng (Dual-Peak Hourglass):**
   - **Nhìn nghiêng (`RIGHT`):** Đỉnh mông tròn, nâng cao ở **`Z = 88–92 cm`** (`depth 22.1 cm`), tách rõ nếp dưới mông.
   - **Nhìn chính diện/sau (`FRONT`/`BACK`):** Đường cong hông ngoài mượt liên tục không bị khuyết "hip dip" gắt, rộng nhất ở **`Z = 80–88 cm`** (`width 33.5–34.6 cm`).
5. **Chân dài thẳng, đùi đầy – gối & cổ chân mảnh (`Inseam 75–80 cm`):**
   - Đùi trên đầy đặn cong mượt tạo **khe đùi trong cao và hẹp**, thuôn thẳng xuống đầu gối gọn (`depth 11 cm`), bắp chân thanh (`30–32 cm`), cổ chân mảnh (`19–20 cm`) và bàn chân trần thon (`22–24 cm`).

---

## 4. DNA Biến dạng Động (Từ 4 ảnh Pose Bodysuit Xám `02_pose_references/`)

- **Vươn tay cao (`Stretch`):** Bầu ngực nâng nhẹ theo lồng ngực nhưng không bị kéo dẹt; hốc nách mượt không kẹp lưới.
- **Cúi gập người (`Forward Bend`):** Ngực rủ tự nhiên theo trọng lực, lưng–đùi sau căng mượt, mông tròn rõ khối.
- **Đứng chống hông (`Hip-Tilt`):** Eo nghiêng uốn mềm một bên, hông bên trụ nở cong mượt không gãy góc.
- **Ngồi xổm sâu (`Squat`):** Khớp hông và gối gập sạch, không bị sập chữ V ở gối, không phồng cánh hông hay gãy nếp đũng quần.

---

## 5. DNA Bề mặt Da, Trang phục Kiểm chuẩn & Hợp đồng 3D Quad (`quad_v1`)

- **Da:** Tông sáng ấm Đông Á, Subsurface Scattering sắc hồng đào nhẹ ở khớp gối/khuỷu/ngón tay, nhám vi lỗ chân lông tự nhiên; không lắc chân, chưa gắn hình xăm ở Bước 3.
- **Trang phục Bước 2:** **Lightweight Matte 4-Way Stretch Gray Unitard** ([`DMV_unitard_gray_ghost_mannequin.jpg`](../references/03_reference_sheets/DMV_unitard_gray_ghost_mannequin.jpg)) — vải dệt kim mỏng co giãn 4 chiều, kín không xuyên thấu, độ bóng thấp matte, cổ tròn ôm sát chân cổ phủ kín vai, tay ngắn, ống dài mắt cá.
- **Chuẩn kỹ thuật 3D bắt buộc:** **100% Quad** (`0` tris, `0` ngons, `0` non-manifold, `0` pole ≥ 6, ≥ 97% đỉnh bậc 4), rig 53 xương, **khóa cứng dải cổ `1.36–1.39 m` (`≤ 3 µm`)**, và nghiệm thu đủ 5 trụ cột (**Identity chồng silhouette 1:1 với `v005`**, **Anatomy**, **Proportion**, **Topology**, **Deformation 4 pose**).
