# DMV 3D Reconstruction v2.0 — Human Base Mesh

## Bàn giao
- `02_mesh/DMV_BaseMesh_60k.obj`: lưới tam giác 60.000 faces, tọa độ mét, Z up.
- `02_mesh/DMV_BaseMesh_60k.glb`: glTF 2.0, mét, Y up theo quy ước glTF.
- `02_mesh/DMV_BaseMesh_dense.obj`: lưới mật độ cao, phù hợp sculpt nháp.
- `03_blender/build_dmv_blend.py`: script Blender, nhập trực tiếp OBJ thành mesh, đặt đơn vị, tạo ảnh tham chiếu, lưu .blend.
- `01_source/`: dữ liệu v1.0 liên quan và thông số hình học giả định v2.0.
- `04_qa/validation.json`: QA đo trực tiếp mesh; `05_preview/`: ảnh render phần mềm từ mesh.

## Mở bằng Blender
1. Giải nén toàn bộ ZIP, giữ nguyên thư mục.
2. Mở project mới trong Blender (khuyến nghị 4.x).
3. Scripting > Text Editor > Open > `03_blender/build_dmv_blend.py` > Run Script.
4. Script tạo `DMV_BASE_MESH_v2.0.blend` ở thư mục gốc gói, không ghi đè tên đã tồn tại.
5. Ảnh tham chiếu front/right được nhúng và ẩn mặc định; bật trong Outliner khi cần.
Hoặc File > Import > glTF 2.0 (.glb) > chọn file 60k. Đây là cách nhanh nhất, rồi File > Save As.
Với OBJ: nhập với quy ước Z up, Y forward, scale 1, hoặc dùng script để tránh sai trục.
Script đã kiểm tra cú pháp Python, chưa chạy trong Blender vì môi trường tạo gói không có Blender.

## Ràng buộc
165 cm, 49 kg (metadata), ngực 92 cm, eo 58 cm, mông 94 cm.
Đo chu vi tại Z=119.593, 104.671, 87.616 cm từ dữ liệu v1.0, chọn vòng kín thân giữa (loại tay).
Dung sai đề xuất ±0,5 cm; không đồng nghĩa chu vi cực đại/tối thiểu trên toàn bộ thân.
Lưới được dựng từ các ellipse v1, thêm profile tay, bàn chân và đầu giả định, hợp nhất trường vô hướng và marching cubes, làm mượt nối khớp, giảm mật độ.
Trục nguồn X dương bên phải nhân vật được đảo sang X dương bên trái nhân vật trong Blender, Y dương về sau, Z lên; đổi cm sang m.

## Giới hạn
Đây là mannequin proxy một khối, không phải bản sao giải phẫu/nhận diện. Khuôn mặt trơn, bàn tay chưa tách ngón, bàn chân chưa tách ngón, tóc và quần áo chưa có. Vùng vai, ngực, hông, nách, đũng cần sculpt. Tư thế gần đứng thả lỏng, tay chỉnh nhẹ để tách vòng cắt ngực; không phải A/T pose.
Không có UV, quad retopology, rigging, skin weights hoặc vật liệu da. Chưa kiểm tra self-intersection, biến dạng hay độ khớp silhouette hiệu chuẩn. Cân nặng không suy từ mesh.
Không kèm .blend chạy sẵn; dùng GLB hoặc script Blender để tạo file đó.
Milestone tiếp theo: v3.0 Anatomical Body Mesh, chỉnh chuyển tiếp hình khối, tay/chân, hiệu chỉnh silhouette, kiểm lại 5 thông số.
