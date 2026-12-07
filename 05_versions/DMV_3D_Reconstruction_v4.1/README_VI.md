# DMV v4.1 – Facial refinement prototype

## Phạm vi và trạng thái
Bản thử nghiệm hình học, **chưa nghiệm thu nhận diện DMV**. Dựng lại vùng đầu từ mesh v3.0 và các tham số v4.0, tinh chỉnh hình học mũi, môi, cằm, má, hàm, tai và hốc mắt. Hai nhãn cầu là object độc lập, có màu đỉnh để minh họa hướng nhìn. Các mốc 3D đều là giả định thiết kế, không phải phép đo trên người thật.

Nguồn đã dùng: turnaround DMV v005, ảnh crop chính diện/nghiêng từ turnaround. Ảnh mặt mới ở lượt gửi cuối không xuất hiện dưới dạng file truy cập được trong phiên này, nên chưa dùng để fitting. Không thay thế bằng ảnh khác mà coi là nguồn mới. Chưa có fitting theo mô hình đầu người tham số hóa được huấn luyện, chưa có đối chiếu định lượng silhouette với ảnh mới.

## Mở trong Blender
Giải nén gói, mở Blender và chọn File > Import > glTF 2.0, chọn `02_mesh/DMV_Facial_v41.glb`. GLB có 3 object: DMV_Body, Eye_R, Eye_L. Màu mắt là vertex color, không phải PBR texture. Trong Material Preview có thể xem màu; Solid có thể cần Color Type = Vertex tùy phiên bản. Dữ liệu OBJ dùng mét, Z-up, mặt hướng -Y; GLB theo chuẩn glTF Y-up.

Có thể chạy `03_blender/build_dmv_blend.py` trong Blender Text Editor từ thư mục đã giải nén. Script nhập GLB, giữ object cũ, thiết lập đơn vị, gắn metadata và lưu .blend tên riêng. Blender không có trong môi trường tạo file: script đã kiểm cú pháp nhưng chưa thực thi trong Blender. Chưa bàn giao .blend tạo sẵn.

## Dữ liệu và QA
- `02_mesh`: GLB đầy đủ, OBJ thân, hai OBJ mắt độc lập.
- `01_source`: ảnh tham chiếu gốc, facial landmarks trước đó, thông số mắt giả định.
- `04_qa/validation.json`: phép đo trực tiếp ở mặt cắt cũ, kiểm tra lưới kín, hướng mặt, số thành phần, đọc lại OBJ/GLB.
- `05_preview`: render thực từ mesh, không phải ảnh AI. So sánh v4.0/v4.1 bằng phép chiếu trực giao minh họa.
- `06_generator/refine_face.py`: chạy với đường dẫn OBJ v3.0 standard; cần numpy, scipy, trimesh. Render preview cần thêm Pillow, OpenCV và OBJ v4.0 để so sánh.

## Giới hạn
Thân dưới vùng cổ được giữ nguyên ở các đỉnh gốc. Cân nặng 49 kg chỉ là metadata. Mí là relief bề mặt kín bao quanh nhãn cầu nhúng; chưa tạo mép mí thật, chưa có khoang miệng, răng, tóc, rig hoặc UV. Giao nhau mắt/thân là chủ ý ở bản thử, chưa đủ topology để animation. Chưa kiểm tra tự giao nhau toàn mô hình. Hình đầu vẫn cách xa ảnh gốc, cần fitting bằng ảnh mặt chính diện/ảnh nghiêng đủ nét hoặc scan và sculpt lại trước v5.0. Không nên xem bản này là bản sao chính xác.
