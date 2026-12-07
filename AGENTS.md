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
