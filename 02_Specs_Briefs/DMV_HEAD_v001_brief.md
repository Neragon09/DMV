# Brief: DMV Head v001 — hình khối trung tính

- **Dự án:** `P1_DMV_Model` · **Trạng thái:** Đã được Gon cho thực hiện bước 1–4; chờ kết quả dựng và kiểm độc lập.
- **Luồng:** Blender 5.3 cục bộ, dựng/fitting bằng script và render clay; không dùng ComfyUI hoặc mô hình tạo sinh cho dữ liệu Daz.

## 1. Câu hỏi thiết kế và mục tiêu

Từ phôi Genesis 9 đã chọn, có thể tạo file đầu–cổ riêng, khớp nhận diện DMV theo nguồn ưu tiên và giữ khả năng ghép với Body mà không sửa các file nguồn hay không? Đợt này cần một ứng viên hình khối trung tính để Gon đánh giá hướng dựng; chưa nghiệm thu facial rig, tóc hoặc Head Master.

## 2. Tham chiếu đầu vào

- **Model:** `P1_DMV_Model/03_Working/_RAW_G9_Amala.blend`, SHA-256 trong JSON đi kèm. Head DNA tại `P1_DMV_Model/02_Specs_Briefs/specs/head/DMV_HEAD_DNA_v002.md`; profile v002 là ràng buộc thân, không dùng ba vòng để suy số đo đầu.
- **Nhận diện:** `P1_DMV_Model/01_References/INDEX.md` là nguồn chuẩn. Ảnh #6 crop + bản đầy đủ ưu tiên 1; #1 + crop ưu tiên 2; (02)–(05) bổ sung. Bảng đầu ba góc dùng đối chiếu thiết kế đầu/tóc, không phải camera hoặc giải phẫu đã hiệu chuẩn.
- **Body đối chiếu:** `P1_DMV_Model/03_Working/DMV_BODY_v001.blend` là file đang thay đổi (đánh số lại từ ứng viên v013). Chỉ đọc; ghi hash thực ở lúc kiểm giao diện. Không ghim nó thành nguồn dựng Head.
- **Garment:** Không áp dụng trong lượt đầu–cổ clay. Không hiển thị thân hoặc trang phục để thay thế kiểm đầu.
- **Pose/camera:** Hình dạng nghỉ của rig; camera nguồn tương ứng được fit có ghi giả thuyết. Bộ kiểm gồm front, ¾ trái/phải, profile trái/phải; thêm back để đọc sọ sau. Vùng không có ảnh thật chỉ kiểm hợp lý, giữ CXM.
- **Scene:** Studio clay xám trung tính; không tóc, không texture nhận diện, ánh sáng ổn định giữa baseline và candidate. Không đổi camera để che sai hình học.
- **Baseline:** Đầu–cổ tách từ nguồn RAW trước fitting; lưu kiểm đối chiếu cùng điều kiện. Ảnh nguồn hé môi phải được so ở trạng thái biểu cảm tương ứng, không tự khóa khe môi nghỉ theo ảnh.

## 3. Phạm vi thay đổi

1. Kiểm dữ liệu Genesis 9 thật và lập giao diện Head/Body: đơn vị, trục, transform, rig, vòng biên cổ, topology/vertex mapping và tỷ lệ tương quan. Không mặc định dùng dải cổ hay mapping của v791.
2. Tạo đầu–cổ riêng cùng mắt, mí/mi và cấu trúc miệng cần giữ; bảo toàn phụ thuộc rig cần thiết. Không để thân đầy đủ lẫn trong sản phẩm Head.
3. Fitting hình khối chính rồi mắt–mũi–môi–má theo thứ tự nguồn đã chốt. Giữ chi tiết giải phẫu; phương án vùng khuất phải ghi là giả định CXM.
4. Xuất clay không tóc, ảnh đối chiếu và báo cáo; kiểm lại nguồn `.blend` ở phiên Blender mới. Chỉ báo phần thực sự đã làm/kiểm.

## 4. Phạm vi giữ nguyên

- Không sửa, ghi đè hoặc thêm tệp vào `01_Raw/`, `P1_DMV_Model/01_References/`, nguồn RAW, Body v013 hoặc `P<N>_<Project>/05_Approved/`.
- Giữ nguyên thứ tự ảnh, dữ liệu R01–R12 chưa kiểm chứng, trạng thái M01–M13 UNKNOWN và mọi cổng nghiệm thu đã có.
- Không áp delta/vertex IDs/receipt FACE009 hoặc v791 lên Genesis. Nếu cần thay topology, phải ghi rõ lineage/mapping; không tự coi số đỉnh bằng nhau là tương thích.
- Không cài thêm, bật dispatch/lịch, đổi lane hoặc phê duyệt Master trong lượt này. Mọi tệp tạm/crop/zoom/log đặt trong Scratch ngoài Working/Masters.

## 5. Phần CẦN XÁC MINH

- Quyền asset Amala và phạm vi tự động hóa: giữ CXM trong provenance; không dùng nội dung Daz làm đầu vào ML/tạo sinh và không upload công khai.
- Camera/tiêu cự, lật gương, bất đối xứng bị tóc che; tai, chân tóc, sọ sau và profile thiếu ảnh thật. Được dựng phương án giả định có nhãn CXM theo chỉ thị tiếp tục, không nâng thành đo thực.
- Trạng thái nghỉ miệng, hình học tuyệt đối M01–M13 và mức khớp nhận diện: chưa được duyệt. Không đặt ngưỡng mm/độ/tỷ lệ hoặc điểm giống mới để tự cho PASS.
- Giao diện Genesis Head/Body chưa được đo; vòng biên cổ mở có chủ ý phải được phân biệt với lỗ lưới bất thường. Chưa coi ứng viên Head là ghép đạt với Body.

## 6. Đầu ra và kiểm định

- `P1_DMV_Model/03_Working/DMV_HEAD_v001.blend` cùng script dựng tái lập và cấu hình; `.obj`/`.glb` nếu xuất được đúng rig/phạm vi, ghi giới hạn riêng.
- `P1_DMV_Model/04_Reviews/DMV_HEAD_v001/`: ảnh Cycles clay front, ¾, profile (hai bên để kiểm bất đối xứng), back; đối chiếu baseline/candidate/ảnh nguồn; báo cáo geometry, giao diện, provenance và fresh reopen. Ảnh crop/zoom/diff tạm ở Scratch.
- Kiểm độc lập theo `visual-qa`: hình khối, lỗ/lật mặt, mắt–mí–miệng, biên cổ, phụ tải, rig cần giữ, source hash trước/sau. Với phần đầu riêng, ba vòng thân không được báo lại là đã đo hay đạt.
- Không công nhận NT-01 chỉ bằng điểm landmark; nếu còn sai nhận diện/giải phẫu, báo **FAIL** kèm vùng và góc. Chỗ thiếu bằng chứng báo **CXM/Chưa kiểm**. Hoàn tất bộ thử bước 1–4 không đồng nghĩa Head Master đạt; Gon duyệt nhận diện tiếp theo.
