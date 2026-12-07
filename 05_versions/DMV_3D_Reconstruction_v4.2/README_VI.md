# DMV v4.2 | Photo-guided facial fitting

Bản thử nghiệm hình học thực tế, kế thừa mesh DMV v4.1 và sử dụng ảnh mặt gốc 612 × 915 px do người dùng bổ sung. Chưa đạt nghiệm thu nhận diện; không phải quét 3D, không phải model production.

## Sử dụng
1. Giải nén ZIP.
2. Blender: File > Import > glTF 2.0, chọn `02_mesh/DMV_Facial_v42.glb` (body + hai nhãn cầu).
3. Hoặc mở file `03_blender/build_dmv_blend.py` trong Scripting và Run Script. Script không xóa object hiện có, nhập GLB, đóng gói ảnh gốc và lưu project mới. Blender runtime chưa kiểm thử. Chưa có .blend tạo sẵn.
4. `DMV_Facial_v42_body.obj` chỉ chứa body; hai OBJ mắt riêng. OBJ dùng mét, Z up, -Y trước; GLB dùng hệ trục chuẩn glTF Y up.

## Nguồn dữ liệu và kỹ thuật
`primary_face.jpg` là ảnh người dùng gửi. `turnaround_original.png` là dữ liệu tham chiếu cũ; sheet AI là minh họa chưa kiểm chứng, không dùng để fitting. 11 mốc 2D đặt thủ công, một mốc bị che khuất có trọng số thấp. Các anchor 3D tương ứng lấy gần vị trí giả định trên relief v4.1. Tối ưu camera weak-perspective và bảy tham số hình dạng đối xứng có giới hạn; không suy ra chiều sâu thật hoặc chi tiết bất đối xứng. Có hiệu chỉnh relief mí mắt và dịch nhãn cầu cứng. Biểu cảm miệng ở ảnh gốc không được tái tạo thành khoang miệng hoặc neutral face đáng tin cậy. Dữ liệu cân nặng chỉ là metadata.

`01_source/landmark_fit.json` lưu mốc, tọa độ trước/sau, camera và tham số fitting. `05_preview/landmark_overlay.png` là overlay mốc; `DMV_v42_face_preview.png` là render từ mesh. Sai số chiếu lại có trọng số trên chính các mốc dùng để fitting giảm từ 7,83 xuống 5,56 pixel (trước hiệu chỉnh relief mí cuối); đây không phải thước đo độ giống nhận diện. Hai tham số vertical mouth/eye chạm giới hạn tối ưu. Không ngoại suy mức độ chính xác 3D.

## Kiểm tra
`04_qa/validation.json`: 360.721 vertices, 721.438 triangles cho body; 54.991 đỉnh dưới ngưỡng Z=1,398 m giữ nguyên trong sai số số học; số đo chiều cao và ba vòng tại mặt cắt cũ đạt dung sai ±0,5 cm. Body kín và winding nhất quán, không có mặt diện tích dưới 1e-14 m². Hai mặt có hướng pháp tuyến thay đổi >90° so với v4.1; cần kiểm tra ở vùng mặt khi retopology. Chưa kiểm tra tự giao nhau, animation, Blender runtime; mắt nhúng trong relief, chưa có mí mắt mở thực sự, tóc, texture, topology miệng. Không chuyển sang v5.0 với tiêu chí identity đã đạt.

## Tái tạo
Giữ thư mục v4.1 đã giải nén bên cạnh v4.2. Python: `pip install numpy scipy trimesh pillow opencv-python`. Chạy `python 06_generator/fit_photo.py /path/to/v4.1` và `python 06_generator/render_preview.py /path/to/v4.1`. Generator xuất lại mesh, JSON, preview; cần font DejaVu trong môi trường render (đường dẫn Linux trong mã).

## Tiếp theo
v4.3: chuyển sang template head có topology khuôn mặt thật, fitting multi-view và chỉnh sculpt thủ công hoặc công cụ chuyên biệt. Cần ảnh chính diện và góc nghiêng thật, biểu cảm trung tính, tóc vén, ánh sáng đều. Chỉ chuẩn hóa topology sau khi nhận diện được chấp thuận.
