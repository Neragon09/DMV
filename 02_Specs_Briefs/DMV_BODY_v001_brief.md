# Brief: DMV Body v001 — Phôi Body Trần Chuẩn Nông + Sâu (Genesis 9)

- **Dự án:** `P1_DMV_Model` · **Trạng thái:** Đang hoàn thiện Body trần (Nông + Sâu), chờ kiểm định 4 tư thế gập khớp (JCM) & phê duyệt của Gon.
- **Luồng:** Blender 5.3.0 cục bộ từ phôi gốc Daz Genesis 9 (`_RAW_G9_Amala.blend`), dựng và kiểm chứng tự động bằng Python (`DMV_BODY_v001_build.py`, `DMV_BODY_v001_verify.py`).

## 1. Câu hỏi Thiết kế & Mục tiêu
Xây dựng file **Body nguồn** (`DMV_BODY_v001.blend` — đánh số lại đồng bộ từ ứng viên `v013`) đạt chuẩn người thật khi **cởi bỏ hoàn toàn trang phục** ở cả **Tầng Nông** (số đo chuẩn, tỷ lệ lưng ngắn – chân dài, dáng đứng trung tính thẳng chân) lẫn **Tầng Sâu** (giữ nguyên toàn bộ khối xương-cơ giải phẫu Genesis 9, 95 shape keys / 80 JCMs / 27 Flexions, rốn & đầu ti HD3, xương quai xanh, hình khối bẹn–mu–nếp dưới mông).

## 2. Bộ Tham chiếu Đầu vào
- **Phôi gốc:** `P1_DMV_Model/03_Working/_RAW_G9_Amala.blend` (lưu SHA-256 trong `version_record.json`).
- **Hồ sơ số đo & DNA:** `P1_DMV_Model/DMV_profile_v002.json` (`165 cm`, `92–58–94 cm`) và `P1_DMV_Model/02_Specs_Briefs/specs/DMV_BODY_DNA_v005.md` (Chốt `Inseam 79.0 cm`, mục tiêu Body trần Nông + Sâu, ảnh đối chiếu vóc dáng `P1_DMV_Model/01_References/01_original_references/DMV_body_turnaround_5views_v005.png`).
- **Ghi chú tích hợp 4 file:** Bản hiện tại giữ tạm phần đầu + mắt/mi/miệng của phôi Amala để kiểm chiều cao `165.00 cm` và tỷ lệ cổ–vai; khi lắp vào `DMV_FULL_v001.blend`, phần đầu tạm của Body sẽ được tách/ẩn theo hợp đồng giao diện cổ với `DMV_HEAD`.

## 3. Phạm vi Thay đổi (What Changes)
1. Cân chỉnh chiều cao tổng `165.00 cm`, trục chân song song, bàn chân/ngón chân phẳng sàn `0°`, `True Crotch Inseam = 79.0 cm` (`Femur > Tibia`).
2. Thu bờ vai ngoài da về `35.0–38.5 cm` (`38.26 cm`), thu ngang lồng ngực ~`1.5 cm` và chuyển thể tích ra độ nhô bầu ngực tự nhiên (`Bust = 91.91–91.92 cm`), khóa `Waist = 58.00 cm`, `Hip ≈ 94.0 cm` (`W/D ≈ 1.52–1.55`).
3. Nắn mượt chuyển tiếp sườn – eo – hông – đùi trên; bổ sung xương quai xanh + hõm cổ chữ V, hình khối bề mặt vùng mu – bẹn – nếp dưới mông (Phương án A), và kích hoạt 3 morph HD3 chính chủ Daz (`Navel`, `NipplesFeminine`, `NipplesTipsFeminineLarge`).
4. Giữ nguyên 100% bề mặt sculpt Genesis 9 (không `Laplacian Smooth`) và đồng bộ delta lên toàn bộ 95 shape keys; gắn `CHILD_OF` cho mắt/mi/miệng theo xương `head`.

## 4. Phạm vi Khóa Nguyên trạng (Scope Lock)
- Tuyệt đối không sửa `01_Raw/`, `P1_DMV_Model/01_References/`, `_RAW_G9_Amala.blend` hoặc đẩy sang `05_Approved/` khi chưa có lệnh của Gon.
- Không lắp Unitard cho đến khi Gon xác nhận nghiệm thu xong Body trần 5 góc (`Skin` + `Clay`) và kiểm định 4 pose JCM.

## 5. Điểm CẦN XÁC MINH (CXM)
- [ ] **CXM-01:** Kiểm định biến dạng JCM 4 tư thế gập khớp (`DMV_BODY_v001_flexion_test.py`) — *chờ lệnh Gon chạy tiếp*.
- [ ] **CXM-02:** Vùng kín chuyên sâu (GeoGraft tách mở) chưa có bản miễn phí sạch tương thích Genesis 9 (hiện đang dùng hình khối bề mặt Phương án A).
- [ ] **CXM-03:** Tách/ẩn đầu tạm và khóa giao diện cổ khi ghép với `DMV_HEAD` & `DMV_HAIR` trong `DMV_FULL_v001.blend`.
