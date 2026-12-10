# DMV Head DNA v002 — bản chắt lọc nghiên cứu

Trạng thái: **DRAFT_PENDING_OWNER_REVIEW**. Bản JSON đi kèm: [DMV_HEAD_DNA_v002.json](DMV_HEAD_DNA_v002.json). Chắt lọc ngày 10/12/2026 từ commit `b2a4a3e9fc12f4e2fa53d72bb5a7eeb103256fa7`; giữ nhãn CXM cho giả thuyết, tỷ lệ và mô tả chưa kiểm chứng. Việc tích hợp tài liệu không phê duyệt nhận diện, số đo mới hoặc Head Master.

## Căn cứ và cách đọc

- Quy định và NT-01–04: [AGENTS.md](../../AGENTS.md). Số đo cơ thể: [locked_measurements.md](../../02_requirements/locked_measurements.md).
- Giao diện native v791: [DMV_COLLABORATION.json](../specs/DMV_COLLABORATION.json); giữ vùng đầu `Z > 1.39 m`, thân `Z < 1.36 m`, dải cổ `1.36–1.39 m` với sai lệch tối đa `3 µm` theo quy định đã có. Không áp nhầm ranh giới legacy v4.4 `1.398 m`.
- Nguồn nhị phân: [manifest](../BINARY_ASSETS_MANIFEST.json). Kết luận và bước tiếp nhận: [DMV_HEAD_RESEARCH.md](../specs/DMV_HEAD_RESEARCH.md).
- Các đường dẫn `02_Masters/...` trong JSON là phụ thuộc của workspace cha `trjumph_project`, không nằm trong clone DMV độc lập. Đọc qua workspace được cấp quyền và kiểm hash trước khi dùng; lượt tích hợp này không mở ảnh hay kiểm lại tài sản.

Origin (1) là nguồn nhận diện ưu tiên theo AGENTS.md; Gold Reference 01 là chuẩn bổ sung bắt buộc theo chỉ thị được ghi trong nhánh lưu trữ. Bản crop local REF-06C và Gold có hash khác nhau; không thay thế lẫn nhau chỉ vì tên gần giống. Các mô tả hình thái bên dưới là giả thuyết cần đối chiếu lại nguồn thật; ảnh AI không phải số đo.

## Danh mục nguồn kế thừa

Hash và kích thước được chép từ hồ sơ nguồn, **chưa kiểm lại trong lượt tích hợp**. JSON giữ đầy đủ đường dẫn workspace, bytes và SHA-256; ảnh riêng tư không nhập Git.

| Mã | Tệp | SHA-256 |
|---|---|---|
| REF-06C | `DMV_face_origin_06_night_front_crop.png` | `24f28bd367879c36a731489f1a44284ef9cb01c6ef7710cc65213440427f8c9f` |
| REF-01 | `DMV_face_origin_01_corset.jpg` | `43969462d7f60b39c00a00545ce06137c6d036add04ed7bd26fc50e01a354aab` |
| REF-01C | `DMV_face_origin_01_corset_crop.png` | `87c1f747c41cfad82468c7c25b0eba5a4e01a58900e610df196d8a91f3ede9fd` |
| REF-02 | `DMV_face_origin_02_night_front_soft.jpg` | `ac8b70bc881fa8743b4e7e8addf73f9932e27c41428bac9423de0e4db3a71377` |
| REF-03 | `DMV_face_origin_03_night_hair_cover.jpg` | `45ebd36fe826d90735318c027af147f65903f7270ee136b19c8683c976c9052f` |
| REF-04 | `DMV_face_origin_04_night_3q_right.jpg` | `0bf1120388051df8ddf632a73b0973a0c908be18b56eb5c916e22ba2245bab14` |
| REF-05 | `DMV_face_origin_05_night_hand_hair.jpg` | `18eeab6de6b55a4111e07d901325f729d0c898e33cdb62110339d133b64eadf2` |
| REF-06 | `DMV_face_origin_06_night_front.jpg` | `b23240f3e5dfa98ba3ee0e655f1cbbbe6362dbff08f1d6954ebb58d9b0725f9e` |
| REF-3V | `DMV_head_3views_camera.png` | `352ce99fd43e1fdc5a88d2ff216913b5848f8833fee5095cde74df5e78b30a8f` |
| REF-GOLD-01 | `DMV_IDENTITY_GOLD_REFERENCE_01.png` | `f03d1e0573e15ed2e5e24b95fcf22cdd7182a1fc6837249ec386aefa60c9a2d8` |

## Mười lớp DNA

Các mô tả chi tiết kế thừa nằm trong `layers.*.archived_hypotheses_cxm` của JSON. Nhãn `DRAFT_CXM` thay cho việc tự khóa chính sách trong bản nháp cũ. Những yêu cầu đã được chốt tiếp tục lấy từ AGENTS.md và DMV_COLLABORATION.json.

| Lớp | Nội dung và giới hạn |
|---|---|
| Tỷ lệ và số đo | Phân biệt tỷ lệ biểu kiến 2D với kích thước 3D. R01–R12 là số liệu được bản nháp cũ báo cáo, chưa tái đo. M01–M13 giữ null/UNKNOWN; chỉ đo trên mesh trung tính được duyệt. |
| Mốc và mặt phẳng | Đối chiếu đường trục trán–mũi–môi–cằm và tương quan mắt, gò má, hàm ở chính diện, hai góc ¾, hai góc nghiêng và sau đầu. Góc bị che hoặc thiếu ảnh thật giữ CXM. |
| Sọ, khung mặt và hàm | Giả thuyết nhận diện: trán đầy mềm, gò má chuyển êm, hàm thu về cằm tròn gọn. Không áp khuôn mặt đối xứng cứng hoặc suy ra hình sọ sau từ tóc; cần đối chiếu lại ảnh nguồn. |
| Mắt, mí, mi và chân mày | Giả thuyết: khe mắt hạnh nhân, nếp mí hẹp, bọng mắt dưới nhẹ, mày mềm. Tách hình học mí/nhãn cầu/giác mạc/mi để kiểm biến dạng; số đo góc mắt và tỷ lệ khe mắt còn CXM. |
| Mũi | Giả thuyết: gốc mũi thấp vừa, sống chuyển mềm, đầu mũi tròn nhỏ và cánh mũi gọn. Không biến mô tả ảnh hoặc méo phối cảnh thành độ nhô 3D đã khóa. |
| Môi, khoang miệng và răng | Giả thuyết: môi đầy, khẩu độ ngang gọn, cung Cupid mềm. Phân biệt neutral với hé môi khi đối chiếu; neutral khép môi, bốn răng cửa nhìn thấy và các tỷ lệ môi đều cần xác minh, không tự khóa. Khoang miệng và trục hàm cần nguồn giải phẫu và kiểm rig thực. |
| Má, tai và nối cổ | Giả thuyết: má đầy mềm, chuyển hàm–cổ êm, dái tai gọn. Phần tai bị che giữ CXM. Giữ giao diện native đã có trong DMV_COLLABORATION.json; không áp nhầm ranh giới v4.4 lên v791. |
| Da, vật liệu và dấu nhận diện | Tách albedo, trang điểm, ánh sáng và hình khối. Màu da, SSS và roughness chỉ là điểm xuất phát thử nghiệm. Nốt ruồi và quy ước lật gương còn CXM; không bake vào Master. |
| Biểu cảm và reset | Giữ cùng Identity Core qua các biểu cảm NT-02 và reset về neutral. Hé môi nhẹ là kiểm bổ sung đề xuất để so ảnh, không tự bổ sung cổng bắt buộc. Dung sai reset mới chưa được khóa. |
| Tóc và da đầu | Tóc tách khỏi Identity Core và thay kiểu theo NT-03. Hai kiểu tham khảo là tóc nâu đen sóng nhẹ và tóc tối thẳng tự nhiên; đường chân tóc bị che và vật lý tóc chưa được xác nhận. |

## R01–R12: số liệu được báo cáo, chưa xác minh

Bản gốc mô tả phương pháp MediaPipe FaceLandmarker 478, xoay theo trục `#468 → #473` và chuẩn hóa theo IPD. Chưa tái chạy phép đo, chưa tiếp nhận script đo hoặc receipt landmark thô tương ứng. Các giá trị sau chỉ lưu để nghiên cứu, **không phải gate đạt/trượt hoặc kích thước 3D**. `accepted_target` và các target M01–M13 trong JSON giữ `null`.

| Mã | Chỉ số | REF-06C | REF-01 | REF-02 | REF-06 | Dải đề xuất CXM |
|---|---|---|---|---|---|---|
| R01 | outercanthal_dist_over_ipd | 1.418 | 1.41 | 1.412 | 1.401 | ?? xu?t: [1.4, 1.42] |
| R02 | intercanthal_dist_over_ipd | 0.561 | 0.58 | 0.605 | 0.579 | ?? xu?t: [0.56, 0.6] |
| R03 | intercanthal_over_unoccluded_eye_width | 1.244 | 1.36 | 1.479 | 1.322 | ?? xu?t: [1.24, 1.38] |
| R04 | eye_height_over_eye_width_unoccluded | 0.322 | 0.298 | 0.33 | 0.339 | ?? xu?t: [0.3, 0.34] |
| R05 | canthal_tilt_deg | [6.18, 5.45] | [4.75, 4.53] | [6.84, 6.26] | [6.31, 5.28] | ?? xu?t: [4.5, 6.8] |
| R06 | alar_nose_width_over_ipd | 0.566 | 0.581 | 0.591 | 0.564 | ?? xu?t: [0.56, 0.59] |
| R07 | mouth_width_over_ipd | 0.709 | 0.773 | 0.681 | 0.705 | ?? xu?t: [0.68, 0.77] |
| R08 | philtrum_subnasale_to_cupid_over_ipd | 0.169 | 0.167 | 0.187 | 0.171 | ?? xu?t: [0.165, 0.19] |
| R09 | upper_to_lower_lip_vermilion_ratio | 0.606 | 0.637 | 0.651 | 0.627 | ?? xu?t: [0.6, 0.66] |
| R10 | total_lip_height_over_ipd | 0.42 | 0.407 | 0.314 | 0.44 | neutral_closed: [0.3, 0.33]; parted: [0.4, 0.44] |
| R11 | eye_line_to_menton_over_ipd | 1.646 | 1.666 | 1.574 | 1.647 | neutral_closed: [1.55, 1.6]; parted: [1.63, 1.68] |
| R12 | bigonial_over_bizygomatic_ratio | 0.784 | 0.792 | 0.769 | 0.782 | ?? xu?t: [0.77, 0.8] |

Một số giá trị báo cáo nằm ngoài dải đề xuất: đặc biệt R03 tại REF-02 là `1.479`, ngoài `[1.24, 1.38]`; còn có sai khác ở R02/R04/R05/R06/R07/R12. Cần kiểm công thức, chọn mắt, trạng thái biểu cảm, làm tròn và camera trước khi đặt mục tiêu. Không sửa số liệu bằng cách ép vào dải.

## Giao thức kiểm đề xuất H1–H7

Các giao thức bổ trợ việc tái lập; không thay NT-01–04 và không tự đặt dung sai nghiệm thu mới.

| Mã | Thực hiện và giới hạn |
|---|---|
| H1 | Đề xuất đo lại tỷ lệ 2D với source hash, phiên bản MediaPipe/model, script, landmark thô, trạng thái biểu cảm và camera; không dùng dải R01–R12 làm gate đạt/trượt trước khi duyệt. |
| H2 | Giữ hệ mét, +Z up, -Y front; bảo toàn interface native theo specs/DMV_COLLABORATION.json. Số đo cơ thể và dung sai theo 02_requirements/locked_measurements.md; không thay bằng ±0,2 cm từ bản nháp. |
| H3 | Đo bất đối xứng và phân biệt nghiêng đầu, phối cảnh, che khuất với hình học thật; không tự áp ngưỡng đối xứng 0,5 mm. |
| H4 | Kiểm topology, normals, contact và clearance mắt–mí, mi–da, môi–răng/lưỡi, tóc–đầu. BVH pairs là đầu vào chẩn đoán; sampled tests không chứng nhận collision liên tục. |
| H5 | Render clay không tóc: chính diện, ¾ trái/phải, nghiêng trái/phải; thêm sau đầu để kiểm tính hợp lý. Camera khớp ảnh là giả thuyết nếu chưa hiệu chuẩn. Không giả định tiêu cự ảnh gốc 28–40 mm. |
| H6 | Chạy đầy đủ NT-02 ở chính diện và ¾, kiểm mesh thực, kiểm reset. Ngưỡng max delta phải có căn cứ và được duyệt; không tự dùng 1e-5 m như tiêu chuẩn nghiệm thu mới. |
| H7 | Giữ camera/ánh sáng và thử không tóc, tóc chuẩn, tóc khác; kiểm biến dạng, phụ tải và mở lại file theo NT-03/04. |

## Phần còn CXM và bước tiếp theo

- Số đo 3D M01–M13; phần sọ sau, tai trên và chân tóc bị che; góc nghiêng 90° thiếu ảnh thật.
- Nốt ruồi, lật gương, camera/EXIF, mức trang điểm và tông da vật lý.
- Tỷ lệ 2D, neutral khép môi, bốn răng cửa và các ngưỡng đối xứng/reset/vật liệu đề xuất.
- Quan hệ giữa REF-06C và Gold; phụ thuộc Body DNA bên ngoài repo; receipt cuối IR08 và nguồn candidate bền vững.

Trình tự tiếp nhận: kiểm quyền truy cập và hash → đọc bằng chứng IR08 thực tế → đo lại có script/receipt → đối chiếu clay đúng góc và nhiều góc → trình duyệt neutral theo NT-01. Chỉ tiến WP-05 khi đủ bằng chứng và chủ dự án duyệt. NT-01 chưa đạt; NT-02–04 chưa được thiết lập; chưa có Head Master được xác nhận bởi đợt tích hợp này.

## Truy nguyên

- [Nguồn DNA v002](https://github.com/Neragon09/DMV/blob/b2a4a3e9fc12f4e2fa53d72bb5a7eeb103256fa7/blender_v53_native/chatgpt_head/DMV_HEAD_DNA_v002.md), [v001 lịch sử](https://github.com/Neragon09/DMV/blob/b2a4a3e9fc12f4e2fa53d72bb5a7eeb103256fa7/blender_v53_native/chatgpt_head/DMV_HEAD_DNA_v001.md).
- [Tag lưu toàn bộ nghiên cứu](https://github.com/Neragon09/DMV/tree/archive/chatgpt-head-20261210). Tên thư mục `chatgpt_head` là đường dẫn code được giữ ổn định, không yêu cầu nhánh Git cùng tên.
