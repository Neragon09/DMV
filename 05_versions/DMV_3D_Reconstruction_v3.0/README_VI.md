# DMV v3.0 | Anatomical body mesh

Bản dựng hình học thủ tục để tiếp tục sculpt trong Blender. Nguồn: bộ tham số v2.0 và ảnh turnaround DMV v005 gốc; tái tạo lưới từ tham số, không chỉnh trực tiếp từng đỉnh mesh v2.0. Không phải bản scan hoặc phục dựng danh tính đã xác thực.

## Mở mô hình

- Blender: File > Import > glTF 2.0, chọn `02_mesh/DMV_Anatomical_120k.glb` (mét, glTF Y-up; Blender tự chuyển trục). Hoặc sử dụng OBJ với hướng Z-up, mặt trước -Y; kiểm tra hướng nhập. OBJ dùng mét và trục Blender.
- Để tạo .blend cùng ảnh tham chiếu và custom properties: mở project mới, workspace Scripting, mở file `03_blender/build_dmv_blend.py`, Run Script. Script không xóa object cũ; lưu file mới tại thư mục gói. `USE_DENSE=True` để chọn bản mật độ cao. Script đã kiểm tra cú pháp, chưa chạy bằng Blender vì runtime không cài Blender.
- `05_preview/`: preview render bằng phần mềm từ mesh xuất, không phải ảnh AI. Các panel cận cảnh được cắt lưới để nhìn ngón; phần cắt không phải lỗ trên mesh đầy đủ.

## Phạm vi

- Giữ 165 cm, ba vòng 92/58/94 cm tại cao độ mặt cắt v2.0; 49 kg là metadata, không phải mass vật lý. Tolerance ±0,5 cm do dự án đề xuất.
- Thân, vai, nách, khung chậu, đầu gối, bắp chân, khuỷu, mắt cá: điều chỉnh hình học thủ tục và blend bề mặt. Bàn tay và chân có 5 trục ngón mỗi bên, hình học đối xứng. Bàn tay/bàn chân vẫn dạng khối, chưa có móng, nếp gấp, khớp tinh vi.
- Giữ đầu placeholder để xử lý nhận diện ở v4.0; không có tóc, UV, texture da, rig, retopology quad, hoặc mô phỏng trang phục. Mô hình trung tính dùng để dựng trang phục.
- Số đo 3 vòng được lấy theo đường giao của mặt phẳng ngang và lưới tại cao độ cố định, chọn vòng thân trung tâm, không tính tay. Không phải đo toàn bộ các cực trị vòng cơ thể hay chứng minh khớp ảnh thật.
- Vị trí khớp v1.0 vẫn là giả định và chưa được fit vào mesh mới. Không có ảnh trực giao hiệu chuẩn; chưa kiểm tra tự giao, biến dạng hoặc sự chính xác giải phẫu chuyên môn. Hình thể v3.0 vẫn cần sculpt thủ công. Dữ liệu ảnh gốc không bị sửa.

## Tái tạo

`06_generator/generate.py`: Python với numpy, scipy, scikit-image, trimesh, vtk; `render_preview.py`: thêm opencv-python, Pillow. Dùng `python generate.py` từ bất kỳ thư mục nào. Tái tạo và xuất mesh; có thể mất nhiều RAM. Script dùng ảnh tham chiếu ở bước xem xét, không chạy photogrammetry. Tham số ngón và mặt cắt lưu trong `01_source/v3_anatomical_parameters.json` (H = giả thuyết hình học).

## Nghiệm thu

Xem `04_qa/validation.json` và `04_qa/digit_topology.json` cho dữ liệu định lượng. Kiểm tra lại trong Blender bằng ảnh gốc trước khi sang v4.0.
