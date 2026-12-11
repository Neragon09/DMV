# DMV Head DNA v002

Trạng thái: **DRAFT_PENDING_OWNER_REVIEW** · Biên tập lần 6. Đây là đầu mối hiện hành cho đặc tả đầu–mặt–tóc DMV. Biên tập tài liệu không thay đổi trạng thái nghiệm thu mô hình.

## 1. Mục tiêu và phạm vi

Hoàn thiện một đầu 3D DMV chỉnh sửa và tái sử dụng được: hình dạng trung tính giữ đúng nhận diện, điều khiển biểu cảm hoạt động, tóc tách riêng để thay kiểu. Khi đổi biểu cảm, tóc hoặc góc nhìn, nhân vật vẫn phải giữ cùng nhận diện và biến dạng hợp lý về giải phẫu.

Phạm vi gồm sọ và mặt, mắt–mí–mi, mũi, môi–hàm–khoang miệng, má–tai, da đầu–tóc–chân mày và vật liệu đầu. Nghiệm thu Head không thay thế nghiệm thu toàn thân. Nguồn kỹ thuật cho lượt fitting đã chọn ở mục 13; lựa chọn nguồn không duyệt sẵn nhận diện, quyền sử dụng asset hoặc Head Master.

Trong cấu trúc nguồn, file Head không chứa tóc trên đầu; phần tóc được quản lý ở Hair theo [quy ước bốn file DMV](../../README.md#dmv-four-file-architecture). Head DNA vẫn tập trung yêu cầu đầu–mặt–tóc và kiểm việc thay tóc; việc chia file không thay đổi nhận diện hoặc các cửa nghiệm thu.

## 2. Nguồn chuẩn và tài liệu liên quan

| Nội dung | Nguồn duy nhất |
|---|---|
| Kiến trúc file nguồn và vai trò Full/Body/Head/Hair | [Quy ước bốn file DMV](../../README.md#dmv-four-file-architecture) |
| Thứ tự và vai trò ảnh nhận diện, đầu/tóc, pose, trang phục | [references/INDEX.md](../../references/INDEX.md) |
| Hồ sơ cơ thể đang áp dụng | [DMV_profile_current.json](../../DMV_profile_current.json) → [DMV_profile_v002.json](../../DMV_profile_v002.json) |
| Giao diện tích hợp và vùng bảo toàn trên nguồn native | [DMV_COLLABORATION.json](../DMV_COLLABORATION.json) |
| Cách dựng, fitting và kiểm kỹ thuật trên Blender | [blender-garment-3d/SKILL.md](../../../../.agents/skills/blender-garment-3d/SKILL.md) |
| Kiểm hình ảnh và bằng chứng nghiệm thu | [visual-qa/SKILL.md](../../../../.agents/skills/visual-qa/SKILL.md) |
| Dữ liệu nghiên cứu R01–R12, chỉ số M01–M13 và hash nguồn | [DMV_HEAD_DNA_v002.json](DMV_HEAD_DNA_v002.json) |

Thứ tự ảnh lấy trực tiếp từ INDEX; không đặt lại một thứ tự khác trong Head DNA. Bảng đầu ba góc dùng đối chiếu thiết kế đầu/tóc, không tự chứng minh camera đã hiệu chuẩn hay số đo giải phẫu. Gold chỉ còn thông tin truy nguyên trong manifest, không bổ sung nghĩa vụ ngoài INDEX. Không tự đồng nhất Gold với bản crop local.

## 3. Mười lớp DNA cần kiểm soát

Các mô tả hình thái dưới đây là định hướng đối chiếu **CẦN XÁC MINH** trên nguồn và mô hình; chưa phải mục tiêu hình học đã được Gon duyệt. Yêu cầu chức năng được nghiệm thu theo mục 6.

| Lớp | Nội dung cần giữ và kiểm |
|---|---|
| 01. Tỷ lệ và số đo | Tương quan toàn đầu, các tầng mặt, mắt–mũi–miệng và đầu–thân. Phân biệt tỷ lệ biểu kiến 2D với kích thước 3D; không ép mô hình theo một tỷ lệ khuôn mặt phổ quát. |
| 02. Mốc và mặt phẳng | Trục trán–mũi–môi–cằm; đường mắt, gò má, góc hàm và silhouette. Tách bất đối xứng quan sát được khỏi nghiêng đầu, phối cảnh, tóc che và biểu cảm. |
| 03. Sọ, khung mặt và hàm | Định hướng: mặt trái xoan mềm, má chuyển êm, hàm thu về cằm tròn gọn. Phần sọ sau bị tóc che giữ CXM; không suy hình sọ từ khối tóc. |
| 04. Mắt, mí, mi và chân mày | Định hướng: mắt hạnh nhân, nếp mí hẹp, chuyển mí dưới mềm, mày tự nhiên. Kiểm vị trí nhãn cầu, bờ mí và chân mi khi nhắm/mở mắt; không lấy eyeliner hoặc tóc che làm bờ giải phẫu. |
| 05. Mũi | Định hướng: sống chuyển mềm, đầu mũi tròn nhỏ, cánh gọn. Kiểm gốc–sống–đầu–cánh mũi ở nhiều góc; không biến độ nhô biểu kiến trong selfie thành độ sâu đã khóa. |
| 06. Môi, hàm và khoang miệng | Định hướng: môi đầy, cung Cupid mềm. Tách hình dạng trung tính khỏi hé môi khi so ảnh. Khoang miệng, răng, lưỡi và trục mở hàm cần kiểm trên rig; không khóa số răng nhìn thấy hoặc khe môi theo giả thuyết cũ. |
| 07. Má, tai và nối cổ | Định hướng: má đầy mềm, hàm–cổ chuyển êm. Tai bị che giữ CXM. Nối cổ theo hợp đồng tích hợp; không tự đổi thân, rig, hệ tọa độ hoặc topology đã khóa. |
| 08. Da và dấu nhận diện | Tách màu da, trang điểm, ánh sáng và hình khối. Vị trí nốt ruồi và quy ước lật gương còn CXM. Không lấy thông số shader thử nghiệm hoặc điểm ảnh cháy sáng làm màu da vật lý đã chốt. |
| 09. Biểu cảm và reset | Một hình dạng trung tính có thể tái lập; biểu cảm không làm đổi nhận diện. Reset trả đúng nguồn trung tính. Mức biểu cảm và bằng chứng theo NT-02; không tự thêm dung sai mới. |
| 10. Tóc và da đầu | Tóc độc lập với lõi nhận diện; kiểm mái, khối, sóng và chiều dài theo nguồn trong INDEX. Đường chân tóc bị che và mô phỏng vật lý tóc còn CXM. Đổi kiểu tóc không được đổi mặt. |

## 4. Dữ liệu và cách xác minh

JSON đi kèm chỉ lưu dữ liệu nghiên cứu và trạng thái bằng chứng; yêu cầu, workflow và tiêu chí nghiệm thu nằm trong tài liệu này.

- **R01–R12:** giữ nguyên các giá trị 2D được bản nháp cũ báo cáo. Chưa có phép đo tái lập kèm script và landmark thô; không dùng làm gate đạt/trượt. Các dải mục tiêu, nhãn “bất biến” và diễn giải hình thái chưa đủ căn cứ đã bỏ khỏi bản hiện hành; bản đầy đủ còn ở lịch sử và hồ sơ dọn tài liệu.
- **M01–M13:** mục tiêu 3D giữ `null`/`UNKNOWN`. Chỉ ghi giá trị khi có nguồn trung tính được duyệt, định nghĩa mốc, đơn vị, hệ tọa độ và phép đo độc lập trên Blender.
- **Hash nguồn:** xác nhận đúng tệp đầu vào; không xác nhận nhận diện hoặc độ chính xác sinh học. Bộ ảnh vẫn do INDEX quản lý.

Khi tái đo, lưu source hash, phiên bản công cụ/model, script, landmark thô, biểu cảm và giả thuyết camera. So cùng góc/biểu cảm trước khi quy sai khác cho hình học. Không tự giả định tiêu cự, đối xứng hoàn hảo, kích thước theo mm hay ngưỡng reset.

## 5. Workflow đầu DMV

| WP | Giai đoạn | Điều kiện hoàn tất |
|---|---|---|
| WP-01 | Phân tích nguồn | Hồ sơ nguồn, đặc điểm nhận diện và sai lệch baseline; phân biệt quan sát, ước lượng và phần thiếu dữ liệu. |
| WP-02 | Dựng hình khối chính | Sọ, tỷ lệ tầng mặt, silhouette, hàm và cằm có đối chiếu toàn đầu nhiều góc. |
| WP-03 | Dựng hình khối phụ | Mắt, mũi, miệng, má, thái dương và các chuyển tiếp giải phẫu bám hình khối chính. |
| WP-04 | Tinh chỉnh nhận diện | Đối chiếu toàn mặt theo INDEX; trình Gon duyệt nhận diện trung tính trước WP-05. |
| WP-05 | Hoàn thiện lưới | Bảo toàn nhận diện; topology, mắt/mí/mi, cấu trúc miệng và khả năng biến dạng đạt NT-01. |
| WP-06 | Facial Rig | Biểu cảm, giữ nhận diện và reset đạt NT-02. |
| WP-07 | Hệ tóc | Tóc chuẩn và kiểu khác độc lập với mặt, đạt NT-03. |
| WP-08 | Tích hợp và bàn giao | Mở lại nguồn, kiểm kết hợp, đóng gói bằng chứng và trình Gon; đạt NT-04. |

Mỗi vòng nêu lỗi cần sửa, giả thuyết, phạm vi, source hash, tham số thử, ảnh cùng điều kiện và quyết định. Kiểm hình học từ khi dựng khối; ưu tiên nhận diện toàn đầu trước vi chi tiết. Không tự chuyển WP khi đầu ra chưa đủ bằng chứng. Chỉ đọc lịch sử đúng phần cần tái dùng, không mặc định chạy lại toàn bộ thử nghiệm cũ.

## 6. Bốn cửa nghiệm thu bắt buộc

**NT-01 — Nhận diện trung tính.** Tắt tóc và render đúng góc ảnh tham chiếu để so trực tiếp. Kiểm thêm chính diện, ¾ trái/phải và nghiêng trái/phải. Dùng bản xám không texture để kiểm hình khối. Với góc không có ảnh thật, chỉ đánh giá tính hợp lý; không tuyên bố khớp ảnh gốc. Gon duyệt nhận diện, điểm landmark không thay cho duyệt thị giác.

**NT-02 — Biểu cảm.** Trên cùng đầu, thử nhắm mắt, cười nhẹ, cười lộ răng, nhíu mày và mở hàm ở mức vừa và mức lớn trong phạm vi rig; kiểm chính diện và ¾. Mí khép theo nhãn cầu, hàm mở hợp lý, môi–má–cằm biến dạng liền mạch. Không có lưới lật, rách, nếp gãy bất thường hoặc giao cắt ngoài chủ ý với mắt/răng. Reset trả đúng hình dạng trung tính.

**NT-03 — Đổi tóc.** Giữ camera, ánh sáng và biểu cảm. So cùng đầu ở ba trạng thái: không tóc, tóc chuẩn và một kiểu khác làm lộ trán hoặc hàm. Đổi tóc không đổi lưới mặt, vị trí mắt hay tỷ lệ đầu. Chân tóc bám da đầu; không nổi mảng hoặc xuyên trán, tai, gáy ngoài vùng tiếp xúc chủ ý.

**NT-04 — Kết hợp và mở lại.** Mở file bàn giao trong phiên Blender mới. Thử một biểu cảm với cả hai kiểu tóc rồi reset. Kiểm phụ tải đầy đủ, điều khiển hoạt động và nhận diện nhất quán.

Chỉ đề nghị nghiệm thu khi mọi cửa có bằng chứng đạt. Mục chưa mở nguồn, chưa xem ảnh hoặc chưa chạy thử ghi **Chưa kiểm**; lỗi còn lại ghi **FAIL**, không thay bằng điểm số kỹ thuật hoặc trạng thái workflow thành công. Gon quyết định nhận diện và Master.

## 7. Tích hợp và kiểm kỹ thuật

Lắp ghép trong Full theo [quy trình Blender](../../../../.agents/skills/blender-garment-3d/SKILL.md#dmv-linked-assembly-workflow). Tách ba nguồn thành phần không chứng minh cổ liền, rig tương thích hoặc tóc bám đúng khi tạo dáng.

Giữ baseline và nguồn sản phẩm bất biến; sửa trên bản có revision. Ranh giới đầu–thân–cổ, crown, topology, rig/rest/world và dung sai bảo toàn lấy từ `DMV_COLLABORATION.json`, không lấy từ phiên bản legacy khác. Mọi thay đổi vượt hợp đồng cần có đề xuất tích hợp riêng.

Sau save/reopen, kiểm hình học thực, tọa độ world và tessellation; không giả định số đỉnh không đổi thì mapping còn đúng. Tính lại mapping trên evaluated mesh hiện tại, kiểm riêng các vùng và toàn tổ hợp mắt–mí–mi, môi–răng/lưỡi, tóc–đầu. BVH candidate pairs hoặc kiểm lấy mẫu chỉ là chẩn đoán, không chứng nhận không giao cắt ở mọi pose.

Quy trình chi tiết dùng các skill ở mục 2. Việc gom thư mục không bật dispatch, đổi owner hay khởi chạy dựng/render. Loader chỉ được sửa đường dẫn tới cấu hình/helper tập trung; các helper kế thừa chưa được tái kiểm trên mô hình trong lượt dọn này.

## 8. Bài học nghiên cứu còn giá trị

| Bài học giữ lại | Áp dụng |
|---|---|
| Chỉnh màu iris, chân tóc hoặc làm mượt cục bộ chưa giải quyết hình khối nhận diện | Xác định lỗi primary form qua ảnh đối chiếu trước khi tăng chi tiết hoặc đổi shader. |
| Mapping và tessellation có thể thay sau sửa/pose/save | Kiểm đúng domain vertex/triangle và tái lập trong phiên Blender mới. |
| Từng vùng qua QA chưa chứng minh toàn tổ hợp qua QA | Kiểm union ROI, tiếp xúc, reset và nhận diện sau khi ghép các thay đổi. |
| Fit UV/camera và các chỉ số khoảng cách chỉ hỗ trợ chẩn đoán | Không dùng để tuyên bố camera đã hiệu chuẩn hoặc nhận diện đã đạt. |
| Một runner tạm mở/lưu được chưa thiết lập nguồn bàn giao bền vững | Phải có candidate thật, phụ tải, lineage và receipt mở lại. |

Nguồn: [lịch sử Head đã lưu tag](https://github.com/Neragon09/DMV/tree/archive/chatgpt-head-20261210), gồm defect register và primary-sculpt checkpoint. Hồ sơ chắt lọc ghi nhận SS04C là control nghiên cứu, NT-01 chưa đạt, NT-02–04 chưa được thiết lập; đây là trạng thái ghi nhận của hồ sơ cũ, không phải kiểm lại mô hình trong lần biên tập. Kết quả cuối IR08 và candidate bền vững còn **CẦN XÁC MINH** nếu tái sử dụng nhánh nghiên cứu đó; không coi IR08 là công việc tiếp theo bắt buộc.

## 9. Phần còn cần xác minh

| Nhóm | Cần làm rõ trước khi khóa |
|---|---|
| Hình học 3D | M01–M13; phần sọ sau, tai và chân tóc bị che; tỷ lệ đầu–thân; các góc thiếu ảnh thật. |
| Ảnh và camera | Quy ước lật gương, tiêu cự/phối cảnh, biểu cảm và độ che khuất của từng nguồn. |
| Đặc điểm bề mặt | Nốt ruồi, mức trang điểm, tông da dưới ánh sáng kiểm chuẩn; tách khỏi vật liệu thử. |
| Trung tính và biểu cảm | Trạng thái môi nghỉ, cấu trúc miệng/răng/hàm, điều khiển và reset; không khóa theo giả thuyết số răng hoặc khe môi cũ. |
| Dữ liệu nghiên cứu | Tái lập R01–R12; xác nhận nguồn candidate/receipt thực trước khi kế thừa kết quả cũ. |

## 10. Bộ bàn giao

Nguồn `.blend` chỉnh sửa được; script/delta, cấu hình và phụ tải đủ tái dựng; ảnh đối chiếu đúng góc nguồn, clay không tóc, các góc/biểu cảm/kiểu tóc theo NT-01–04; kết quả kiểm hình học, tích hợp và fresh reopen.

Mỗi cửa ghi: **Mã kiểm | Đạt / Không đạt / Chưa kiểm | Bằng chứng | Vùng/góc/biểu cảm/kiểu tóc còn lỗi hoặc ước lượng**. Truy nguyên phiên bản theo [version-record/SKILL.md](../../../../.agents/skills/version-record/SKILL.md). Việc đặt tài liệu tại `02_Masters` không phê duyệt hình học, DNA định lượng hoặc Head Master.

## 11. Truy nguyên và phạm vi biên tập

Hợp nhất DNA v002 Markdown/JSON, bàn giao nghiên cứu và yêu cầu Head trong AGENTS/mission cũ. Chỉ giữ yêu cầu, dữ liệu còn cần tái kiểm và bài học có thể tái sử dụng; bỏ mô tả anatomy suy diễn, dải target chưa được chốt, thông số shader thử, giao việc/nhánh cũ và phần lặp. JSON là phụ lục dữ liệu, không lặp quy trình hay tiêu chí của Markdown.

[Nguồn v002 lịch sử](https://github.com/Neragon09/DMV/blob/b2a4a3e9fc12f4e2fa53d72bb5a7eeb103256fa7/blender_v53_native/chatgpt_head/DMV_HEAD_DNA_v002.json) giữ bản gốc. [Biên bản dọn tài liệu](../../../../P1_DMV_Model/06_Archive/DMV_Reviews_And_Archive/documentation/DMV_HEAD_DNA_cleanup.json) ghi tệp thay thế, hash và phạm vi. Lượt này không dựng/render, sửa mô hình, xác nhận tỷ lệ mới hoặc thay đổi thư mục `references`.

## 12. Thư mục và cấu hình Head

Tài liệu và cấu hình Head hiện hành chỉ lấy từ thư mục này:

```text
specs/head/
├── DMV_HEAD_DNA_v002.md      # Đặc tả và nghiệm thu
├── DMV_HEAD_DNA_v002.json    # Dữ liệu nghiên cứu
├── WORKLOAD.json            # Cấu hình tiếp nhận từ lane Gemini, giữ dispatch tắt
├── STATUS.json              # Trạng thái ghi nhận, chưa phải kiểm mới
└── tools/                   # Bốn helper còn được loader tham chiếu
```

Không giữ bản cấu hình song song theo tên agent trong workspace hoặc repo. Lịch sử OCI đã bị thay thế và bản trước chuyển của cả bốn thư mục nằm trong [gói lịch sử](../../../../P1_DMV_Model/06_Archive/DMV_Reviews_And_Archive/documentation/DMV_HEAD_legacy_lanes.zip); chúng không phải cấu hình hiện hành. [Biên bản gom thư mục](../../../../P1_DMV_Model/06_Archive/DMV_Reviews_And_Archive/documentation/DMV_HEAD_FOLDER_cleanup_20261211.json) ghi danh sách và hash.

Các vị trí liên quan khác vẫn có mục đích riêng, không phải bản Head DNA khác:

| Vị trí trong workspace | Nội dung và vai trò |
|---|---|
| `DMV_repo/blender_v53_native/chatgpt_head/` | Classifier và bộ bootstrap/test runtime; không còn đặc tả hoặc workload Head. |
| `DMV_repo/blender_v53_native/inherited_head/FACE009_PHOTO_PATCH_001/` | Gói patch, delta và bằng chứng FACE009 kế thừa; không phải nguồn chuẩn mới. |
| `DMV_repo/v4.6/`, `v4.7/`, `v4.7.1/`, `v4.8/`, `05_versions/` | Candidate, pipeline và snapshot các phiên bản lịch sử; không phải bộ đặc tả Head hiện hành. |
| `P1_DMV_Model/06_Archive/DMV_Reviews_And_Archive/` | Review, tài liệu và bằng chứng lịch sử đã gom; không phải quyết định nghiệm thu mới. |
| `.runtime/dmv_gemini_head/`, `.runtime/dmv_oci_head/`, `.runtime/facefit/` | Candidate, ảnh, log và dữ liệu thử nghiệm; không quản lý yêu cầu hay nghiệm thu. |
| `.runtime/face_landmarker_py/` | Môi trường công cụ landmark. |
| `.runtime/head_dna_consolidation/`, `.runtime/head_folder_consolidation/` | Snapshot và kiểm tra phục vụ dọn tài liệu, không phải sản phẩm mô hình. |

Không di chuyển model, ảnh và nguồn thử nghiệm trong các vị trí runtime khi gom tài liệu. Bốn helper đã được sửa cách tìm gốc workspace. Các receipt cũ giữ hash code lịch sử; job mới phải pin hash code hiện hành. Việc sửa đường dẫn không chứng nhận hình học hoặc rig đạt production.

## 13. Nguồn dựng Head đã chọn

**Phôi làm việc:** `P1_DMV_Model/03_Working/DMV_GENESIS_BASE_RAW.blend` — Amala for Genesis 9. Dùng phần đầu từ phôi gốc để bắt đầu fitting, giữ nguyên file RAW và làm trên revision mới. Body v013 là nguồn đối chiếu tích hợp; không dùng file Body đang thay đổi làm pin của Head. Đây là lựa chọn kỹ thuật cho lượt thử, chưa phải khuôn mặt DMV hoặc Head Master đã được duyệt. Hash nguồn và căn cứ kiểm dữ liệu nằm tại `working_source_selection` trong [JSON](DMV_HEAD_DNA_v002.json).

| Nguồn | Vai trò và lý do |
|---|---|
| Genesis 9 từ nguồn RAW | Nguồn dựng chính: cùng dòng phôi với Body ứng viên, có lưới quad, xương mặt và cấu trúc mắt–mi–miệng riêng; giữ đầu vào ổn định cho fitting. |
| `DMV_BODY_QUAD_v013.blend` | Body đối chiếu khi tích hợp. File đã đổi hash trong lượt chọn nguồn; phải kiểm lại trước khi ghép. |
| FACE009 và đầu FaceBuilder kế thừa | Đối chiếu hình học/vật liệu và bài học fitting; không áp mapping hoặc delta của chúng lên Genesis. |
| MPFB v012 | Bản dự phòng; rig mặt và cấu trúc thành phần trong file đã kiểm còn ít hơn nguồn Genesis hiện có. |

Cần fitting lại theo nguồn trong INDEX và kiểm biểu cảm thực; không coi xương mặt hoặc số shape key là bằng chứng nhận diện/biểu cảm đã đạt. Worker và hợp đồng native v791 dùng topology/tên đối tượng khác; không tự đổi `canonical_scene` sang Genesis hoặc ghép cổ trước khi có recipe và giao diện tích hợp tương thích.

**CẦN XÁC MINH:** quyền sử dụng asset Amala cụ thể và phạm vi tự động hóa được phép. Không mặc định đây chỉ là Genesis Starter miễn phí. Trạng thái này được giữ trong hồ sơ nguồn; chưa có dựng/render hoặc phê duyệt thương mại phát sinh từ việc chọn nguồn.
