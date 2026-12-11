# Báo cáo Regression Audit (`v001` → `v002` → `v003`)

> **JSON máy đọc đồng bộ:** [`DMV_REGRESSION_AUDIT_v001_v002_to_v003.json`](DMV_REGRESSION_AUDIT_v001_v002_to_v003.json)  
> **Sổ mâu thuẫn dữ liệu:** [`DMV_DATA_CONFLICT_LEDGER_v003.json`](DMV_DATA_CONFLICT_LEDGER_v003.json)  
> **Ngày kiểm toán:** `2026-12-09` (WP-01)

---

## 1. Kiểm tra Toàn vẹn Thông số Lõi Đã Khóa (`DMV_profile_v002.json`)

| Thông số đã khóa | `DMV_profile_v002` | `v001` | `v002` | `v003` | Trạng thái |
|---|---:|---:|---:|---:|---|
| Chiều cao (`height_cm`) | `165.0` | `165.0` | `165.0` | `165.0` | **GIỮ NGUYÊN TUYỆT ĐỐI** |
| Cân nặng metadata (`weight_kg`) | `49.0` | `49.0` | `49.0` | `49.0` | **GIỮ NGUYÊN TUYỆT ĐỐI** |
| Vòng ngực (`bust_cm`) | `92.0` | `92.0` | `92.0` | `92.0` | **GIỮ NGUYÊN TUYỆT ĐỐI** |
| Vòng eo (`waist_cm`) | `58.0` | `58.0` | `58.0` | `58.0` | **GIỮ NGUYÊN TUYỆT ĐỐI** |
| Vòng mông (`hip_cm`) | `94.0` | `94.0` | `94.0` | `94.0` | **GIỮ NGUYÊN TUYỆT ĐỐI** |

---

## 2. Danh sách 6 Hồi quy & Sai lệch Thực tế phát hiện từ `v001` sang `v002`

| Mã | Nhóm hồi quy | Mức độ | Phát hiện thực tế (`v001` → `v002`) | Biện pháp khắc phục trong `v003` |
|---|---|---|---|---|
| **`REG-01`** | Mất thuộc tính (`LOST_ATTRIBUTES`) | **HIGH** | Mất `neck_circumference_cm` (`29–32 cm`); đẩy `hand_length_cm` (`15–17 cm`) và `foot_length_cm` (`22–24 cm`) xuống văn bản tự do; bỏ bảng 2D silhouette `v005` (14 mốc `FRONT` + 23 mốc `RIGHT`). | Khôi phục đầy đủ thành thuộc tính chuẩn 14 trường trong Layer 01 (`CXM`), và giữ bảng tham chiếu 2D `v005` có gắn nhãn che khuất tay/tóc. |
| **`REG-02`** | Trôi pose tham chiếu (`REFERENCE_POSE_DRIFT`) | **HIGH** | `v001` có pose **`hip_tilt_hand_on_hip`** (biến dạng eo–hông bất đối xứng theo `Elegant Gray Jumpsuit Studio Portrait.png`); `v002` đổi sang `elbow_bend_90` làm mất bài kiểm tra nghiêng hông. | Khôi phục **`hip_tilt_hand_on_hip`** thành Pose chuẩn #3 song song với `elbow_bend_90` (Pose #2), đảm bảo đủ 5 kịch bản động học. |
| **`REG-03`** | Trôi dải số đo / mâu thuẫn trang phục không ghi biên bản | **MEDIUM** | `shoulder_width_cm` tự nới `[35, 38]` → `[35, 38.5]`; `inseam_cm` dịch `[75, 80]` → `[74.5, 79.0]`; tay áo unitard bị mâu thuẫn giữa `v001` (*short upper-arm sleeves*) và `TECH_STANDARD_v002` (*long sleeve*). | Ghi toàn bộ vào `DMV_DATA_CONFLICT_LEDGER_v003.json`, giữ `CXM` (không tự khóa) và đánh dấu mâu thuẫn tay áo unitard (`CONF-09`) chờ Gon chốt. |
| **`REG-04`** | Mơ hồ giao thức đo (`MEASUREMENT_PROTOCOL_AMBIGUITY`) | **HIGH** | Subdivision làm co chiều cao `0.24 cm` (`165.00 → 164.76 cm`); quét `underbust` lấy cực tiểu `[110, 116]` bị tụt xuống `Z=110 cm` (`70.70 cm`); hộp kiểm tra lem trọng số ngực bắt nhầm đỉnh nách/tay trong (`1.0`). | Ban hành chuẩn đo độc lập **WP-02** (`DMV_MEASUREMENT_PROTOCOL_v003`): khóa trạng thái lưới đo, tách điểm chân ngực IMF đúng giải phẫu, lọc thuần đỉnh thân cho kiểm tra lem trọng số. |
| **`REG-05`** | Trộn lẫn Nhận diện Da & Thông số Shader | **MEDIUM** | `v002` Layer 10 gộp trực tiếp tham số Cycles BSDF (`linear RGB`, `SSS scale_m`, `roughness`) vào Body DNA. | Tách hoàn toàn **Skin Identity** (Layer 10 trong `DMV_BODY_DNA_v003`) khỏi thông số shader trong Technical Standard. |
| **`REG-06`** | Thiếu quản trị dữ liệu 14 trường | **HIGH** | `v001`/`v002` dùng 1 trường `value` duy nhất, dễ lẫn giữa `Target Value`, `Observed Value` (đo từ mesh) và `Verified Value`. | Áp dụng bắt buộc **lược đồ 14 trường** cho mọi thuộc tính trong `v003`; tách tuyệt đối `target_value` và `observed_value`. |
