# DMV — Hồ sơ Model Master, Trạng thái & Bộ công cụ Hiện hành

> Tài liệu hợp nhất duy nhất cho người mẫu chuẩn **DMV** trong `trjumph_project`.  
> Mọi tài liệu/lịch sử các vòng thử nghiệm cũ (`v001`–`v392`, `EXP-001`) và sản phẩm review đã được gom về [`05_Reviews/DMV_Reviews_And_Archive/`](../../../05_Reviews/DMV_Reviews_And_Archive/).

---

## 1. Nhận diện & Hồ sơ Số đo Chuẩn (`v002`)

- **Con trỏ hiện hành:** [`DMV_profile_current.json`](DMV_profile_current.json)
- **Hồ sơ chi tiết:** [`DMV_profile_v002.json`](DMV_profile_v002.json)
- **Ảnh gốc nhận diện lõi (đã duyệt):** [`01_Raw/DMV_orgin_face_model (1).jpg`](../../../01_Raw/DMV_orgin_face_model%20(1).jpg) *(cùng bộ `(1)`–`(6)` trong `01_Raw/`)*
- **Infographic thiết kế tổng hợp:** [`01_Raw/Vietnamese Lingerie Design Infographic.png`](../../../01_Raw/Vietnamese%20Lingerie%20Design%20Infographic.png)

| Thông số | Giá trị áp dụng (`v002`) | Ghi chú |
|---|---|---|
| **Chiều cao** | **165 cm** | Kiểm chứng trên mesh theo protocol convex-hull |
| **Cân nặng** | **49 kg** | Thuộc tính metadata hồ sơ (không suy từ mesh) |
| **Ba vòng** | **92 – 58 – 94 cm** | Ngực 92 cm / Eo 58 cm / Mông 94 cm |
| **Ngoại hình & Dấu hiệu** | Mặt trái xoan, tóc nâu đen uốn sóng, da sáng ấm | Hình xăm bướm đen ở hông phải ảnh + chữ *"chiếc Vy"* đỏ nhạt; lắc chân bạc |

---

## 2. Trạng thái Mới nhất (Cập nhật `05/12/2026`)

- **Trạng thái Master 3D:** **Đang nghiên cứu (`CHƯA DUYỆT MASTER`)** — xem chi tiết tại [`specs/DMV_NATIVE_CURRENT_STATUS.md`](specs/DMV_NATIVE_CURRENT_STATUS.md).
- **Mốc review 3D gần nhất:** [`DMV_NATIVE_PROGRESS_v016`](../../../05_Reviews/DMV_Reviews_And_Archive/reviews_exp001/DMV_NATIVE_PROGRESS_v016/five_views.png) (Blender 5.3.0 Cycles, đạt hình học 165 / 92–58–94 cm, 0 giao cắt da–áo, rig 53 xương; vẫn chưa đạt likeness khuôn mặt, tóc, da và chất liệu vải theo `origin (1)`).
- **Định nghĩa mục tiêu & Kế hoạch chạy tiết kiệm:** [`specs/DMV_WORKLOAD.json`](specs/DMV_WORKLOAD.json) & [`specs/DMV_WORKLOAD.md`](specs/DMV_WORKLOAD.md).

---

## 3. Cấu trúc Thư mục `02_Masters/Models/DMV/`

| Thành phần | Nội dung |
|---|---|
| `README.md` | Tài liệu hợp nhất này |
| `DMV_profile_v002.json`, `DMV_profile_current.json` | Hồ sơ thông số thiết kế & con trỏ hiện hành |
| [`specs/`](specs/) | Đặc tả hiện hành (`DMV_WORKLOAD.json`, `DMV_GOAL.md`, `DMV_CONTINUITY.md`, `DMV_GEMINI_CONTROL.*`, `DMV_TARGET_DEFINITION_v001.json`, `OCI_HEAD/`, `GEMINI_HEAD/`, `templates/`) |
| [`tools/`](tools/) | 19 script mới nhất đang dùng (`run_dmv_workload.py`, `dmv_blender_worker.py`, `dmv_run_approved.py`, `validate_dmv_body.ps1`, `workspace_paths.py`, bộ `test_dmv_*.py`, `audit_garment_surface.py`, v.v.) |

---

## 4. Lệnh Chạy & Kiểm tra Nhanh

- **Kiểm tra bộ test đơn vị của pipeline DMV:**
  ```powershell
  python -m unittest discover -s 02_Masters/Models/DMV/tools -p "test_dmv_*.py"
  ```
- **Chạy kiểm định hình học body (Blender 5.3):**
  ```powershell
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File 02_Masters/Models/DMV/tools/validate_dmv_body.ps1
  ```
- **Chạy workload tiết kiệm (`DMV_WORKLOAD.json`):**
  ```powershell
  python 02_Masters/Models/DMV/tools/run_dmv_workload.py
  ```

## DMV Head — bộ nghiên cứu được giữ lại

Đọc [bàn giao Head](specs/DMV_HEAD_RESEARCH.md) để biết kết luận, phương án đã loại, giới hạn bằng chứng và bước tiếp nhận. [Head DNA v002](chatgpt_head/DMV_HEAD_DNA_v002.md) / [JSON](chatgpt_head/DMV_HEAD_DNA_v002.json) là draft; các số liệu mới còn CXM. [Công cụ QA và runtime](chatgpt_head/runtime/README.md) cung cấp test offline và bootstrap Linux có pin hash.

Quy định nghiệm thu NT-01–04 và workflow WP-01–08 lấy từ [AGENTS.md](../AGENTS.md). Việc tiếp nhận code/tài liệu không xác nhận nhận diện hoặc Master. Các nguồn `02_Masters/...` trong DNA thuộc workspace cha, không có sẵn trong clone độc lập.

Nhánh Head cũ được lưu tại [tag archive/chatgpt-head-20261210](https://github.com/Neragon09/DMV/tree/archive/chatgpt-head-20261210). Tên thư mục `chatgpt_head/` được giữ để ổn định đường dẫn; không yêu cầu duy trì nhánh cùng tên. Đợt chắt lọc không nhập workflow thử nghiệm, Body v005/v006, ảnh, mesh hoặc `.blend`.
