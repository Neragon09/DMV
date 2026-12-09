# DMV Head DNA v001

**Trạng thái:** DRAFT — chờ chủ dự án duyệt đặc tả. **Ngày:** 2026-12-09. **Phạm vi:** head lane `chatgpt/head`. Đây là đặc tả đầu vào, không phải đầu 3D đã nghiệm thu.

## 1. Mục đích và nguồn có thẩm quyền

DMV Head DNA là phần nhận diện đầu độc lập trong hồ sơ DMV Body DNA. Identity Core giữ hình khối và nét riêng của cùng nhân vật khi đổi biểu cảm, tóc, camera và ánh sáng. Facial Rig, Hair System và vật liệu là các lớp biến đổi độc lập. Không thay hồ sơ thiết kế v002 hoặc điều kiện nghiệm thu trong AGENTS.md. Chủ dự án duyệt đặc tả, mọi số đo khóa mới và sản phẩm Master.

- Origin (1): nguồn chính, asset `primary_identity_origin1`, SHA-256 `43969462d7f60b39c00a00545ce06137c6d036add04ed7bd26fc50e01a354aab`.
- Gold Reference 01: chuẩn bổ sung bắt buộc về khuôn mặt và chất lượng thị giác, asset `identity_gold_reference_01`, SHA-256 `f03d1e0573e15ed2e5e24b95fcf22cdd7182a1fc6837249ec386aefa60c9a2d8`.
- Hai ảnh lưu ngoài Git; không đưa ảnh, URL riêng tư hay dữ liệu ảnh mới lên CI công khai. Truy xuất qua kho đã cấp quyền và kiểm hash. Các mô tả nguồn lấy từ hồ sơ/checkpoint và quan sát ảnh Gold đã cung cấp; không tuyên bố đã đo hoặc hiệu chuẩn ảnh.

### Phân loại dữ liệu

| Mã | Nghĩa |
|---|---|
| LOCKED_RULE | Quy định đã có; không có nghĩa thông số hình học đã đo. |
| OBSERVED | Đặc điểm định tính từ hồ sơ/ảnh; có thể bị nhiễu bởi ảnh. |
| ESTIMATED | Giá trị lịch sử hoặc giả thuyết, không phải target thật. |
| UNKNOWN | Chưa đủ chứng cứ; null, không tự điền. |

Trạng thái OBSERVED không đồng nghĩa thông số đã khóa. UNKNOWN phải giữ null. Không sử dụng tham số thử nghiệm, giá trị mesh lịch sử hoặc góc nhìn AI sinh làm số đo thật. Khi mâu thuẫn hai ảnh, ghi vùng bất đồng và nguyên nhân có thể (camera, biểu cảm, ánh sáng, tóc); không tự trung bình hóa.

## 2. Đặc tả theo nhóm DNA

### Cranial DNA

| ID | Thuộc tính và yêu cầu | Trạng thái / nguồn | Thiếu dữ liệu | Kiểm chứng |
|---|---|---|---|---|
| CR-01 | **Hình khối hộp sọ.** Trán, đỉnh, chẩm tạo hình đầu liền mạch; hình dạng chính xác chưa biết. | UNKNOWN; S05, S11 | Đường trán/đỉnh/chẩm, độ rộng/sâu/cao sọ; tóc che và thiếu ảnh bên/sau. | WP-02, WP-04. Front, ±45°, ±90°, rear; chỉ đánh giá hợp lý khi thiếu nguồn. |
| CR-02 | **Tỷ lệ đầu và cổ.** Giữ tương quan đầu với thân DMV và giao diện cổ; không tự đổi chiều cao. | LOCKED_RULE; S08, S09, S10 | Kích thước đầu, tỷ lệ đầu/thân thực chưa xác nhận. | WP-02, WP-05. Đo mesh và kiểm vùng cổ/thân theo giao diện đã khóa. |

### Facial DNA

| ID | Thuộc tính và yêu cầu | Trạng thái / nguồn | Thiếu dữ liệu | Kiểm chứng |
|---|---|---|---|---|
| FA-01 | **Silhouette khuôn mặt.** Mặt trái xoan, đường nét mềm; má chuyển vào hàm và cằm thon tự nhiên. | OBSERVED; S01, S02, S05 | Đường viền chính xác hai bên bị tóc/pose ảnh hưởng; chiều rộng tuyệt đối chưa biết. | WP-02, WP-04. Clay không tóc, so cả hai ảnh nguồn ở góc phù hợp. |
| FA-02 | **Tương quan các tầng mặt.** Tái tạo tương quan mắt, mũi, môi, hàm/cằm theo cả hai ảnh chuẩn; ưu tiên tổng thể. | LOCKED_RULE; S01, S05 | Tỷ lệ ba tầng, khoảng cách giữa các mốc chưa được duyệt; trán bị che. | WP-02, WP-04. Đo tỷ lệ mesh và đánh dấu 2D riêng từng ảnh; không coi là số đo 3D. |
| FA-03 | **Mắt, khóe mắt.** Mắt có dáng hạnh nhân, tương đối to theo hồ sơ v002; hình dáng mí và khóe đặc trưng cần giữ. | OBSERVED; S01, S02, S05 | Độ mở trung tính, độ nghiêng khóe, khoảng cách hai mắt, phần bị che; eyeliner và biểu cảm gây nhiễu. | WP-03, WP-04. Front/¾, cận mắt; tách ảnh hưởng giác mạc, mi và vật liệu. |
| FA-04 | **Mày và vùng ổ mắt.** Mày tự nhiên, cong nhẹ trong Gold; không đồng nhất nét vẽ mày với hình khối xương. | OBSERVED; S01, S05 | Độ dày thật, chân mày bị che, độ nhô cung mày. | WP-03, WP-04. Clay và vật liệu chẩn đoán; đối chiếu vùng thấy rõ. |
| FA-05 | **Mũi.** Mũi thanh, đầu mũi tròn mềm, cánh mũi và lỗ mũi có chuyển tiếp tự nhiên. | OBSERVED; S01, S02, S05 | Độ nhô sống/đầu, chiều rộng thật, profile và mặt dưới. | WP-03, WP-04. Front/¾/profile, không suy chiều sâu từ ảnh chính diện. |
| FA-06 | **Môi và nhân trung.** Môi đầy, cung Cupid và viền môi rõ; trong Gold môi hé, không khóa trạng thái đó vào neutral. | OBSERVED; S01, S02, S05 | Độ dày/chiều rộng/độ nhô neutral, độ sâu nhân trung, hình học khóe và đường khép môi. | WP-03, WP-04. Clay cận môi, vật liệu phân biệt viền; so hình dáng trước độ nhô. |
| FA-07 | **Má và tầng giữa.** Má có thể tích mềm, chuyển tiếp dưới mắt, rãnh cạnh mũi và hàm tự nhiên. | OBSERVED; S01, S05 | Phân bố mô mềm và độ nhô gò má chưa đo; ánh sáng/má hồng gây nhiễu. | WP-02, WP-03, WP-04. So nhiều góc và mặt cắt mesh; không dùng biên màu làm biên hình học. |
| FA-08 | **Hàm, cằm.** Đường hàm thu mềm về cằm, tránh khối nặng hoặc rãnh gãy dưới cằm. | OBSERVED; S01, S05, S07 | Góc hàm, độ sâu cằm, mặt dưới hàm bị che/pose; không đặt số đo. | WP-02, WP-04. Front, ¾, profile; kiểm silhouette và chuyển tiếp cổ. |
| FA-09 | **Bất đối xứng.** Giữ đặc điểm bất đối xứng quan sát được nếu có đủ chứng cứ; không cưỡng ép đối xứng hay nhân bản mắt bị che. | LOCKED_RULE; S04, S05 | Bất đối xứng hình học neutral chưa xác định; tóc/roll/gaze có thể tạo chênh lệch biểu kiến. | WP-04. Đối chiếu hai nguồn, ghi vùng che và độ tin cậy từng bên. |

### Anatomical DNA

| ID | Thuộc tính và yêu cầu | Trạng thái / nguồn | Thiếu dữ liệu | Kiểm chứng |
|---|---|---|---|---|
| AN-01 | **Nhãn cầu, giác mạc, mí, mi.** Các thành phần độc lập về cấu trúc; mí ôm cầu mắt, mi bám da, không giao cắt ngoài chủ ý. | LOCKED_RULE; S05, S06, S07 | Bán kính/vị trí mục tiêu, độ dày mí và chân mi neutral chưa duyệt. | WP-03, WP-05, WP-06. BVH/contact, normal/topology, lash mapping lại, test blink và gaze. |
| AN-02 | **Khoang miệng, hàm, răng, lưỡi.** Cần cấu trúc hợp lý để mở hàm, cười lộ răng; không coi thiếu mesh tên rõ là đã an toàn. | LOCKED_RULE; S05, S06, S09 | Khoang miệng hiện chưa kiểm chứng đầy đủ; cấu trúc răng/lưỡi và khớp hàm chưa xác định. | WP-05, WP-06. Inventory thực tế, test va chạm/răng/môi, mở hàm và reset. |
| AN-03 | **Tai, thái dương, da đầu.** Cấu tạo và chuyển tiếp hợp lý, bảo toàn liên kết với đầu/cổ; không suy hình tai từ tóc che. | UNKNOWN; S05, S09, S11 | Hình tai, góc tai, thái dương, scalp và chân tóc chính xác. | WP-02, WP-03, WP-07. Góc nghiêng/sau và kiểm giao cắt; cần ảnh rõ để xác nhận nhận diện. |

### Surface DNA

| ID | Thuộc tính và yêu cầu | Trạng thái / nguồn | Thiếu dữ liệu | Kiểm chứng |
|---|---|---|---|---|
| SU-01 | **Da và màu sắc.** Hồ sơ v002 mô tả tông sáng ấm, đồng đều; Gold cho thấy kết cấu da tự nhiên, highlight và sắc hồng. | OBSERVED; S01, S02, S05 | Albedo thật, roughness, SSS, pore map, màu dưới ánh sáng trung tính chưa xác định. | WP-04, WP-08. So clay riêng, render vật liệu riêng; không bake highlight/trang điểm thành mesh. |
| SU-02 | **Mống mắt, môi, trang điểm.** Gold có mắt nâu sẫm biểu kiến, mi đậm, môi hồng đỏ; đây là appearance tham chiếu, không phải màu vật lý đã đo. | OBSERVED; S01, S05 | Màu vật lý, makeup mặc định, texture và các dấu bề mặt chưa duyệt. | WP-04, WP-08. Render kiểm soát ánh sáng, vật liệu tách rời; không dùng ảnh nguồn công khai. |

### Expression DNA

| ID | Thuộc tính và yêu cầu | Trạng thái / nguồn | Thiếu dữ liệu | Kiểm chứng |
|---|---|---|---|---|
| EX-01 | **Identity Core trung tính.** Một hình dạng neutral duy nhất có thể tái lập; biểu cảm ảnh gốc không được bake cứng vào core. | LOCKED_RULE; S05, S09 | Neutral mesh được chủ dự án duyệt chưa có. | WP-04, WP-05, WP-06. NT-01 và reset hình học/rig theo QA. |
| EX-02 | **Biểu cảm biến đổi.** Nhắm mắt, cười nhẹ, cười lộ răng, nhíu mày, mở hàm vừa/lớn; vẫn nhận ra DMV. | LOCKED_RULE; S05 | Rig và độ biến dạng các biểu cảm chưa được nghiệm thu. | WP-06. NT-02: front/¾, contact, topology, reset; không tái dùng index evaluated theo pose. |

### Hair DNA

| ID | Thuộc tính và yêu cầu | Trạng thái / nguồn | Thiếu dữ liệu | Kiểm chứng |
|---|---|---|---|---|
| HA-01 | **Tóc và chân tóc.** v002 mô tả tóc dài qua vai, nâu đen, uốn nhẹ; Gold tóc tối gần thẳng. Kiểu tóc là biến thể, không đổi Identity Core. | OBSERVED; S01, S02, S05 | Đường chân tóc/scalp thật, kiểu tóc chuẩn cuối cùng chưa chốt. | WP-07. NT-03: tắt tóc, tóc chuẩn, kiểu khác, cùng camera/ánh sáng/biểu cảm. |
| HA-02 | **Tách hệ tóc.** Groom bám scalp, không xuyên trán/tai/gáy ngoài tiếp xúc chủ ý, không đổi mặt hay mắt. | LOCKED_RULE; S05, S09 | Mapping chân tóc và clearance qua biểu cảm/pose chưa nghiệm thu. | WP-07, WP-08. NT-03/04, hash/mesh mapping tương thích và kiểm va chạm. |

## 3. Danh mục số đo chưa được xác nhận

Không có số đo giải phẫu đầu được chủ dự án khóa trong tài liệu đã đọc. Để tránh nặn theo số tưởng tượng, bảng sau là danh mục cần xác minh, **không phải bảng mục tiêu số**.

| ID | Thuộc tính | Target | Đơn vị | Dung sai |
|---|---|---|---|---|
| M01 | Chiều rộng/cao/sâu hộp sọ | Chưa xác định | Chưa xác định | Chưa xác định |
| M02 | Chiều cao đầu và tỷ lệ đầu/thân | Chưa xác định | Chưa xác định | Chưa xác định |
| M03 | Tỷ lệ các tầng khuôn mặt | Chưa xác định | Chưa xác định | Chưa xác định |
| M04 | Khoảng cách hai mắt và chiều dài khe mi từng bên | Chưa xác định | Chưa xác định | Chưa xác định |
| M05 | Độ mở khe mi trung tính và độ nghiêng khóe | Chưa xác định | Chưa xác định | Chưa xác định |
| M06 | Chiều rộng mũi, chiều cao và độ nhô đầu mũi | Chưa xác định | Chưa xác định | Chưa xác định |
| M07 | Chiều rộng miệng, độ dày môi và tỷ lệ môi trên/dưới neutral | Chưa xác định | Chưa xác định | Chưa xác định |
| M08 | Độ nhô gò má và chiều rộng mặt | Chưa xác định | Chưa xác định | Chưa xác định |
| M09 | Chiều rộng hàm, độ cao và độ nhô cằm | Chưa xác định | Chưa xác định | Chưa xác định |
| M10 | Độ bất đối xứng neutral | Chưa xác định | Chưa xác định | Chưa xác định |
| M11 | Bán kính/vị trí nhãn cầu, bề dày mí và giác mạc | Chưa xác định | Chưa xác định | Chưa xác định |
| M12 | Hình học tai, scalp và chân tóc | Chưa xác định | Chưa xác định | Chưa xác định |
| M13 | Khoang miệng, răng, lưỡi và trục hàm | Chưa xác định | Chưa xác định | Chưa xác định |

Khi bổ sung số đo: ghi nguồn, mốc giải phẫu, phương pháp, hệ tọa độ, đơn vị, camera hoặc mesh/version, vùng bị che, độ tin cậy, người duyệt và ngày duyệt. Tỷ lệ 2D chỉ là tỷ lệ biểu kiến cho camera/ảnh cụ thể, không tự suy chiều sâu hay kích thước tuyệt đối.

### Landmark kế thừa

- S03: 8 landmark 3D v4.5 kế thừa ước lượng v4.2, hệ mét, Z up, -Y forward. Đọc nguyên file; không gọi là đo thực tế.
- S04: 8 anchor ảnh Origin (1), pixel và correspondence zero-based phụ thuộc mesh blob; mắt xa bị che loại trừ, mirror partner suy ra. Không chuyển index sang mesh mới.
- S12: fit weak-perspective và warp đối xứng lịch sử, RMSE in-sample không phải độ giống. Không dùng làm dung sai DNA.

## 4. Ranh giới kỹ thuật và tích hợp

Giữ nguyên v791, thân và rig. Native head lane: mét, +Z up, -Y front; chỉnh Body phía trên Z=1.39 m, neck band 1.36–1.39 m bất biến, crown Body từ 1.645 m trở lên bất biến; frozen delta tối đa 3 µm theo S08/S09. S10 ghi khóa v4.4 dưới Z=1.398 m; đây là ranh giới lịch sử khác scope. Không tự nới hoặc hợp nhất hai giới hạn; cần xác minh đúng phiên bản/interface. Không nối cổ khi semantic fitting và ngoại hình chưa duyệt. Không giả định evaluated vertex ID ổn định khi đổi pose. Mọi chỉnh sửa phải có nguồn, hash, tái tạo, exact QA phù hợp và bằng chứng native Blender.

## 5. Liên kết workflow và nghiệm thu

| Giai đoạn | Dùng DNA để làm gì |
|---|---|
| WP-01 | Đăng ký nguồn, phân loại quan sát/ước lượng/unknown, lập ma trận sai lệch. |
| WP-02 | CR-01/02, FA-01/02/07/08: chọn hình khối tổng thể trước chi tiết. |
| WP-03 | FA-03–08, AN-01–03: tinh chỉnh cấu tạo và chuyển tiếp giải phẫu. |
| WP-04 | Đối chiếu toàn mặt với cả hai nguồn; trình chủ dự án duyệt neutral, chưa tự chuyển WP-05. |
| WP-05 | Bảo toàn nhận diện và hoàn thiện production mesh, giải quyết mắt/miệng và NT-01. |
| WP-06 | EX-01/02, AN-01/02: facial rig, NT-02. |
| WP-07 | HA-01/02: hệ tóc tách biệt, NT-03. |
| WP-08 | Bề mặt, kết hợp, mở lại, NT-04 và chủ dự án chốt Master. |

| Gate | Điều kiện | Trạng thái lúc soạn |
|---|---|---|
| NT-01 | Neutral giống cả hai nguồn, clay không tóc và góc nguồn, front/±45°/±90°; kiểm hình học, chủ dự án duyệt nhận diện trước WP-05; NT-01 hoàn tất tại WP-05. | NOT_PASSED |
| NT-02 | Các biểu cảm bắt buộc đúng giải phẫu, không lỗi mesh/contact ngoài chủ ý, reset đúng neutral. | NOT_ESTABLISHED |
| NT-03 | Ba trạng thái tóc cùng camera, ánh sáng, biểu cảm; không đổi identity core, chân tóc bám và clearance hợp lý. | NOT_ESTABLISHED |
| NT-04 | Mở lại .blend, thử biểu cảm với hai kiểu tóc, reset, kiểm phụ thuộc và chủ dự án chốt Master. | NOT_ESTABLISHED |

Mọi cổng AGENTS.md và QA hiện hành vẫn bắt buộc. Không dùng numerical pass, landmark score, render AI hay workflow success làm nghiệm thu nhận diện.

## 6. Ma trận áp dụng cho nghiên cứu hiện tại

SS04C là control nghiên cứu, không phải neutral được duyệt. IR03 (mắt), IR04B (má), IR05 (độ nhô môi), IR06 (hàm/cằm) chưa đủ cải thiện thị giác để thay control. IR07 xác nhận camera thay đổi tỷ lệ biểu kiến nhưng còn sai lệch hình khối. IR08 đang thực thi tại lúc tiếp nhận; chưa có kết luận trong tài liệu này.

| ID DNA | Sai lệch / việc cần xác minh | Ưu tiên nghiên cứu (đề xuất) |
|---|---|---|
| FA-01/02/08 | Tổng thể và hàm/cằm chưa đủ giống; camera chưa hiệu chuẩn | P1: so toàn mặt, không lặp sweep nhỏ. |
| FA-03/04, AN-01 | Dáng mắt/mí, mày và hiển thị khác nguồn | P1: tách hình học/vật liệu, kiểm rõ hai bên. |
| FA-05/06/07 | Đường nét mũi, môi, má chưa được chủ dự án duyệt | P2: nhận diện tổng thể, contour và chuyển tiếp. |
| AN-02 | Khoang miệng chưa đủ bằng chứng | Blocker cho WP-05/06. |
| SU-01/02, HA-01/02 | Mức chân thực, tóc và diện mạo chưa đạt Gold | Đánh giá riêng hình khối và appearance. |

Mẫu mỗi vòng: ID DNA → nguồn → sai lệch quan sát → giả thuyết → phạm vi → control/hash → QA → render thật đa góc → so hai nguồn riêng tư → quyết định (giữ/loại/chưa đủ dữ liệu) → blocker → owner review. Không tạo thêm vòng nếu không có căn cứ hoặc đang có heavy job.

## 7. Nguồn truy xuất

Snapshot của head lane: `40e13b6090070283fa168ccc861522487405e176`. S13 nằm ở main. Mỗi đường dẫn dưới đây tính từ root repo; tài liệu nguồn không bị thay đổi bởi bản đặc tả này.

- **S01**: `blender_v53_native/BINARY_ASSETS_MANIFEST.json`. Nguồn đăng ký Origin (1) và Gold Reference 01; bytes/hash bắt buộc.
- **S02**: `blender_v53_native/DMV_profile_v002.json`. Thiết kế nhân vật, mô tả định tính; không phải đo giải phẫu.
- **S03**: `05_versions/DMV_3D_Reconstruction_v4.5/01_source/target_landmarks.json`. 8 landmark 3D ước lượng kế thừa v4.2; không khóa làm target.
- **S04**: `v4.7/source/landmarks_photo.json`. 8 anchor ảnh thủ công, correspondence theo mesh riêng; loại trừ vùng che.
- **S05**: `AGENTS.md`. NT-01–04, workflow 8 WP và chuẩn Gold.
- **S06**: `blender_v53_native/chatgpt_head/PRIMARY_SCULPT_RESEARCH_CHECKPOINT.md`. Bằng chứng thực nghiệm, không phải đặc tả giải phẫu.
- **S07**: `blender_v53_native/chatgpt_head/DEFECT_REGISTER.md`. Sai lệch quan sát của baseline.
- **S08**: `blender_v53_native/chatgpt_head/INHERITANCE.md`. Ranh giới, QA và phụ thuộc liên lane.
- **S09**: `blender_v53_native/bridge/CHATGPT_HEAD_MISSION.md`. Scope đầu, giao diện body, nguồn bất biến.
- **S10**: `02_requirements/locked_measurements.md`. Thông số thiết kế thân và giới hạn lịch sử, không suy ra kích thước đầu.
- **S11**: `03_references/README.md`. Giới hạn nguồn ảnh và quy tắc bảo mật.
- **S12**: `05_versions/DMV_3D_Reconstruction_v4.5/01_source/landmark_fit.json`. Fit lịch sử; lỗi reprojection in-sample không phải độ giống.
- **S13**: `blender_v53_native/specs/DMV_HEAD_RESEARCH.md` (main). Nghiên cứu chia sẻ, không phải nghiệm thu.

## 8. Quản trị phiên bản và duyệt

Bản v001 là draft tổng hợp từ dữ liệu hiện có. JSON cùng tên là bản cấu trúc cho agent, cùng ID và trạng thái; không tự thêm số đo. Nếu cập nhật DNA, ghi thay đổi theo ID, nguồn và phiên bản mới, giữ bản cũ. Owner approval: chưa có. Chưa có Head Master, chưa có quyền chuyển WP-05 hoặc tự chốt NT-01. Đọc kết quả IR08 sau khi hoàn tất, lập review theo ID DNA trước vòng chỉnh tiếp theo.

