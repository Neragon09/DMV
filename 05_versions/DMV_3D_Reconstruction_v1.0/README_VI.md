# DMV 3D Reconstruction Dataset v1.0

**Mục tiêu:** dựng nhân vật DMV v005 trong Blender từ ảnh turnaround gốc và thông số khóa. Đây là dataset + scaffold, chưa phải mô hình 3D hoàn chỉnh.

## Thông số khóa (L)

Chiều cao 165 cm; cân nặng 49 kg; vòng ngực 92 cm; vòng eo 58 cm; vòng mông 94 cm. Cân nặng chỉ là metadata. Không thay đổi các giá trị này nếu chưa có phê duyệt.

## Cấu trúc

- `01_sources/`: ảnh turnaround nguyên bản và sheet AI cũ (chưa xác thực; không dùng làm nguồn số đo mới).
- `02_reference_views/`: 5 crop toàn thân, 2 crop khuôn mặt, 3 sheet PNG có đường chuẩn và landmark. Các ảnh vẫn có phối cảnh chưa biết, KHÔNG phải ảnh trực giao đã hiệu chuẩn.
- `03_geometry/`: manifest, 30 mặt cắt (128 điểm/mặt cắt) JSON và CSV, 18 mốc hình thể 2D, 12 mốc mặt 2D, 27 tọa độ khớp/mốc dự kiến và 21 xương, danh sách dữ liệu còn thiếu.
- `04_blender/`: script tạo scene có 3 image plane đã pack, 30 vòng mặt cắt, hệ xương nháp, 3 loft mesh mở ẩn mặc định và thước chiều cao. Chưa có file .blend sẵn.
- `05_qa/`: kết quả kiểm định dữ liệu độc lập với Blender.

## Quy ước và nguồn gốc

L = thông số mục tiêu do người dùng khóa; E = ước tính quan sát 2D; H = giả thuyết hình học; U = chưa biết. Mọi vòng mặt cắt là H dù ba chu vi mục tiêu L được khớp chính xác. Chiều rộng và chiều sâu hiệu chỉnh theo tỷ lệ cạnh ước tính, sau đó scale ellipse để khớp chu vi; đường bao thực có thể khác. Vòng đùi và cẳng chân đối xứng giả định. Không coi vị trí joint là tâm khớp đo được.

Tọa độ JSON: cm, X dương về bên phải cơ thể, Y dương về sau, Z dương lên, mặt đất Z=0. Đây là quy ước dữ liệu; script chuyển sang hệ tay phải Blender: (-X, Y, Z)/100, đơn vị m. Mốc đỉnh tóc dùng để scale ảnh, không phải vertex hộp sọ đã đo. Các ảnh không xác định camera nội/ngoại tham số; không triangulate 3D từ các ảnh này.

## Chạy trong Blender trên Windows

1. Giải nén toàn bộ ZIP, giữ nguyên thư mục.
2. Mở Blender với file mới (script xóa object trong scene hiện tại). Chuyển workspace Scripting.
3. Trong Text Editor chọn Open, mở `04_blender/build_reference_scene.py` (không copy vào text chưa lưu).
4. Nhấn Run Script. Script dự kiến lưu `04_blender/DMV_REFERENCE_SCAFFOLD.blend`.
5. Numpad 1 = Front, Ctrl+Numpad 1 = Back, Numpad 3 hoặc Ctrl+Numpad 3 để xem hai bên (ảnh right nằm bên subject-right, trục -X). Có thể bật/tắt collection để quan sát. Loft proxy ẩn mặc định; bật từng object qua Outliner để kiểm tra, không dùng làm mesh cuối.

Hoặc PowerShell (đổi đường dẫn Blender theo bản cài):

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe' --background --factory-startup --python 'D:\DMV_3D_Reconstruction_v1.0\04_blender\build_reference_scene.py'
```

Script nhắm Blender 4.x/5.x, đã kiểm tra cú pháp Python, chưa chạy trong Blender vì môi trường tạo dataset không có Blender/bpy. Không chạy trên dự án đang chỉnh sửa. Nếu file scaffold trùng tên, Blender có thể ghi đè; hãy sao lưu trước khi chạy lại.

## Workflow cho AI Agent / 3D artist

1. Đọc manifest và unknowns trước, xem ảnh gốc. Không dùng số đo trên infographic AI cũ như số đo thực tế.
2. Import scaffold, kiểm tra silhouette ở front/right/back; chỉnh giả thuyết mặt cắt có log thay đổi. Không thay khóa L.
3. Dựng base mesh hợp nhất, ưu tiên silhouette, rồi sculpt mặt theo crop. Các loft chỉ minh họa, không đủ tay, đầu, bàn chân hoặc topology kết nối.
4. Retopology, UV, vật liệu, tóc, rig và weight painting; chuyển sang rest pose chuẩn A-pose nếu cần. Kiểm tra lại số đo ở pose trung tính.
5. QA cuối: chiều cao 165 ±0.5 cm và 3 vòng 92/58/94 ±0.5 cm là ngưỡng đề xuất, không phải kết quả đã đạt của một mesh cuối; kiểm tra mặt và silhouette đa góc, topology, biến dạng khớp, texture. Không suy ra cân nặng từ mesh.

## Dữ liệu còn thiếu

Cần ảnh trực giao thật hoặc ảnh đã hiệu chuẩn từ trước/sau/trái/phải, close-up khuôn mặt biểu cảm trung tính không che tai, ảnh tay/chân, các kích thước có thước đo (đặc biệt độ sâu thân, đầu, chân ngực). Nếu không có nguồn mới, phải duyệt các giả định để biến chúng thành quyết định thiết kế, không gọi là số đo thực tế.

## Tài liệu API

Blender Python API Quickstart: https://docs.blender.org/api/current/info_quickstart.html
Blender Object API: https://docs.blender.org/api/current/bpy.types.Object.html
