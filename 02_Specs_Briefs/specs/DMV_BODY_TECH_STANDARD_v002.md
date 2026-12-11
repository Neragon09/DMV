# DMV Body Technical Implementation Standard (`v002`)

> **Tài liệu song song (JSON máy đọc):** [`DMV_BODY_TECH_STANDARD_v002.json`](DMV_BODY_TECH_STANDARD_v002.json)  
> **Phạm vi:** Tiêu chuẩn kỹ thuật dựng hình, topology, rig/skinning, trang phục hiệu chuẩn, ánh sáng/camera và xuất tệp cho **Làn Thân (`Z < 1.36 m`)** trong **Blender 5.3 Cycles**.  
> **Nguyên tắc phân tách:** Tài liệu này **chỉ quy định cách triển khai kỹ thuật 3D**; toàn bộ định nghĩa giải phẫu nằm tại [`DMV_BODY_DNA_v002.md`](DMV_BODY_DNA_v002.md), và toàn bộ ngưỡng nghiệm thu PASS/FAIL/CXM nằm tại [`DMV_BODY_ACCEPTANCE_v002.md`](DMV_BODY_ACCEPTANCE_v002.md).

---

## 1. Môi trường Chạy & Hệ tọa độ Chuẩn

- **Bộ chạy bắt buộc:** `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` (tuyệt đối không dùng bản portable 4.5 cũ).
- **Cờ chạy CLI chuẩn:** `--background --factory-startup -t 4`
- **Hệ tọa độ:**
  - Đơn vị: **Metric** (`1 BU = 1.0 m`).
  - Trục lên: **`+Z`**, mặt sàn gót chân trần chuẩn hóa tại **`Z = 0.000 m`**.
  - Hướng mặt trước nhân vật: **`-Y`**, mặt phẳng đối xứng trái/phải tại **`X = 0.000 m`**.

---

## 2. Quy chuẩn Lưới Gốc & Topology (100% Pure Quad)

- **Nguồn tạo lưới chuẩn:** `MPFB2 v2.0.18` (`gender = 0.0`, **`age = 0.50`** tương đương nữ ~25 tuổi — tuyệt đối không dùng `age = 0.22` vì tạo tỷ lệ trẻ em; `race.asian = 1.0`; rig `game_engine` 53 xương).
- **Quy tắc đa giác:**
  - **100% Quad** (`0` triangle, `0` n-gon) trên cả lưới nền lẫn lưới sau đánh giá (`Body` và `Unitard`).
  - **`0` non-manifold edges/vertices**, `0` đỉnh rời, `0` mặt trùng.
  - Tỷ lệ đỉnh bậc 4 (**Valence-4**) **`>= 97.0%`**; **`0` cực bậc cao (`valence >= 6`)**.
  - Các cực chuyển hướng bậc 3/5 chỉ đặt ở vùng biến dạng thấp; cấm đặt trực tiếp trên đỉnh ngực, nếp chân ngực hay đường gấp khớp chính.
- **Quy tắc luồng cạnh (Edge Flow):**
  - Vai/cơ delta: vòng đồng tâm chuyển mượt từ xương đòn qua hố nách.
  - Ngực & chân ngực: vòng đồng tâm quanh bầu ngực neo sạch vào vòng ngang lồng ngực tại nếp chân ngực (IMF).
  - Eo & hông: vòng ngang đều nhau qua khung sườn, eo cao, mào chậu và đỉnh mông.
  - Khuỷu tay & đầu gối: tối thiểu **3 vòng cạnh song song** tại nếp gấp khớp để không sụp thể tích khi co.
- **Quy tắc Scale (chống lỗi phóng đôi):** Khi chỉnh chiều cao tổng thể, **chỉ scale đối tượng `Armature` gốc** (tuyệt đối không scale đồng thời cả `rig` và `mesh` con), sau đó `Apply Scale` sạch và chuẩn hóa đáy gót về `Z = 0.000 m`.

---

## 3. Giao diện Tách làn Cổ (`Split-Lane Neck Interface — quad_v1`)

| Vùng | Ranh giới Z | Quyền sở hữu & Quy tắc khóa |
|---|---|---|
| **Làn Thân (Body Lane)** | `Z < 1.360 m` | Oci (local) toàn quyền chỉnh sửa & tối ưu. |
| **Vành đai Cổ Đóng băng** | **`1.360 m <= Z <= 1.390 m`** | **Khóa tuyệt đối — sai lệch tối đa `<= 3 µm` (`0.000003 m`).** Mọi thao tác sculpt, proportional edit, lattice, smooth trên Làn Thân phải mask `weight = 0.0` cho vùng `Z >= 1.360 m`. |
| **Làn Đầu (Head Lane)** | `Z > 1.390 m` | Đội ngũ phụ trách Làn Đầu (ChatGPT / GitHub) xử lý và ghép sau. |

---

## 4. Quy chuẩn Rigging, Skinning & Thứ tự Modifier

- **Hệ xương:** `game_engine` gồm đúng **53 xương biến dạng**, độ đối xứng trái/phải sai lệch **`<= 0.5 mm` (`0.0005 m`)**.
- **Quy tắc Skinning:**
  - Chuẩn hóa trọng số (`sum = 1.0`, tối đa `4` xương ảnh hưởng trên mỗi đỉnh).
  - **Chống kéo xé ngực khi giơ tay (`Upperarm Weight Bleed`):** Các đỉnh thuộc vùng ngực giữa (`Z ∈ [1.10, 1.28] m`, `Y < -0.02 m`, `|X| < 0.13 m`) phải có tổng trọng số `upperarm_l + upperarm_r <= 0.01`.
- **Thứ tự Modifier bắt buộc (từ trên xuống):**
  1. `Armature` (`preserve_volume = True`)
  2. `CorrectiveSmooth` (`smooth_type = 'LENGTH_WEIGHTED'`, `factor = 0.5`, `iterations = 4–6`, `rest_source = 'ORCO'`)
  3. `Subdivision Surface` (`Catmull-Clark`, `level = 1`)

---

## 5. Quy chuẩn Trang phục Hiệu chuẩn (Lightweight Matte 4-Way Stretch Gray Unitard)

- **Tham chiếu chuẩn:** [`DMV_unitard_gray_ghost_mannequin.jpg`](../references/03_reference_sheets/DMV_unitard_gray_ghost_mannequin.jpg).
- **Phương pháp dựng lưới:**
  - Trích trực tiếp từ lưới Quad của `Body` (giữ **100% Quad** và cùng luồng cạnh) phủ thân, **tay ngắn ngang bắp tay trên** *(theo chốt của Gon ngày 09/12/2026 khớp ảnh ghost-mannequin)* và chân dài đến mắt cá.
  - **CẤM** dùng `Shrinkwrap (OUTSIDE_SURFACE)` qua khe đùi trong vì gây hít vải chéo giữa hai đùi và tự giao cắt.
  - **Cách chuẩn:** Dùng `Displace` theo pháp tuyến đỉnh (`~1.2–2.0 mm`, vuốt mỏng ở cổ áo/cổ tay/cổ chân) + `Solidify` (`0.6–1.0 mm`, `offset = +1.0`), dùng chung **đúng bộ trọng số `Armature`** và **`CorrectiveSmooth`** với `Body`.
  - Tại khe đùi trong hẹp (`|X| < 0.035 m`, `Z ∈ [0.60, 0.76] m`), giới hạn biên độ `Displace` để tránh tự chạm mặt vải giữa hai đùi; kiểm chứng bằng giao thức `M5_BVH_CLEARANCE`.
- **Vật liệu Cycles (AgX):**
  - Màu nền xám trung tính lì (`~#7E8287`, `CXM` tinh chỉnh trong dải `#70747A`–`#8C9096`).
  - `Roughness = 0.78–0.85` (lì, không bóng nhựa), `Sheen = 0.15–0.25`, `Specular IOR Level = 0.25–0.35`.

---

## 6. Studio Cycles, Camera & Quy tắc Xuất tệp

- **Render:** `Cycles` (CPU + `OpenImageDenoise`), quản lý màu **`AgX`**, nền studio xám trung tính, ánh sáng 3 điểm mềm (5600K) không cháy sáng để đọc rõ khối ngực–eo–hông.
- **Camera chuẩn:** Tiêu cự **`85 mm`** (giảm méo phối cảnh), 5 góc turnaround (`FRONT`, `FRONT 3/4`, `RIGHT`, `BACK`, `REAR 3/4`) + ảnh zoom cận giải phẫu.
- **Định dạng xuất & lưu ý `.glb`:**
  - `.blend` (nguồn chỉnh sửa chính, **0 tệp `.blend1`**).
  - `.obj` + `.mtl` (giữ nguyên **100% Quad** để trao đổi DCC/ghép đầu).
  - `.glb` (glTF 2.0 dùng để xem nhanh; lưu ý chuẩn glTF luôn tự tam giác hóa khi xuất nên **chỉ kiểm định 100% Quad trên `.blend` và `.obj`**).
- **Sạch thư mục & Truy nguyên:** Không để tệp tạm/debug trong `P<N>_<Project>/03_Working/` hay `02_Masters/`; mọi gói review gửi Gon trong `P<N>_<Project>/04_Reviews/` phải có đủ hồ sơ truy nguyên 7 trường.
