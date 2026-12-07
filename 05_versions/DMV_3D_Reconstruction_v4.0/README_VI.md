# DMV v4.0 — Facial sculpt prototype

Mục tiêu: nâng cấp head placeholder v3.0 thành hình khối mặt tham chiếu, giữ nguyên cơ thể. Đây là bản prototype thủ tục, chưa đạt nghiệm thu nhận diện DMV. Không phải bản scan, không sử dụng mô hình nhận diện hoặc khôi phục 3D từ ảnh đã hiệu chuẩn.

## Mở Blender
1. Giải nén ZIP.
2. Blender > File > Import > glTF 2.0, chọn `02_mesh/DMV_Facial_v4.glb` (mét, glTF Y-up, importer chuyển về Z-up).
3. Hoặc mở script `03_blender/build_dmv_blend.py` trong workspace Scripting và Run Script; script dùng OBJ Z-up, tạo collection mới và lưu file .blend. Chưa thực thi thử trong Blender; chạy trên project mới. Không có file .blend sẵn.
4. Để sculpt chi tiết, chọn `02_mesh/DMV_Facial_v4_dense.obj` (mét, Z-up, trước -Y). Đặt trục nhập OBJ sao cho giữ Z-up và trước -Y.

## Nội dung
- `01_source`: ảnh turnaround nguyên bản, 2 ảnh mặt cắt từ ảnh gốc, mốc 2D cũ, thông số guide 3D giả định và QA v3.
- `02_mesh`: OBJ standard và dense, GLB standard.
- `03_blender`: script không cần gói Python ngoài Blender.
- `04_qa`: kiểm định lưới và kích thước, chưa kiểm tra tự giao hoặc độ biến dạng.
- `05_preview`: so sánh đầu v3 và v4 render từ mesh.
- `06_generator`: mã tái tạo hình học và render preview.

## Ràng buộc và quyết định kỹ thuật
Chiều cao 165 cm, cân nặng metadata 49 kg, ngực 92 cm, eo 58 cm, mông 94 cm. Dung sai thiết kế ±0,5 cm tại cao độ đo v3. Các tọa độ đỉnh dưới Z=1,398 m được giữ nguyên đến sai số số học. Tăng mật độ tam giác vùng đầu và biến dạng cục bộ bằng các hàm Gaussian và đường cong PCHIP. Giữ đối xứng gần đúng, hộp sọ và tư thế v3; các chi tiết bị tóc che được giả định. Mắt là relief kín, không có nhãn cầu hoặc khe mí mở; môi kín, không có khoang miệng; tai là relief đơn giản, không có ống tai. Tóc, UV, texture, rig và topology quad chưa được tạo. Hình dáng khuôn mặt còn thô, khác ảnh nguồn, không được coi là bản sao nhận diện. Mốc 3D trong JSON là guide thiết kế, không phải tọa độ đo trên mesh.

## Tái tạo
Yêu cầu Python, numpy, scipy, trimesh, Pillow, OpenCV. Giải nén v3.0 cạnh v4.0. Chạy `python 06_generator/sculpt_face.py /path/to/DMV_3D_Reconstruction_v3.0/02_mesh` và `python 06_generator/render_preview.py` (preview đọc v3 từ thư mục sibling mặc định). Nguồn v3 không nằm trong ZIP v4 để tránh trùng lặp. Có thể nhập GLB độc lập không cần v3.

## Điều kiện nghiệm thu còn thiếu
Cần ảnh cận mặt gốc rõ hơn, chính diện trung tính và hai góc nghiêng, tóc vén tai; hiệu chỉnh sculpt thủ công hoặc fitting mô hình đầu có topology thích hợp. Kiểm tra silhouette đa góc, mốc mắt/mũi/miệng/hàm, nhãn cầu và mí mắt, tai, sau đó mới chốt nhận diện để retopology. Không dùng số liệu kích thước cơ thể như chỉ số độ giống mặt.
