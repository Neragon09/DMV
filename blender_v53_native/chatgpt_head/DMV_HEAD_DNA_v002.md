# DMV Head DNA `v002` — Deep Digital Human Anatomy Specification

> **Loại tài liệu:** Đặc tả Giải phẫu Số Sâu cho Làn Đầu (`Head DNA` — chuẩn **Deep Digital Human Anatomy Specification**, đồng bộ cấu trúc 10 lớp với [`DMV_BODY_DNA_v002.md`](../../../02_Masters/Models/DMV/specs/DMV_BODY_DNA_v002.md)).  
> **Trạng thái:** `DRAFT_PENDING_OWNER_REVIEW` (nâng cấp từ `DMV_HEAD_DNA_v001.md`; giữ nguyên `v001` làm lịch sử).  
> **Ngày lập:** `2026-12-09`  
> **Phạm vi:** **Làn Đầu (`Z > 1.39 m`)** — Đầu, khuôn mặt, giải phẫu mắt/mũi/miệng/tai, bề mặt da, biểu cảm và hệ tóc. Dải cổ **`Z = [1.36, 1.39] m`** khóa cứng (`≤ 3 µm`); thân dưới `Z < 1.36 m` thuộc Làn Thân.  
> **Bản JSON máy đọc đồng bộ 100%:** [`DMV_HEAD_DNA_v002.json`](DMV_HEAD_DNA_v002.json)  
> **Mục tiêu cốt lõi (Stateless Reproducibility):** Bất kỳ AI Agent mới nào **không có trí nhớ từ phiên làm việc trước** đều có thể đọc bộ `v002` (`.md` + `.json`) cùng các ảnh nguồn đã đăng ký hash để tái tạo, kiểm định và đo lường độ nhất quán gương mặt DMV một cách khách quan.

---

## 0. Kiểm định `v001`, Phân loại Nguồn & Nguyên tắc Bất biến

### 0.1. Phân loại 4 tầng độ tin cậy nguồn dữ liệu
| Cấp | Mã | Nguồn đại diện | Quyền lực trong quy trình |
|---|---|---|---|
| **Tầng 1** | `L` (`T1_LOCKED_DESIGN_SPEC`) | [`DMV_profile_v002.json`](../../../02_Masters/Models/DMV/DMV_profile_v002.json), `AGENTS.md`, giao diện cổ `1.36–1.39 m` | **Khóa cứng** — quy tắc cấu trúc, thứ tự ưu tiên nguồn, ranh giới tích hợp và cổng nghiệm thu (`NT-01..04`); không tự ý sửa khi chưa có phê duyệt của chủ dự án (Gon). |
| **Tầng 2** | `V1` (`T2_VISUAL_PRIMARY_REF`) | `DMV_face_origin_06_night_front_crop.png` (**#1**), `DMV_face_origin_01_corset.jpg` / `_crop.png` (**#2**) | **Nguồn nhận diện thị giác lõi** — mọi đặc trưng hình thái khuôn mặt DMV bắt buộc phải đối chiếu trực tiếp với hai nguồn này. Tỷ lệ đo 2D từ ảnh chỉ là *tỷ lệ biểu kiến* (chịu sai số tiêu cự/phối cảnh), **không phải thước đo 3D vật lý**. |
| **Tầng 3** | `V2` (`T3_VISUAL_SECONDARY_MULTI_ANGLE`) | 4 ảnh gốc bổ sung trong `01_original_references/`: `02_night_front_soft.jpg`, `03_night_hair_cover.jpg`, `04_night_3q_right.jpg`, `05_night_hand_hair.jpg`, `06_night_front.jpg` | **Bằng chứng thị giác đa trạng thái & đa góc** — khóa trạng thái môi khép neutral (`02`), góc 3/4 nghiêng + tai (`04`), góc ngước lộ lỗ mũi & đường hàm dưới cằm (`05`). |
| **Tầng 4** | `E_CXM` (`T4_AI_UNVERIFIED_ESTIMATE`) | `DMV_head_3views_camera.png`, `DMV_facial_identity_sheet_v42_AI_unverified.png`, landmark lịch sử `v4.2`/`v4.5`/`v4.7` | **Ước lượng phụ trợ / AI chưa kiểm chứng** — chỉ dùng tham khảo bổ trợ khi thiếu góc profile; **luôn giữ nhãn `CXM`**, tuyệt đối không ghi đè `V1`/`V2` và không tự nâng thành `L`. |

### 0.2. Danh mục nguồn ảnh gốc có kiểm chứng `SHA-256` (Đầy đủ 6 ảnh gốc + Tham chiếu phụ)
> **Quy tắc bảo mật:** Không đưa ảnh nguồn gốc, URL riêng tư hay mesh nhận diện lên CI công khai hoặc Git công khai. Truy xuất từ kho local `02_Masters/Models/DMV/references/` hoặc kho riêng tư đã cấp quyền và kiểm đúng `SHA-256`.

| Mã nguồn | Tệp chuẩn (Workspace `02_Masters/Models/DMV/references/`) | Kích thước | Bytes | `SHA-256` | Vai trò & Bằng chứng cung cấp |
|---|---|---|---|---|---|
| **`REF-06C`** *(Ưu tiên #1)* | `01_original_references/DMV_face_origin_06_night_front_crop.png` | `1315×1196` | `2,400,870` | `24f28bd367879c36a731489f1a44284ef9cb01c6ef7710cc65213440427f8c9f` | **Ảnh nhận diện lõi #1 (Workspace)**. *(Lưu ý: bản `identity_gold_reference_01` / `DMV_face_origin_06_night_front_crop(2).png` trên Drive riêng có `3,057,562` bytes, SHA-256 `f03d1e0573e15ed2e5e24b95fcf22cdd7182a1fc6837249ec386aefa60c9a2d8` — cùng ảnh gốc #6)*. Chính diện sắc nét nhất: mắt, mí lót, bọng mắt, đầu mũi, lỗ mũi, môi dày hé lộ 4 răng cửa trên, lỗ chân lông da. |
| **`REF-01`** *(Ưu tiên #2)* | `01_original_references/DMV_face_origin_01_corset.jpg` | `612×915` | `100,403` | `43969462d7f60b39c00a00545ce06137c6d036add04ed7bd26fc50e01a354aab` | **Ảnh nhận diện lõi #2 (`primary_identity_origin1`)**. Ánh sáng mềm, tiêu cự ít méo hơn bộ đêm: thấy rõ tổng thể dáng mặt bầu ngắn, cổ, vai, mái tóc sóng nhẹ, dái tai trái (phải ảnh) đeo khuyên, nốt ruồi má phải ảnh. |
| **`REF-01C`** | `01_original_references/DMV_face_origin_01_corset_crop.png` | `340×340` | `125,021` | `87c1f747c41cfad82468c7c25b0eba5a4e01a58900e610df196d8a91f3ede9fd` | Bản crop cận mặt của `REF-01`. |
| **`REF-02`** | `01_original_references/DMV_face_origin_02_night_front_soft.jpg` | `808×694` | `38,110` | `ac8b70bc881fa8743b4e7e8addf73f9932e27c41428bac9423de0e4db3a71377` | **Chứng cứ môi khép trung tính (Neutral Closed Mouth)**. Cho thấy chiều cao môi khép thực, độ gọn tầng mặt dưới khi ngậm miệng, độ phồng má dưới tự nhiên. |
| **`REF-03`** | `01_original_references/DMV_face_origin_03_night_hair_cover.jpg` | `836×716` | `55,951` | `45ebd36fe826d90735318c027af147f65903f7270ee136b19c8683c976c9052f` | Chính diện nghiêng nhẹ, tóc che nửa mặt phải mẫu (trái ảnh), xác nhận mắt trái mẫu và độ dày môi khi hé. |
| **`REF-04`** | `01_original_references/DMV_face_origin_04_night_3q_right.jpg` | `722×709` | `46,729` | `0bf1120388051df8ddf632a73b0973a0c908be18b56eb5c916e22ba2245bab14` | **Chứng cứ góc 3/4 nghiêng**. Thấy rõ độ cong sống mũi mềm, độ nhô đầu mũi & môi so với cằm, chuyển tiếp má–hàm và **vành tai/dái tai có khuyên**. |
| **`REF-05`** | `01_original_references/DMV_face_origin_05_night_hand_hair.jpg` | `965×813` | `63,572` | `18eeab6de6b55a4111e07d901325f729d0c898e33cdb62110339d133b64eadf2` | **Chứng cứ góc ngước nhẹ (Low-angle)**. Lộ rõ mặt dưới mũi (hình dáng lỗ mũi, trụ mũi) và **đường viền xương hàm dưới cằm (submental contour)** gọn không nọng. |
| **`REF-06`** | `01_original_references/DMV_face_origin_06_night_front.jpg` | `930×712` | `60,596` | `b23240f3e5dfa98ba3ee0e655f1cbbbe6362dbff08f1d6954ebb58d9b0725f9e` | Bản đầy đủ (cả cổ, vai, tay vuốt tóc) của `REF-06C`. |
| **`REF-3V`** *(Tầng 4 `CXM`)* | `03_reference_sheets/DMV_head_3views_camera.png` | `1448×993` | `2,160,243` | `352ce99fd43e1fdc5a88d2ff216913b5848f8833fee5095cde74df5e78b30a8f` | Bảng 3 góc (`FRONT`, `FRONT 3/4`, `RIGHT PROFILE`) tham chiếu bổ trợ cho hướng profile nghiêng; **không thay thế `V1`/`V2`**. |

### 0.3. Kiểm định 6 lỗ hổng của `DMV_HEAD_DNA_v001` và cách khắc phục trong `v002`
1. **`CONFLICT-H01` (Thiếu 4/6 ảnh gốc & đảo thứ tự ưu tiên):** `v001` chỉ đăng ký `01_corset` (Primary) và `06_crop` (Supplemental), bỏ sót `02`, `03`, `04`, `05`. → **`v002`** khôi phục đúng thứ tự ưu tiên hiện hành (`REF-06C` #1, `REF-01` #2) và tích hợp đủ 6 ảnh gốc.
2. **`CONFLICT-H02` (Đánh `UNKNOWN` oan cho môi khép, góc 3/4, mặt dưới mũi/hàm, răng và tai):** Do thiếu `02`/`04`/`05` và chưa khai thác kỹ `06`/`01`. → **`v002`** khai thác trực tiếp bằng chứng từ `02` (môi khép neutral), `04` (3/4 + tai), `05` (lỗ mũi + hàm dưới), và `06`/`01` (4 răng cửa trên + dái tai).
3. **`CONFLICT-H03` (Mô tả khuôn mặt chung chung, đánh mất Identity Signatures):** `v001` chỉ ghi *"mặt trái xoan, mắt hạnh nhân, mũi thanh, môi đầy"* — không phân biệt được DMV với mẫu Á Đông bất kỳ. → **`v002`** chuẩn hóa đầy đủ 10 lớp giải phẫu đặc thù (mặt bầu ngắn, mí lót + đuôi mắt xếch dương + bọng mắt, gốc mũi thấp + đầu mũi tròn hơi hếch, môi dày hẹp ngang).
4. **`CONFLICT-H04` (Không có hệ tỷ lệ đo lường định lượng):** `v001` bỏ trống toàn bộ số liệu. → **`v002`** bổ sung bảng **tỷ lệ biểu kiến chuẩn hóa theo `IPD`** đo tái lập bằng `MediaPipe FaceLandmarker 478` trên cả 4 ảnh chính diện (`06C`, `01`, `02`, `06`), đồng thời vẫn giữ `null`/`CXM` cho kích thước 3D tuyệt đối (`mm`) để không ảo giác số đo.
5. **`CONFLICT-H05` (Trộn lẫn quản trị quy trình vào Anatomy DNA):** `v001` dành phần lớn dung lượng cho gate/workflow thay vì hình thái giải phẫu. → **`v002`** đặt trọng tâm 10 lớp giải phẫu làm lõi, tách gọn ranh giới tích hợp & giao thức kiểm định (`H1–H7`) xuống phần cuối.
6. **`CONFLICT-H06` (Chưa phân tích sai khác quang học & nốt ruồi má):** Bộ đêm `02`–`06` chụp cự ly gần + flash (hiệu ứng góc rộng phóng đại nhẹ mũi/môi), còn `01_corset` ánh sáng mềm, tiêu cự dài hơn và có nốt ruồi má phải ảnh khác vị trí với chấm mờ trên `06C`. → **`v002`** tách rõ phân tích quang học và gắn nhãn **`CXM`** cho nốt ruồi má.

### 0.4. Phân tách Bất biến vs Động (Invariance Taxonomy)
- **Bất biến (`INVARIANT_IDENTITY`):** Tỷ lệ cấu trúc xương sọ–mặt, độ rộng giữa hai mắt (`ICD/IPD`), góc nghiêng khóe mắt dương, sống mũi thấp tự nhiên & đầu mũi tròn mềm, khẩu độ miệng hẹp ngang + tỷ lệ môi trên/dưới, cung hàm V-oval ngắn mềm, hình thái 4 răng cửa trên, tông da gốc Đông Á sáng ấm, dải cổ giao tiếp `1.36–1.39 m`.
- **Bán bất biến (`SEMI_INVARIANT_FORM`):** Phân bố mô mỡ má dưới (`buccal fullness`), bọng mắt dưới (`aegyo-sal`), thể tích môi — giữ nguyên thể tích ở neutral nhưng dịch chuyển mượt theo biểu cảm cười/nhăn/mở hàm.
- **Biến thiên động (`DYNAMIC_DEPENDENT`):** Độ hé môi (`REF-02` khép vs `REF-06C`/`01` hé), hướng nhìn (`gaze`), trang điểm (eyeliner, son đậm/nhạt, má hồng, lens mắt), kiểu tóc (thẳng tối `06` vs sóng nhẹ nâu đen `01`), phản xạ sáng/flash và méo phối cảnh theo tiêu cự ống kính.

---

## 1. Lớp 1 — Craniofacial Anthropometry & Measurable 2D/3D Proportions

### 1.1. Bảng Tỷ lệ Biểu kiến 2D Chuẩn hóa theo `IPD` (Đo trực tiếp, tái lập được — `T2_APPARENT_2D_RATIO_CXM`)
> **Phương pháp đo (`H1`):** Chạy `MediaPipe FaceLandmarker` (478 điểm, `face_landmarker.task`) trên ảnh gốc, xoay phẳng khung ảnh theo trục nối tâm đồng tử (`#468` → `#473`, độ dài = `IPD`), tính tỷ lệ không thứ nguyên chia cho `IPD`.  
> **Giới hạn bắt buộc nhớ:** Đây là **tỷ lệ biểu kiến 2D** (bộ `02`/`06` chụp cự ly gần hơn `01`), **không phải số đo 3D tuyệt đối (`mm`)**. Tuy nhiên, sự hội tụ chặt (`< 2–5%`) giữa 4 ảnh khác nhau tạo ra **chữ ký tỷ lệ đo lường được** để mọi AI Agent đối chiếu khi render góc chính diện.

| Mã | Chỉ số tỷ lệ (chuẩn hóa `/ IPD` hoặc tỷ lệ nội tại) | `REF-06C` *(Ưu tiên #1, môi hé)* | `REF-01` *(Ưu tiên #2, môi hé)* | `REF-02` *(Môi khép neutral)* | `REF-06` *(Full ảnh #6)* | Dải mục tiêu kiểm chuẩn (`H1`, `CXM`) | Ý nghĩa nhận diện DMV |
|---|---|---|---|---|---|---|---|
| **`R01`** | `Outercanthal / IPD` (`#33–#263`) | `1.418` | `1.410` | `1.412` | `1.401` | **`1.40 – 1.42`** | Độ ổn định cực cao (`<1%`): khóa bề ngang tổng cụm mắt. |
| **`R02`** | `Intercanthal / IPD` (`#133–#362`) | `0.561` | `0.580` | `0.605` | `0.579` | **`0.56 – 0.60`** | Khoảng cách hai khóe trong thoáng nhẹ. |
| **`R03`** | `ICD / Eye Width` *(mắt không bị che)* | `1.244` | `1.360` | `1.479` | `1.322` | **`1.24 – 1.38`** | **Mắt hơi xa nhau nhẹ** (rộng hơn chuẩn 1.0 cổ điển) → nét ngây thơ đặc trưng. |
| **`R04`** | `Eye Height / Eye Width` *(mắt mở tự nhiên)* | `0.322` | `0.298` | `0.330` | `0.339` | **`0.30 – 0.34`** | Dáng mắt hạnh nhân mở vừa phải, mơ màng, không trợn tròn. |
| **`R05`** | `Canthal Tilt` *(độ nghiêng khóe mắt, °)* | `+5.45° / +6.18°` | `+4.53° / +4.75°` | `+6.26° / +6.84°` | `+5.28° / +6.31°` | **`+4.5° đến +6.8°`** | **Góc nghiêng dương rõ rệt** ở cả 2 mắt trên mọi ảnh. |
| **`R06`** | `Alar Nose Width / IPD` (`#129–#358`) | `0.566` | `0.581` | `0.591` | `0.564` | **`0.56 – 0.59`** | Cánh mũi gọn, rộng xấp xỉ đúng khoảng cách giữa 2 khóe mắt (`~1.0 × ICD`). |
| **`R07`** | `Mouth Width / IPD` (`#61–#291`) | `0.709` | `0.773` | `0.681` | `0.705` | **`0.68 – 0.77`** | **Khẩu độ miệng nhỏ/gọn bề ngang** (`mouth/nose ≈ 1.15–1.33`, nhỏ hơn mức 1.4–1.5 thông thường). |
| **`R08`** | `Philtrum (Subnasale→Cupid) / IPD` | `0.169` | `0.167` | `0.187` | `0.171` | **`0.165 – 0.190`** | **Nhân trung ngắn trẻ trung** (càng nhấn mạnh nét baby-face). |
| **`R09`** | `Upper / Lower Lip Vermilion` | `0.606` | `0.637` | `0.651` | `0.627` | **`0.60 – 0.66`** | Tỷ lệ vàng `~1 : 1.6`, môi dưới dày mọng nổi bật (`0.172–0.186 × IPD`). |
| **`R10`** | `Total Lip Height / IPD` *(Neutral vs Parted)* | `0.420` *(hé)* | `0.407` *(hé)* | **`0.314`** *(khép)* | `0.440` *(hé)* | **Neutral `0.30–0.33`** / Hé `0.40–0.44` | Khóa độ dày cụm môi ở trạng thái **khép neutral (`gap ≤ 0.01`)** dựa trên `REF-02`. |
| **`R11`** | `Eye→Menton / IPD` *(Neutral vs Parted)* | `1.646` *(hé)* | `1.666` *(hé)* | **`1.574`** *(khép)* | `1.647` *(hé)* | **Neutral `1.55–1.60`** / Hé `1.63–1.68` | Chiều dài tầng giữa+dưới gọn ngắn; không kéo dài mặt quá `1.70 × IPD`. |
| **`R12`** | `Bigonial / Bizygomatic` (`#172–#397 / #234–#454`) | `0.784` | `0.792` | `0.769` | `0.782` | **`0.77 – 0.80`** | Hàm thu mềm hình trái xoan bầu, không vuông bạnh (`>0.84`) và không nhọn gắt (`<0.72`). |

### 1.2. Danh mục số đo 3D tuyệt đối (`mm` / `cm`) — Giữ nguyên trạng thái `UNKNOWN / CXM`
Không có thước đo vật lý hoặc phép đo 3D trực tiếp của đầu DMV được chủ dự án khóa. Toàn bộ 13 hạng mục kích thước tuyệt đối (`M01`–`M13` kế thừa từ `v001`: kích thước hộp sọ, chiều cao đầu/tỷ lệ đầu–thân, khoảng cách tuyệt đối mắt/mũi/môi/hàm, bán kính nhãn cầu, hình học tai/scalp/khoang miệng) **bắt buộc giữ `target: null`, `status: UNKNOWN`**, chỉ được nâng cấp khi có phép đo 3D kiểm chuẩn trên neutral mesh được Gon duyệt.
- **Ràng buộc tỷ lệ đầu–thân (`CR-02`, `LOCKED_RULE`):** Chiều cao tổng DMV khóa ở **`165.0 ± 0.2 cm`**, đỉnh sọ (crown Body) từ `Z ≥ 1.645 m` khóa bất biến, dải cổ `Z = 1.36–1.39 m` khóa bất biến (`≤ 3 µm`). Mọi chỉnh sửa đầu **không được làm thay đổi tổng chiều cao 165 cm**.

---

## 2. Lớp 2 — Craniofacial Landmark & Planar DNA
Các mốc giải phẫu bắt buộc phải kiểm tra đồng bộ trên **3 mặt phẳng** (Front `0°`, 3/4 `±45°`, Profile `±90°`) ở chế độ **clay không tóc** trước khi thêm texture:
1. **Đường trục giữa (Sagittal Midline):** `Trichion (CXM)` → `Glabella` (phẳng mượt, không gồ xương mày) → `Nasion` (lõm nhẹ nông, không gãy sâu) → `Pronasale` (đỉnh mũi tròn bầu) → `Subnasale` (góc mũi–môi mở mềm `~95°–105°`, `CXM`) → `Labiale Superius` → `Stomion` → `Labiale Inferius` → `Mentolabial Sulcus` (rãnh cằm mềm, không lõm gắt) → `Pogonion` (cằm tròn nhỏ, hơi lùi nhẹ so với đường nối đỉnh mũi–môi dưới) → `Menton`.
2. **Mặt phẳng ngang tầng mắt (`Periorbital Plane`):** Hai đồng tử thẳng hàng ngang khi neutral; trục khe mi nghiêng dương `+4.5°` đến `+6.8°`; góc ngoài mắt (`exocanthion`) cao hơn góc trong (`endocanthion`).
3. **Mặt phẳng gò má & hàm (`Zygomatic–Mandibular Plane`):** Gò má (`zygoma`) rộng nhất ở vị trí thấp vừa dưới đuôi mắt và chuyển mềm xuống má dưới (`buccal area`) thay vì nhô sắc cạnh ra hai bên; góc hàm (`gonion`) bo tròn mềm, không tạo cạnh vuông.

---

## 3. Lớp 3 — Cranial & Facial Skeletal DNA
- **Hộp sọ (`CR-01`, `UNKNOWN` vùng bị che / `OBSERVED` vùng trán):** Trán đầy tròn mềm mại, độ rộng hài hòa với gò má; phần đỉnh và chẩm bị tóc che nên dựng theo giải phẫu sọ nữ Á Đông chuẩn (tỷ lệ hộp sọ cân đối, liền mạch không móp/bẹt) và kiểm tra 5 góc (`0°`, `±45°`, `±90°`, `180°`).
- **Khung xương tầng giữa (Maxilla & Zygoma):** Nhô nhẹ ra trước ở vùng dưới ổ mắt giúp nâng đỡ má trẻ trung, **không bạnh ngang** kiểu gò má cao góc cạnh.
- **Xương hàm dưới & cằm (`FA-08`):** Đường hàm thu mượt về cằm tròn nhỏ gọn (`R12 = 0.77–0.80`). Dưới góc ngước (`REF-05`), đường viền xương hàm dưới cằm (`submental/mandibular border`) gọn gàng, sạch khối, không tạo rãnh gãy hay khối hàm nặng.
- **Bất đối xứng có kiểm soát (`FA-09`, `LOCKED_RULE`):** Giữ đối xứng giải phẫu cơ bản ở khung xương neutral (`≤ 0.5 mm` ở trục chính), **không nhân bản gương cứng nhắc** phần bị tóc che nếu có bằng chứng bất đối xứng thật từ nhiều ảnh.

---

## 4. Lớp 4 — Ocular & Periorbital DNA (Mắt, Mí, Bọng mắt, Chân mày)
Đây là **nhóm nhận diện cốt lõi bậc 1** của DMV (quan sát rõ trên `REF-06C`, `REF-01C`, `REF-02`):
- **Dáng khe mi (`FA-03`):** Mắt hạnh nhân mở vừa (`R04 = 0.30–0.34`), **độ nghiêng dương rõ `+4.5°` đến `+6.8°`** (`R05`), khóe trong có nếp quạt mảnh nhẹ tự nhiên kiểu Á Đông (`subtle epicanthic fold`), đuôi mắt thu gọn thanh.
- **Nếp mí trên:** **Mí lót / mí đôi mảnh hẹp (`tapered / in-out narrow double eyelid`)** — nếp mí bám sát bờ mi ở góc trong và mở hẹp dần về góc ngoài; **tuyệt đối không nặn mí đôi sâu, to, hốc mắt lõm kiểu Âu**.
- **Bọng mắt dưới (`Aegyo-sal`):** Có dải cơ vòng mắt dưới phồng mềm nhẹ ngay sát bờ mi dưới (`REF-06C`, `REF-01C`), chuyển tiếp rất êm vào gò má — đây là yếu tố quan trọng tạo độ trẻ trung cho DMV.
- **Chân mày (`FA-04`):** Mày mảnh tự nhiên, **thưa mềm ở đầu mày**, vòm cong nhẹ cao nhất ở khoảng 2/3 ngoài (không thẳng dày kiểu Hàn cũ, không xếch gắt). Không bake nét chì kẻ mày thành gờ xương.
- **Cấu trúc giải phẫu độc lập (`AN-01`, `LOCKED_RULE`):** Nhãn cầu (`eyeball`), giác mạc (`cornea`), tuyến lệ (`caruncle`), mí trên/dưới có độ dày bờ mi thực (`eyelid margin thickness`) và hàng mi (`lashes`) phải là các thành phần tách biệt; mí ôm sát bề mặt cầu mắt, không hở khe sáng, không giao cắt xuyên nhau khi nhắm mắt hay liếc mắt (`H4`).

---

## 5. Lớp 5 — Nasal DNA (Mũi)
Đặc trưng mũi của DMV rất dễ bị nặn sai thành "mũi cao Tây" nếu chỉ đọc mô tả *"mũi thanh"*. Cấu trúc thực tế từ `REF-06C`, `REF-01C`, `REF-04` (3/4) và `REF-05` (ngước):
- **Gốc mũi (`Nasion` & `Radix`):** **Thấp vừa tự nhiên, chuyển tiếp rất êm từ trán xuống sống mũi** — không tạo rãnh gãy sâu và không nâng gốc mũi cao sát trán.
- **Sống mũi (`Dorsum`):** Mảnh, thẳng mềm hoặc hơi võng cực nhẹ ở giữa sống mũi (`REF-04`), bờ sống mũi bo tròn mềm không sắc cạnh.
- **Đầu mũi (`Tip / Pronasale`):** **Tròn bầu nhỏ, mềm mại, hơi hếch nhẹ lên trên** (`supratip` chuyển mềm, không nhọn khoằm, không to bè).
- **Lỗ mũi & Cánh mũi (`Nostrils & Alae`):** Cánh mũi nhỏ gọn (`R06 = 0.56–0.59 × IPD`), cong tròn ôm gọn không bạnh; do đầu mũi hơi hếch nhẹ nên ở góc chính diện (`REF-06C`, `REF-01C`) và góc ngước (`REF-05`) **lộ nhẹ phần lỗ mũi hình giọt nước nằm ngang nghiêng mềm**, trụ mũi (`columella`) thanh gọn.

---

## 6. Lớp 6 — Labial, Oral Cavity & Dental DNA (Môi, Nhân trung & Khoang miệng)
Môi là **đặc trưng nhận diện mạnh nhất** của DMV:
- **Nhân trung (`Philtrum`):** Ngắn (`R08 = 0.165–0.190 × IPD`), rãnh nhân trung (`philtral dimple`) nông mềm, hai gờ nhân trung dịu nhẹ không sắc cạnh.
- **Hình thái môi (`FA-06`):**
  - **Khẩu độ miệng hẹp gọn bề ngang** (`R07 = 0.68–0.77 × IPD`, tỷ lệ `mouth/nose ≈ 1.15–1.33`).
  - **Môi trên:** Dày mọng rõ ở phần giữa (`tubercle` đầy mềm), cung Cupid lượn tròn mềm mại (không nhọn chữ M gắt), hai bên viền môi thu gọn về khóe miệng.
  - **Môi dưới:** Đầy căng, bật khối mạnh ở trung tâm, tỷ lệ chiều dày môi trên / môi dưới **`0.60 – 0.66`** (`R09`).
  - **Khóe miệng (`Oral Commissures`):** Gọn mềm, ở trạng thái thả lỏng hơi xuôi/trung tính tự nhiên (không kéo cười cứng).
- **Phân tách trạng thái Neutral vs Biểu cảm hé môi (Khắc phục lỗ hổng `v001`):**
  - **Trạng thái khóa vào Identity Core (Neutral):** Môi **khép kín nhẹ tự nhiên** dựa trên chứng cứ trực tiếp từ [`REF-02`](file:///d:/Gitlab/po-doc/trjumph_project/02_Masters/Models/DMV/references/01_original_references/DMV_face_origin_02_night_front_soft.jpg) (`lip_gap ≤ 0.01 × IPD`, `total_lip_height ≈ 0.30–0.33 × IPD`, `eye_to_menton ≈ 1.55–1.60 × IPD`).
  - **Trạng thái đối chiếu với `REF-06C` & `REF-01`:** Dùng pose/blendshape mở hàm nhẹ (`lip_gap ≈ 0.12–0.15 × IPD`) khi so sánh 1:1 với hai ảnh lõi — **tuyệt đối không bake trạng thái hé môi vào neutral mesh**.
- **Khoang miệng & Cung răng (`AN-02`, `LOCKED_RULE`):**
  - Phải có khoang miệng kín, lưỡi, nướu và hàm trên/dưới đầy đủ để hỗ trợ mở hàm và cười lộ răng.
  - **Chứng cứ răng cửa trực tiếp từ `REF-06C` và `REF-01C`:** Khi môi hé nhẹ, lộ rõ **cạnh cắn của 4 răng cửa trên** — kích thước đều, hơi vuông bo góc mềm, thẳng hàng, **không hô, không thưa**, cạnh cắn nằm ngang đều nhẹ ngay dưới viền môi trên.

---

## 7. Lớp 7 — Soft Tissue, Cheek, Ear & Neck Continuity DNA
- **Mô mềm má (`FA-07`):** Thể tích má tập trung mềm ở **vùng má giữa và má dưới (baby-fat / buccal fullness nhẹ)** tạo đường viền khuôn mặt tròn đầy trẻ trung (`REF-06C`, `REF-01`, `REF-02`, `REF-04`). Rãnh lệ (`tear trough`) và rãnh mũi–má (`nasolabial fold`) gần như phẳng mượt ở trạng thái neutral — **không nặn hốc má sâu hay rãnh cười hằn**.
- **Chuyển tiếp hàm–cổ:** Chuyển tiếp từ cằm và góc hàm xuống cổ thanh mảnh, thon gọn (`REF-01`, `REF-04`, `REF-05`), cơ ức–đòn–chũm (`SCM`) hiện cực nhẹ tự nhiên.
- **Tai (`AN-03`):** Dù phần vành trên của tai bị tóc che (giữ `CXM` theo giải phẫu nữ Á Đông chuẩn, ôm sát đầu không vểnh), các ảnh `REF-01`, `REF-04`, `REF-06C` đều cho thấy **dái tai nhỏ gọn ôm sát đầu (`small attached earlobe`)**, nằm ngang tầm giữa cánh mũi và khóe miệng, có xỏ khuyên nhỏ.
- **Giao diện nối thân (`Interface Lock`):** Dải cổ **`Z = [1.36, 1.39] m`** giữ bất biến tuyệt đối (`delta ≤ 3 µm`) để khớp khít hoàn toàn với Làn Thân (`DMV_BODY_DNA_v002`).

---

## 8. Lớp 8 — Surface Morphology, Skin & Identity Marks DNA
- **Tông da & Vật liệu cơ sở (`SU-01`):** Da sáng ấm Đông Á, mịn đều, đồng bộ hoàn toàn với Làn Thân tại biên cổ `Z = 1.36–1.39 m`:
  - Base Albedo tham chiếu (`CXM` dưới Cycles AgX): `Linear RGB ≈ [0.64, 0.45, 0.36]`, không trắng bệch kiểu flash cháy sáng (`REF-06` bị flash mạnh nên không lấy trực tiếp giá trị pixel làm albedo).
  - Subsurface Scattering: `Random Walk` (`Weight ~0.25`, `Scale ~0.005–0.006 m`, `Radius [1.0, 0.35, 0.22]`), có độ ửng hồng ấm tự nhiên ở gò má, chóp mũi và vành tai.
  - Micro-detail: lỗ chân lông siêu mịn vùng cánh mũi–má trong (`REF-06C` thấy rõ kết cấu da thật, không láng nhựa), `Roughness ~0.35–0.44` (vùng chữ T/chóp mũi bóng ẩm nhẹ hơn vùng má).
- **Tách biệt lớp Trang điểm (`SU-02`):**
  - Mắt thật (mống mắt nâu rất sẫm/đen ấm tự nhiên như `REF-06C`; hiệu ứng nâu sáng hơn ở `REF-01` do ánh sáng/lens).
  - Eyeliner đuôi mảnh, mascara mi trên/dưới, phấn má hồng đào và son hồng đất/hồng đỏ (`REF-06C`, `REF-01`) là **lớp texture/shader trang điểm có thể bật/tắt**, không bake thành màu da gốc hay hình khối mesh.
- **Nốt ruồi & dấu bề mặt (`CXM` — BẮT BUỘC XÁC MINH):**
  - `REF-01` (`01_corset`) có **1 nốt ruồi nhỏ rõ ở vùng má dưới / cạnh hàm bên phải ảnh** (phía trái giải phẫu mẫu).
  - `REF-06C` (`06_night_front_crop`) có **chấm nốt nhỏ mờ ở má dưới bên trái ảnh** (gần khóe miệng) và chấm cực nhỏ dưới mắt phải ảnh.
  - **Quy tắc:** Gắn nhãn **`CẦN XÁC MINH`** — chưa khóa nốt ruồi nào vào albedo gốc cho tới khi chủ dự án (Gon) xác nhận giữ hay bỏ và xác nhận có lật gương giữa bộ ảnh selfie `02–06` với `01` hay không.

---

## 9. Lớp 9 — Facial Biomechanics & Expression Deformation DNA
- **Identity Core Neutral duy nhất (`EX-01`, `LOCKED_RULE`):** Một mesh neutral duy nhất (mắt mở tự nhiên nhìn thẳng, môi khép nhẹ như `REF-02`, mày thả lỏng, cổ thẳng) là nguồn gốc cho toàn bộ rig/blendshape; mọi kiểm thử phải reset chính xác về neutral (`delta ≈ 0`).
- **Bộ 6 biểu cảm kiểm chuẩn bắt buộc (`EX-02`, cổng `NT-02`):**
  1. **Nhắm mắt (`Blink / Eyes Closed`):** Mí trên hạ ôm sát cầu mắt, không hở khe, không xuyên giác mạc, mi bám da.
  2. **Môi hé nhẹ DMV Signature (`Relaxed Parted`):** Khớp đúng tỷ lệ `REF-06C` & `REF-01` (`lip_gap ≈ 0.12–0.15 × IPD`), lộ cạnh cắn 4 răng cửa trên mà không méo cung Cupid.
  3. **Cười nhẹ khép môi (`Soft Smile`):** Nâng nhẹ khóe miệng, tăng nhẹ độ đầy gò má & bọng mắt dưới, giữ nguyên nhận diện DMV.
  4. **Cười lộ răng (`Open Smile`):** Lộ hàm răng trên cân đối, không xuyên môi/răng, rãnh mũi–má hình thành tự nhiên rồi biến mất hoàn toàn khi reset.
  5. **Nhíu mày (`Brow Furrow`):** Nếp nhăn gian mày nhẹ, không làm gãy topology vùng `glabella`.
  6. **Mở hàm vừa & lớn (`Jaw Open Mid/Wide`):** Trục xoay khớp thái dương–hàm (`TMJ`) hợp lý, cằm dịch xuống-ra sau nhẹ, khoang miệng và lưỡi không xuyên thủng.

---

## 10. Lớp 10 — Hair System & Scalp Interface DNA
- **Tách biệt hoàn toàn khỏi Identity Core (`HA-01`, `HA-02`, `LOCKED_RULE`):** Tóc là hệ groom/mesh độc lập bám trên `scalp`, có thể bật/tắt hoặc đổi kiểu mà **tuyệt đối không làm biến dạng lưới mặt, trán, mắt hay tai**.
- **Đặc trưng tóc nhận diện DMV (2 biến thể gốc):**
  - **Biến thể A (`REF-01` & `DMV_profile_v002`):** Dài qua vai, màu nâu đen ấm, uốn sóng nhẹ tự nhiên, mái bay bồng rẽ lệch (phủ mềm phía bên trái ảnh / mắt phải mẫu).
  - **Biến thể B (`REF-06` / bộ đêm):** Dài qua vai, màu đen/nâu rất đậm, thẳng tự nhiên hơi lơi, cùng hướng mái rủ lệch sang bên trái ảnh.
- **Ràng buộc kỹ thuật:** Chân tóc bám mượt vùng scalp (không hở khoảng trống giữa tóc và da đầu), không xuyên trán/má/tai/cổ ở cả trạng thái nghỉ lẫn khi đổi biểu cảm/xoay cổ (`NT-03`).

---

## 11. Giao thức Đo lường & Kiểm định Chuẩn hóa cho Mọi AI Agent (`H1`–`H7`)

Để đảm bảo **mức độ nhất quán có thể đo lường** giữa các AI Agent độc lập, mọi bản dựng đầu DMV bắt buộc chạy đủ 7 giao thức sau:

| Mã | Tên giao thức | Cách thực hiện & Tiêu chuẩn đạt |
|---|---|---|
| **`H1`** | **2D Landmark Ratio Audit** | Render trực giao/chân dung (`85 mm`) góc chính diện của mesh (cả **neutral khép môi** và **pose hé môi nhẹ**), chạy `MediaPipe FaceLandmarker 478`, đối chiếu 12 tỷ lệ `R01–R12` ở Mục 1.1 (mục tiêu nằm trong dải đo của `REF-06C`/`01`/`02`). |
| **`H2`** | **3D Boundary & Coordinate Lock** | Kiểm trên Blender 5.3 (`meters`, `+Z up`, `-Y front`): vùng cổ `Z ∈ [1.36, 1.39] m` lệch tối đa **`≤ 3 µm`** so với baseline `v791`; đỉnh sọ Body `Z ≥ 1.645 m` bất biến; tổng chiều cao vẫn khóa `165.0 ± 0.2 cm`. |
| **`H3`** | **Symmetry & Controlled Asymmetry Audit** | Đo lệch trục `X` của khung xương/mesh neutral ở các cặp mốc chính (mắt, cánh mũi, khóe miệng, góc hàm): đảm bảo cân đối tự nhiên, không méo lệch ngoài chủ ý. |
| **`H4`** | **BVH Anatomical Contact & Clearance** | Kiểm giao cắt BVH (`0` face overlap ngoài tiếp xúc chủ ý) cho 4 cặp: `eyelid ↔ eyeball/cornea`, `eyelash ↔ eyelid_skin`, `lips ↔ teeth/tongue`, `hair ↔ scalp/face/ears`. |
| **`H5`** | **Multi-Angle Clay & Optical Compensation Audit** | Render **clay xám không tóc** 5 góc (`0°`, `±45°`, `±90°`, `180°`) + render đối chiếu có camera khớp góc `REF-06C`, `REF-01`, `REF-02`, `REF-04`, `REF-05`. Lưu ý bù trừ quang học: bộ đêm `02–06` chụp cự ly gần (`~28–40 mm` tương đương) nên mũi/môi trên ảnh nhìn to hơn một chút so với camera chân dung `85 mm` — **không ép mũi quá to theo méo góc rộng của ảnh selfie**. |
| **`H6`** | **Expression & Neutral-Reset Integrity (`NT-02`)** | Kích hoạt đủ 6 biểu cảm ở Mục 9, kiểm BVH/topology/nhận diện ở góc `0°` và `±45°`, sau đó reset rig về `0` và xác nhận mesh khớp lại 100% neutral (`max delta < 1e-5 m`). |
| **`H7`** | **Hair-Swap & Material-Decoupled Audit (`NT-03`, `NT-04`)** | Render cùng camera/ánh sáng với 3 trạng thái: (1) Tắt tóc (clay & da), (2) Tóc chuẩn, (3) Kiểu tóc biến thể; xác nhận Identity Core không đổi và mở lại `.blend` sạch không lỗi phụ thuộc. |

---

## 12. Quy trình Tái tạo Không phụ thuộc Trí nhớ (Stateless Agent Reconstruction Protocol)

Một AI Agent mới hoàn toàn (không biết bất kỳ lịch sử trao đổi nào trước đó) thực hiện đúng 6 bước sau để tái tạo đầu DMV:
1. **Nạp & Kiểm hash nguồn:** Đọc `DMV_HEAD_DNA_v002.json`, xác minh `SHA-256` của đủ 6 ảnh gốc (`REF-01` đến `REF-06C`) và kiểm tra đường dẫn baseline Blender 5.3 (`v791`).
2. **Khóa ranh giới trước khi nặn:** Khóa mặt nạ (freeze mask) toàn bộ thân dưới `Z ≤ 1.39 m` (đặc biệt dải cổ `1.36–1.39 m`, `≤ 3 µm`) và crown `≥ 1.645 m`.
3. **Dựng khối vĩ mô (Macro Form — Clay không tóc):** Chỉnh hình khối tổng thể mặt bầu ngắn, tầng mặt dưới gọn, gò má mềm, đường hàm thu gọn (`R11`, `R12`), đối chiếu song song `REF-06C`, `REF-01`, `REF-02` (môi khép) và `REF-04`/`05` (3/4 & ngước).
4. **Điêu khắc Identity Signatures (Mắt – Mũi – Môi – Răng):** Áp dụng đúng Lớp 4–6 (mí lót hẹp, canthal tilt `+4.5°..+6.8°`, bọng mắt nhẹ, gốc mũi thấp mềm, đầu mũi tròn hơi hếch, môi dày hẹp ngang tỷ lệ `0.60–0.66`, 4 răng cửa trên đều). Chạy **`H1` + `H2` + `H3` + `H4` + `H5`** trước khi đụng vào vật liệu.
5. **Trình duyệt Neutral (`NT-01`):** Gửi bộ render clay 5 góc + bảng đối chiếu tỷ lệ `H1` + ảnh so song song với `REF-06C`/`REF-01`/`REF-02`/`REF-04` để chủ dự án (Gon) duyệt. **Dừng tại đây nếu chưa được duyệt neutral.**
6. **Hoàn thiện Lớp biến thể (`NT-02` → `NT-04`):** Chỉ sau khi neutral được duyệt mới triển khai Facial Rig (Lớp 9, kiểm `H6`), Hair System tách biệt (Lớp 10, kiểm `H7`) và Skin/Makeup Shader (Lớp 8, đồng bộ màu cổ với Làn Thân).

---

## 13. Danh mục `CẦN XÁC MINH` (`CXM` — Chưa khóa, cần chủ dự án quyết định)
1. **Số đo 3D tuyệt đối (`M01`–`M13`):** Toàn bộ kích thước tuyệt đối bằng `mm`/`cm` vẫn là `UNKNOWN` cho tới khi neutral mesh được Gon duyệt và đo độc lập trên Blender 5.3.
2. **Nốt ruồi má & quy ước lật gương ảnh gốc:** Vị trí nốt ruồi ở `REF-01` (má dưới phải ảnh) và chấm mờ ở `REF-06C` (má dưới trái ảnh) chưa thống nhất; cần Gon xác nhận có giữ nốt ruồi làm dấu nhận diện cố định không và xác nhận bộ ảnh selfie đêm `02–06` có bị lật gương ngang hay không.
3. **Góc nghiêng 90° (`Right/Left Profile`) & Hộp sọ sau (`CR-01`):** Bộ ảnh gốc `01`–`06` chưa có ảnh chụp nghiêng 90° chuẩn và ảnh sau đầu; ảnh `DMV_head_3views_camera.png` chỉ đang là tham chiếu phụ tầng 4 (`E_CXM`).
4. **Cấu trúc vành tai trên & đường chân tóc thật (`AN-03`, `HA-01`):** Phần trên của tai và đường chân tóc trán bị tóc che trong toàn bộ 6 ảnh gốc.
5. **Tỷ lệ đầu–thân chính xác (`M02`):** Đồng bộ với `CONFLICT-04` của `DMV_BODY_DNA_v002` (`6.6` trên infographic AI cũ vs `~7.2–7.5` đầu trên `v005`).
6. **Tiêu cự & thông số camera ảnh gốc:** Chưa có metadata EXIF hiệu chuẩn ống kính của `REF-01`–`REF-06`.
7. **Màu da albedo thật & mức trang điểm mặc định (`SU-01`, `SU-02`):** Cần chốt mức makeup mặc định cho Master (mặt mộc tự nhiên vs makeup nhẹ kiểu `REF-06C`).
