# DMV v4.5 | Automated MakeHuman head candidate pipeline

Trạng thái: **automation kit, chưa có head MakeHuman thật**. Tải nguồn bị chặn DNS và công cụ tải URL. Không có file .blend hoặc full-body v4.5 mới; không thay thế mesh v4.4. Google Drive chưa cập nhật theo yêu cầu.

## Thay đổi so với v4.4
- Không yêu cầu thao tác chọn/tách đầu trong Blender hoặc nhập ID landmark thủ công để chạy lần fitting sơ bộ.
- Tải hm08 từ commit được khóa, kiểm tra header; chỉ nhận group `body`, bỏ helper; cắt vùng đầu/cổ bằng cao độ tương đối (giả định 15,3% chiều cao, phải kiểm tra lại với nguồn thật).
- Giữ polygon của template, đổi trục Y-up +Z front sang DMV Z-up -Y front, căn chỉnh theo chiều cao đầu, fitting bề mặt nearest-neighbor có giới hạn 12 mm và làm mượt, cố định chân cổ. Không coi đây là semantic landmark fitting. Có thể sai ở mí, môi, tai; không tự động ghép cổ.
- Target là 306.092 đỉnh trích từ DMV_Head_target.obj v4.4, lưu float32. Ảnh mặt gốc và landmark ước tính v4.4 được giữ làm reference; không có phép fit mới trực tiếp vào pixel ảnh gốc.
- QA v4.4 đo lại từ body OBJ, giữ nguyên: 164,9983 cm; ngực 91,99885; eo 58,00347; mông 93,99838 cm; 49 kg là metadata.

## Chạy với AI Agent hoặc máy có Internet
Không cần MakeHuman UI. Python 3.10+, `python -m pip install -r requirements.txt`, rồi `python 06_pipeline/run_v45.py`. Windows có RUN_V45_WINDOWS.bat (cần Python launcher `py`). Nếu nguồn đã có: `python 06_pipeline/run_v45.py --source path/to/base.obj`. Tải chính thức từ URL ghi trong SOURCE.md. Kết quả dự kiến `02_mesh/DMV_Head_v45_candidate.obj`, `source_vertex_ids.json`, `04_qa/candidate_qa.json`. Không ghi đè body; chỉ xuất candidate nếu kiểm tra hình học sơ bộ đạt. Script Blender preview import vào collection riêng, chưa chạy trong Blender. Có thể mở GLB v4.4 trước để so sánh.

## Kiểm thử đã chạy
`python 06_pipeline/run_v45.py --self-test`: fixture tổng hợp, thử lọc helper, đổi trục, fitting vào cloud DMV thật, kiểm tra giới hạn dịch chuyển, đỉnh chân cổ, đọc lại OBJ. Fixture là sphere đơn giản, không kiểm tra chính xác crop MakeHuman thật hay topology quad thật. Đây không phải kiểm thử nhận diện hay bằng chứng đã tích hợp template. Xem 04_qa/pipeline_self_test.json và baseline_body.json. Preview đi kèm là v4.4, không phải render v4.5.

## Tiêu chí chưa đạt
Tải template thật, kiểm tra crop và polygon, mapping landmark theo ngữ nghĩa, kiểm tra mắt/môi/tai, collision và tự giao, đánh giá ảnh đa góc, nối cổ, kiểm định toàn thân, chạy Blender thực tế. Không chuyển v5.0 trước khi nghiệm thu. Giữ v4.4 làm fallback. Các thông số cơ thể được khóa ở v4.4, chưa đo trên mesh mới vì chưa có mesh ghép.
