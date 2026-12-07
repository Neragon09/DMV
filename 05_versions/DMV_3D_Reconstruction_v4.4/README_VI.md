# DMV v4.4 | Human head template integration kit

**Trạng thái:** Bàn giao bản xử lý lưới cũ và bộ công cụ tích hợp template. Chưa có template MakeHuman được fitting thực tế, chưa nghiệm thu nhận diện. Không phải bản production. Không có file .blend dựng sẵn.

## 1. Mở bản mesh thử nghiệm

Giải nén toàn bộ ZIP, mở Blender project mới, File > Import > glTF 2.0, chọn `02_mesh/DMV_Refined_v44.glb`. Hoặc mở `03_blender/build_dmv_blend.py` trong workspace Scripting và Run Script. Script không xóa object hiện có, tạo collection mới và lưu file .blend mới. Blender runtime chưa được thử trong môi trường tạo gói. OBJ dùng mét, Z lên, -Y hướng mặt; GLB đổi trục theo glTF Y-up, Blender importer chuyển lại.

## 2. Điều đã thực hiện

- Làm mượt có trọng số 18 vòng Taubin ở vùng đầu, cố định 761 đỉnh viền khe mắt/miệng và tất cả 54.991 đỉnh dưới Z=1,398m; giới hạn dịch chuyển mỗi đỉnh 1,2 mm. Dịch hai cụm răng nháp lùi 1 mm; chưa kiểm tra va chạm.
- Đo trực tiếp các mặt cắt đã định của mesh. Chiều cao 164,9983 cm; ngực 91,99885 cm; eo 58,00347 cm; mông 93,99838 cm. Cân nặng 49kg chỉ là metadata. Đo chu vi tại cao độ z 1,19593 / 1,04671 / 0,87616 m; không khẳng định đó là cực trị chu vi trên toàn bộ cơ thể.
- Lưới kín, hướng mặt nhất quán, 361.083 đỉnh, 722.162 tam giác. Không thay đổi topology so với v4.3. Chỉ số góc nhị diện trung bình tại 23.970 cặp mặt vùng nối giảm 14,6095 xuống 12,3788 độ. Không phải chỉ số nhận diện.
- `05_preview/DMV_v44_preview.png` là render từ mesh thật; mắt và răng vẫn có lỗi rõ ràng. Chưa có fitting mới theo ảnh, chưa phục dựng tai, chưa kết nối template mới, chưa kiểm định giao nhau.

## 3. Tích hợp template trên máy anh (bước bắt buộc)

1. Tải template MakeHuman theo `07_template/SOURCE.md` hoặc sử dụng head template khác có giấy phép phù hợp. File MakeHuman base.obj là toàn thân, không đưa nguyên file vào fitter. Dùng Blender chọn và tách phần đầu/cổ, loại bỏ helper geometry, mắt, răng và tóc. Tạo head-only OBJ. Không thay đổi DMV body.
2. Dùng Blender để kiểm tra vị trí landmark trên head template và ghi các ID đỉnh theo đúng thứ tự OBJ (zero-based). `07_template/mapping_example.json` có 8 điểm đích và danh sách anchor rỗng. Điền ít nhất 7 landmark (khó nhìn thì bỏ null) và ít nhất 4 đỉnh anchor vùng gáy/đỉnh đầu/cổ. Anchor và landmark không được trùng. Không đổi thứ tự đỉnh sau khi lập mapping. Không dùng tâm nhãn cầu thay điểm khóe mắt. Các điểm đích là ước tính từ v4.2, không phải scan thật.
3. Trong terminal tại thư mục gói đã giải nén, cài Python dependencies: `python -m pip install numpy scipy trimesh`.
4. Chạy `python 07_template/fit_template.py head.obj mapping.json --out DMV_head_candidate.obj`. Thuật toán similarity alignment + RBF thin plate spline, giới hạn warp 25 mm, giảm warp tại chân cổ. Kết quả là đầu ứng viên riêng, chưa nối cổ. `DMV_head_candidate.qa.json` báo sai số điểm 3D so với đích giả định, không đo độ giống ảnh. Bản kiểm thử tổng hợp đã chạy; chưa thử với template thật. `--self-test` chạy lại kiểm thử tổng hợp.
5. Import đầu ứng viên vào Blender trong collection riêng. Đối chiếu với ảnh gốc và `02_mesh/DMV_Head_target.obj` (đầu mục tiêu cổ hở). Đánh giá chính diện, nghiêng, 3/4. Kiểm tra hốc mắt/mí/môi/tai và vùng gáy. Khi được nghiệm thu, mới tách đầu cũ ở vùng trên Z=1,398 m, retopo đường nối cổ và bridge/weld, kiểm tra manifold, normals, collision, chiều cao và chu vi. Không xóa đầu gốc trước khi candidate được duyệt. Không có script tự động weld vì topology/đường biên template chưa biết.

## 4. Tài liệu đi kèm

`01_source`: ảnh mặt gốc, turnaround và các điểm mốc cũ. `02_mesh`: mesh thử nghiệm và target đầu. `03_blender`: script import/lưu. `04_qa`: validation thực tế + kiểm thử thuật toán tổng hợp. `06_generator`: script xử lý mesh và render (chạy lại cần gói v4.3 ở thư mục bên cạnh; render cần Pillow, OpenCV, Numba và font DejaVu). `07_template`: công cụ fitting và mapping mẫu, nguồn tài sản.

## 5. Tiêu chí nghiệm thu trước v5.0

- Có head template thật, fit được vào target, duyệt độ giống khuôn mặt qua nhiều góc. Cần ảnh trực diện và nghiêng không bị tóc che nếu muốn tăng độ tin cậy.
- Đầu/cổ liền khối hoặc seam được xử lý đúng; không lỗi va chạm giữa mí, mắt, răng; không tự giao nhau.
- Duy trì chiều cao 165 cm và 92/58/94 cm trong dung sai 0,5 cm tại các mặt cắt định trước, khóa đỉnh cơ thể bên dưới đường nối.
- Chạy được trong Blender, lưu file .blend thực tế.

Không coi làm mượt cục bộ hoặc sai số landmark thấp là nghiệm thu nhận diện. Cần template thật và đánh giá trực quan trước khi v5.0.
