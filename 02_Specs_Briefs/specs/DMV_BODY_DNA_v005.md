# DMV Body DNA `v005` — Identity Master & Rest Mesh Validation Specification

> **JSON máy đọc đồng bộ:** [`DMV_BODY_DNA_v005.json`](DMV_BODY_DNA_v005.json)  
> **Trạng thái:** `PROPOSED_FOR_INDEPENDENT_REVIEW_NOT_APPROVED_GROUND_TRUTH`  
> **Phạm vi:** **Làn Thân (`Z < 1.360 m`)** — Vành đai cổ `Z ∈ [1.360, 1.390] m` đóng băng (`≤ 3 µm`).  
> **Nguyên tắc:** Không mở rộng tài liệu hình thức; giữ nguyên toàn bộ 10 lớp DNA (`v003`), 7 vùng Regional Anatomy (`v004`), Target Geometry & Identity Lock (`v004`), và đồng bộ dữ liệu kiểm chứng của Rest Mesh ứng viên **`DMV_BODY_QUAD_BASELINE_v005`** (cùng bản tiền kiểm động học `DMV_BODY_QUAD_DYNAMIC_v005`).

> **Kiến trúc file nguồn hiện hành:** [quy ước bốn file DMV](../README.md#dmv-four-file-architecture). Tài liệu này quản lý phần Body; vai trò file và quan hệ lắp ghép lấy từ đầu mối đó, không định nghĩa lại tại đây. Quy ước chia file không tự thay các số đo, kết quả QA hoặc hợp đồng cổ của candidate đang được mô tả.

## 1. Thông số Lõi Đã Khóa & Thực đo trên Ứng viên `v005`

| Thuộc tính | Phân loại khóa | Mục tiêu | Thực đo `v005` | Dung sai | Trạng thái |
|---|---|---:|---:|---|---|
| Chiều cao (Final Subsurf) | `PROPORTION_LOCK` | `165.0 cm` | **`165.00 cm`** | `± 0.20 cm` | **`PASS`** |
| Cân nặng metadata | `PROPORTION_LOCK` | `49.0 kg` | `null` *(Body Lane `42.61 L` / Toàn thân `46.75 L ≈ 49.08 kg`)* | N/A | **`NOT_TESTED`** |
| Vòng ngực (`MP-02`) | `PROPORTION_LOCK` | `92.0 cm` | **`92.12 cm`** *(Z=119.75)* | `± 0.50 cm` | **`PASS`** |
| Vòng eo (`MP-02`) | `PROPORTION_LOCK` | `58.0 cm` | **`57.97 cm`** | `± 0.50 cm` | **`PASS`** |
| Vòng mông (`MP-02`) | `PROPORTION_LOCK` | `94.0 cm` | **`94.00 cm`** | `± 0.50 cm` | **`PASS`** |
| `WHR` / `WBR` | `PROPORTION_LOCK` | `0.617` / `0.630` | **`0.617`** / **`0.629`** | `± 0.010` | **`PASS`** |
| Chiều dài trong chân (`Inseam`, đáy háng → sàn) | `PROPORTION_LOCK` | **`79.0 cm`** | **`79.00 cm`** *(chốt trên `v012`)* | `± 0.30 cm` | **`LOCKED (Gon 10/12/2026)`** |
| Vành đai cổ `1.36–1.39 m` | `ANATOMY_LOCK` | `<= 3 µm` | **`0.000000 m`** | `3 µm` | **`PASS`** |
| Topology 100% Quad | `ANATOMY_LOCK` | `100%` Quad, `0` cực `≥6`, `≥97%` Val-4 | **`100.0%` Quad** (`97.61%` Val-4) | Nghiêm ngặt | **`PASS`** |
| Lem trọng số tay vào ngực | `ANATOMY_LOCK` | `<= 0.01` | **`0.0000`** | `0.01` | **`PASS`** |
| Giao cắt `BVH` tư thế nghỉ | `ANATOMY_LOCK` | `0` | **`0`** | `0` | **`PASS`** |

> **Quyết định thiết kế Unitard (Gon — `10/12/2026`):** Chấp nhận bộ **Unitard mỏng bó sát tự nhiên như trên `v012`**, không cần sửa thiết kế Unitard (không cần làm phẳng/thêm cầu căng qua khe ngực).

## 1.5. Mục tiêu Cốt lõi Lõi Body Trần 3D — Chuẩn Nông + Sâu *(Chốt bởi Gon — `10/12/2026`)*

- **Nguyên tắc tiên quyết:** Làm chắc **nội tại Body trần (`nude base mesh`)** trước khi nói đến quần áo — kể cả khi cởi bỏ hoàn toàn lớp vải Unitard, không dùng vải/shader/ánh sáng để che lỗi, nhìn bằng mắt thường ở mọi góc vẫn phải ra **cơ thể phụ nữ thật** làm nền móng lâu dài cho toàn dự án (`G01–G12` và đổi pose mạnh).
- **2 tầng tiêu chuẩn bắt buộc:**
  1. **Tầng Nông (Tỷ lệ & Dáng đứng):** Chuẩn số đo `165.0 cm / 92.0–58.0–94.0 cm (± 0.2 cm)`, `Inseam 79.0 cm`, `Hip W/D ≈ 1.52–1.55`, `Crural < 1.00`, cung eo–hông–đùi liền mạch 1 nhịp, 2 chân thẳng trục song song và dáng đứng thả lỏng theo trọng lực như `v005`.
  2. **Tầng Sâu (Giải phẫu xương–cơ–mô mềm & Khớp động):** Đầy đủ chi tiết giải phẫu thật dưới da (xương đòn, hõm ức, xương bả vai, rãnh sống lưng, bầu ngực–mông mềm thật, khớp gối/xương bánh chè, mắt cá, gân gót, bàn tay/chân có khớp gân) và hệ biến dạng khớp (JCM) tự nhiên khi ngồi, nâng tay, vặn mình.
- **Định hướng phôi lõi & kỹ thuật:** Ưu tiên chuyển sang **phôi giải phẫu người thật điêu khắc sẵn (Daz Genesis 8.1/9 Starter miễn phí → Blender 5.3)**; chỉ dùng biến dạng tần số thấp để khớp số đo DMV (**tuyệt đối không chạy `Laplacian Smooth` làm phẳng mất chi tiết xương–cơ**). Giữ `v012` (MPFB2) làm bản đối chiếu/dự phòng.
- **Cổng nghiệm thu bắt buộc:** Luôn nghiệm thu bằng **Body trần 5 góc (Clay + Da thật, cởi bỏ Unitard)** đạt cả Nông + Sâu trước khi khoác lại Unitard hoặc chuyển sang bước thử trang phục.

## 2. Tham chiếu Tài liệu Thành phần (Không lặp lại nội dung)

- **7 vùng giải phẫu:** [`DMV_REGIONAL_ANATOMY_ATLAS_v004.md`](DMV_REGIONAL_ANATOMY_ATLAS_v004.md)
- **Target Geometry & Khóa nhận diện:** [`DMV_TARGET_GEOMETRY_ATLAS_v004.json`](DMV_TARGET_GEOMETRY_ATLAS_v004.json), [`DMV_IDENTITY_LOCK_REGISTRY_v004.json`](DMV_IDENTITY_LOCK_REGISTRY_v004.json), [`DMV_LOCAL_GEOMETRY_CONTRACT_v004.json`](DMV_LOCAL_GEOMETRY_CONTRACT_v004.json)
- **Giao thức đo chuẩn:** [`DMV_MEASUREMENT_PROTOCOL_v003.md`](DMV_MEASUREMENT_PROTOCOL_v003.md)
- **Tiêu chuẩn Kỹ thuật & Nghiệm thu tách riêng:** [`DMV_BODY_TECH_STANDARD_v002.md`](DMV_BODY_TECH_STANDARD_v002.md), [`DMV_BODY_ACCEPTANCE_v002.md`](DMV_BODY_ACCEPTANCE_v002.md)
