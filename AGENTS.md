# Quy tắc cho AI Agent
1. Đọc README, locked measurements, asset registry, decision log và QA hiện hành trước khi thay đổi.
2. GitHub là nguồn mã và tài liệu; Drive là nguồn tài sản nhị phân lịch sử. Không coi Git là bản sao đủ để build các phiên bản cũ. Kiểm tra SHA-256 trước khi dùng ZIP.
3. Không chỉnh sửa ảnh nguồn hoặc dùng ảnh AI sinh thêm như số đo thật. Phân biệt landmark ước tính, target từ mesh cũ và đo thực tế.
4. Khóa cơ thể v4.4, 165 cm, 92/58/94 cm tại mặt cắt định trước, dung sai ±0,5 cm. 49 kg chỉ là metadata. Giữ fallback. Không ghi đè mesh đã nghiệm thu hoặc xóa nguồn.
5. OBJ mét, Z-up, -Y forward; GLB Y-up. Bảo toàn vertex IDs khi dùng mapping, ghi rõ zero/one-based. Tôn trọng giấy phép nguồn.
6. Mỗi phiên bản mới cần source provenance, script tái tạo, QA machine-readable, preview từ mesh thật và trạng thái kiểm định. Không đánh đồng test mô phỏng, numerical gates hoặc khoảng cách điểm với nhận diện.
7. Không nối cổ trước khi semantic fitting và ngoại hình được duyệt. Kiểm tra tự giao, collision, normals, topology, seam, kích thước và Blender runtime trước production. Không chuyển v5 khi chưa đạt.
8. Không đẩy ảnh gốc/mesh lớn vào Git; duy trì private, không cấp quyền công khai. Không đặt token/secret trong source. Cập nhật manifest và changelog khi phát sinh tài sản.
9. Không di chuyển đường dẫn v4.6 và workflow đang chạy khi chưa kiểm thử thay thế. Không giả lập lịch sử Git cũ; ghi rõ import snapshot.
10. Báo trung thực sản phẩm đã chạy, blocker và việc còn thiếu; không ghi nhận PASS khi chưa kiểm thử.

## Quy định nghiệm thu bắt buộc cho đầu DMV (NT-01 đến NT-04)

Nguồn: yêu cầu trực tiếp của chủ dự án ngày 2026-12-08. Áp dụng cho công việc hoàn thiện đầu DMV trên mọi nhánh liên quan; không thay đổi quyền sở hữu hay trạng thái nghiệm thu của từng nhánh. Bổ sung, không thay thế các quy tắc trên, các cổng QA kỹ thuật đã chốt hoặc nghiệm thu toàn thân. Đọc mục này trước khi thực hiện, kiểm thử hoặc đề nghị bàn giao đầu DMV.

### Mục tiêu

Hoàn thiện đầu 3D DMV trong Blender, có hình dạng trung tính đúng nhận diện, bộ điều khiển biểu cảm và tóc tách riêng để thay kiểu. Facial Rig là một phần của đầu ra. Dù thay đổi biểu cảm, kiểu tóc hay góc nhìn, người xem vẫn phải nhận ra cùng một DMV và hình học phải biến dạng đúng giải phẫu. Quy định này chỉ nghiệm thu đầu, mặt và tóc, không thay cho nghiệm thu toàn thân.

### Nguồn chuẩn

Ưu tiên ảnh DMV Origin (1) đã duyệt. Đối chiếu hình khối đầu, đường hàm–cằm, tương quan mắt–mũi–miệng và các nét bất đối xứng nhìn thấy trong ảnh. Phần bị che hoặc không có góc ảnh thật chỉ được ghi là ước lượng. Không tự đặt số đo, dung sai hay dùng góc AI tạo làm bằng chứng xác nhận. Không đưa ảnh gốc hoặc tài sản riêng tư lên GitHub công khai; dùng nguồn được cấp quyền và ghi provenance.

### Bốn cửa nghiệm thu

**NT-01 | Nhận diện trung tính.** Tắt tóc và render đúng góc ảnh gốc để so trực tiếp. Kiểm thêm chính diện, ¾ trái/phải và nghiêng trái/phải. Dùng bản xám không texture để kiểm hình khối. Với góc không có ảnh thật, chỉ đánh giá tính hợp lý; không tuyên bố khớp ảnh gốc.

**NT-02 | Biểu cảm.** Trên cùng một đầu, thử nhắm mắt, cười nhẹ, cười lộ răng, nhíu mày và mở hàm ở mức vừa và mức lớn trong phạm vi rig. Kiểm chính diện và ¾. Mí phải khép theo nhãn cầu, hàm mở hợp lý, môi–má–cằm biến dạng liền mạch. Không chấp nhận lưới lật, rách, nếp gãy bất thường hay giao cắt ngoài chủ ý với mắt/răng. Reset điều khiển phải trả về đúng hình dạng trung tính.

**NT-03 | Đổi tóc.** Giữ nguyên camera, ánh sáng và biểu cảm. So cùng một đầu ở ba trạng thái: tắt tóc, tóc chuẩn và một kiểu khác làm lộ trán hoặc đường hàm. Đổi tóc không được đổi lưới mặt, vị trí mắt hay tỷ lệ đầu. Chân tóc phải bám da đầu; không nổi mảng hay xuyên trán, tai, gáy ngoài vùng tiếp xúc chủ ý.

**NT-04 | Kết hợp và mở lại.** Mở file bàn giao trong phiên Blender mới. Thử một biểu cảm với cả hai kiểu tóc rồi reset. Kiểm tra nguồn phụ tải được, điều khiển hoạt động và nhận diện vẫn nhất quán.

### Bàn giao và chốt

Khi đến lượt bàn giao, nộp .blend chỉnh sửa được, ảnh đối chiếu góc gốc, bản xám không tóc và ảnh kiểm thử; ghi phiên bản file và nguồn tham chiếu. Dùng bảng: Mã kiểm tra | Đạt / Không đạt / Chưa kiểm | Bằng chứng | Lỗi hoặc phần còn ước lượng. Nếu có lỗi, chỉ rõ góc nhìn, biểu cảm, kiểu tóc và vùng lỗi; sau khi sửa, chạy lại các phép thử liên quan.

Chỉ đề nghị nghiệm thu khi mọi cửa bắt buộc có bằng chứng đạt. Không lấy điểm khớp landmark hoặc kết quả kiểm lưới thay cho duyệt nhận diện. Chủ dự án là người duyệt nhận diện ở đầu trung tính và các biến thể, đồng thời quyết định có chốt Master hay không. Mục nào chưa mở được file, chưa xem được ảnh hoặc chưa chạy thử thì ghi “Chưa kiểm”. Workflow success không đồng nghĩa nghiệm thu.

## Workflow DMV Head đã thống nhất ngày 2026-12-08
Mục tiêu: một Identity Core trung tính đúng nhận diện DMV Origin (1), Facial Rig và Hair System tách biệt nhưng luôn giữ DNA hình học của cùng nhân vật. Ưu tiên hình khối tổng thể trước chi tiết; không lấy thành công kỹ thuật thay thế nhận diện.

| WP | Giai đoạn | Đầu ra và điều kiện chuyển tiếp |
|---|---|---|
| WP-01 | Reference analysis | Hồ sơ nhận diện, nguồn và sai lệch baseline; phân biệt quan sát, ước lượng và vùng không đủ dữ liệu. |
| WP-02 | Primary sculpting | Nặn hộp sọ, tỷ lệ các tầng mặt, silhouette, hàm và cằm; so toàn đầu nhiều góc, chọn phương án có căn cứ trực quan. |
| WP-03 | Secondary sculpting | Nặn mắt, mũi, miệng, má, thái dương và chuyển tiếp giải phẫu trên hình khối đã chọn. |
| WP-04 | Identity refinement | Tinh chỉnh nét riêng; đối chiếu toàn khuôn mặt với Origin; trình chủ dự án duyệt nhận diện trung tính. |
| WP-05 | Production mesh | Bảo toàn nhận diện, hoàn thiện topology, mắt/mí/mi, cấu trúc miệng và kiểm khả năng biến dạng; đạt NT-01. |
| WP-06 | Facial Rig | Điều khiển biểu cảm và reset, cùng Identity Core; đạt NT-02. |
| WP-07 | Hair System | Tóc chuẩn và kiểu tóc thay thế độc lập; đạt NT-03. |
| WP-08 | Master integration | File .blend chỉnh sửa được, mở lại, kiểm kết hợp, đóng gói và trình chủ dự án; đạt NT-04. |

Quy tắc thực thi: kiểm hình học cơ bản ngay khi nặn, giữ tất cả QA hiện hành, tránh tối ưu chi tiết khi primary form chưa ổn. Mỗi vòng nêu giả thuyết, phạm vi, nguồn, tham số thử nghiệm, kiểm hình học, render nhiều góc và quyết định dựa trên bằng chứng. Không coi tham số thử là số đo giải phẫu. Không giả định index evaluated mesh ổn định theo pose. Không tự chuyển WP khi đầu ra chưa đủ bằng chứng. Chủ dự án duyệt nhận diện và Master. Giữ baseline v791 bất biến, tách nhánh phát triển khỏi main, một heavy job mỗi lần trong cùng lane. Chỉ tích hợp thay đổi đã được đánh giá và được chủ dự án cho phép; không xuất nguồn riêng tư lên repo công khai. Không thay đổi lịch tự động hay quyền của lane khác.

Tài liệu nghiên cứu tham khảo (không phải nghiệm thu): [DMV_HEAD_RESEARCH.md](blender_v53_native/specs/DMV_HEAD_RESEARCH.md). Các kết quả thử nghiệm không thay thế bản build được duyệt.

## Tài liệu Head hiện hành sau chắt lọc

Đọc [Head DNA v002](blender_v53_native/chatgpt_head/DMV_HEAD_DNA_v002.md), [JSON](blender_v53_native/chatgpt_head/DMV_HEAD_DNA_v002.json) và [bàn giao nghiên cứu](blender_v53_native/specs/DMV_HEAD_RESEARCH.md). DNA là draft; các tỷ lệ, mô tả giải phẫu và ngưỡng mới còn CXM, không ghi đè các quy định đã chốt. Tên thư mục `chatgpt_head` không quy định nhánh làm việc. Dùng nhánh mới từ main cho phát triển tiếp và chỉ tích hợp trong phạm vi được chủ dự án cho phép.

### Chuẩn nhận diện bổ sung

Giữ Origin (1) là nguồn nhận diện ưu tiên. Đối chiếu thêm `DMV_IDENTITY_GOLD_REFERENCE_01.png`, asset `identity_gold_reference_01` trong [manifest](blender_v53_native/BINARY_ASSETS_MANIFEST.json), theo chỉ thị chủ dự án được ghi nhận trong nhánh lưu trữ ngày 2026-12-09. Kiểm hash trước khi sử dụng; không thay hoặc sửa Origin (1), không đưa ảnh hay URL riêng tư lên Git/CI công khai. Crop local REF-06C có hash khác Gold; quan hệ thị giác giữa hai tệp còn CXM.

Khi WP-04/NT-01, đối chiếu cả hai nguồn đã kiểm hash về tỷ lệ tổng thể, mắt–mũi–miệng, mí/khóe mắt, đầu/cánh mũi, môi, má, hàm/cằm. Tách hình học khỏi tóc che, trang điểm, ánh sáng và biểu cảm; không lấy ảnh hé môi làm yêu cầu neutral mở miệng. Dùng clay không tóc để kiểm hình khối và render vật liệu phù hợp để kiểm chất lượng thị giác, rồi kiểm nhận diện qua NT-02–04. Chủ dự án duyệt neutral trước WP-05 và quyết định Master. Giữ mọi QA hiện hành; không tự bật lịch.

Phê duyệt chắt lọc code/tài liệu không đồng nghĩa phê duyệt DNA, nhận diện, facial rig, hair system hoặc Master. Trạng thái và hạn chế bằng chứng nằm trong tài liệu bàn giao nghiên cứu; không dùng checkpoint cũ làm trạng thái vĩnh viễn.
