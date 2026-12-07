# DMV 3D Master | Gói tổng hợp đến v4.4

Gói lưu trữ snapshot toàn bộ 8 phiên bản hiện có. Không phải Git repository có lịch sử commit. Không sửa mesh, source code, báo cáo QA hay ảnh trong các release. Các thư mục release nằm ngang hàng để giữ quan hệ phụ thuộc của generator. Các file ZIP release đã được giải nén vào gói này, không lồng ZIP trùng lặp. Bỏ cache Python/Numba có thể tái tạo; các ảnh và log phụ được gom riêng.

## Bắt đầu
1. Giải nén toàn bộ gói ZIP một lần. Giữ nguyên tên và vị trí các thư mục.
2. Đọc `DMV_3D_Reconstruction_v4.4/README_VI.md`.
3. Trong Blender, File > Import > glTF 2.0, chọn `DMV_3D_Reconstruction_v4.4/02_mesh/DMV_Refined_v44.glb`.
4. Hoặc chạy script `DMV_3D_Reconstruction_v4.4/03_blender/build_dmv_blend.py` trên project mới. Script chưa được kiểm thử trong Blender. Không có .blend tạo sẵn.
5. Muốn tái tạo mesh từ mã nguồn, đọc README tương ứng từng phiên bản; giữ các thư mục phiên bản trước cạnh nhau.

## Các phiên bản
- v1.0: Reconstruction Dataset (22 file).
- v2.0: Human Base Mesh (22 file).
- v3.0: Anatomical Body Mesh (27 file).
- v4.0: Facial sculpt prototype (18 file).
- v4.1: Facial refinement prototype (18 file).
- v4.2: Reference-based facial fitting prototype (20 file).
- v4.3: Local facial topology prototype (21 file).
- v4.4: Human head template integration kit (24 file).

## Ràng buộc và trạng thái
165 cm, 49 kg (metadata), 92/58/94 cm. Theo QA đã lưu của v4.4, chiều cao 164,998299 cm, ba chu vi tại mặt cắt cố định 91,99885 / 58,00347 / 93,99838 cm. Đây là kết quả QA cũ, không phải kiểm định hình học mới khi đóng gói. v4.4 là bản làm mượt mesh + kit fitting template, chưa tích hợp template MakeHuman thật (tải không thành công), chưa nghiệm thu nhận diện, chưa kiểm tra self-intersection, rigging hoặc runtime Blender. Không có v5.0. Đọc `07_template/SOURCE.md` trong v4.4 để biết dependency ngoài. Không coi ảnh AI hoặc góc nhìn sinh thêm là dữ liệu đo thật. Ảnh áo dài trong thư mục ngữ cảnh không được xác nhận là nguồn fitting DMV.

## Kiểm tra lưu trữ
Từng file release đã được đối chiếu CRC với ZIP release tương ứng trước khi đóng gói. `MANIFEST.json` liệt kê SHA-256 của từng file dữ liệu; manifest không tự bao gồm chính nó hay README tổng hợp. ZIP được kiểm tra CRC sau khi tạo. Không kiểm thử lại Blender hoặc thuật toán mesh trong lần đóng gói.
