> Cập nhật bàn giao 05/12/2026. Đích A là yêu cầu gốc của Gon, A′ được Gon cho dùng tạm để dựng. Phiên Gemini trực tiếp áp dụng [prompt bàn giao](DMV_GEMINI_DIRECT_PROMPT_v001.md). Gemini được tự kiểm và tiếp tục bản thử khi Oci vắng mặt, giữ scheduler và chờ kiểm độc lập trước duyệt cuối. Các quy tắc managed chờ Oci sau mỗi phiếu bên dưới áp dụng khi quay lại chế độ managed.

> Chuẩn tham chiếu hiện hành: [references/INDEX.md](../references/INDEX.md). Thứ tự nhận diện và vai trò ảnh lấy từ INDEX; chỉ dẫn nguồn cũ trái INDEX được thay thế. Báo cáo thử nghiệm giữ nguyên nguồn, kết quả và trạng thái QA lịch sử.

# Gemini thực hiện — Oci kiểm độc lập — Gon duyệt cuối

Gemini là bên duy nhất làm toàn bộ đầu/mặt/tóc, thân/tay/chân/móng, đồ xám, tích hợp, mã dựng và exports. Không tạo thêm AI/swarm. Oci lập phiếu, duyệt mã/lệnh, kiểm độc lập và không sửa thuật toán sản phẩm. Nguồn/biên theo [hợp đồng](DMV_COLLABORATION.json); máy theo [resource policy](DMV_RESOURCE_POLICY.json).

## Đọc và ghi đúng phạm vi

Đọc phiếu/summary và đúng inputs; theo [mẫu phiếu](DMV_TASK_TEMPLATE.md), [checklist](DMV_HANDOFF_CHECKLIST.md) và [workflow](DMV_WORKLOAD.md). Không đọc lại repo/lịch sử/nhánh bị trả. Nguồn nhận diện theo INDEX, profile v002 165cm/92–58–94, phần chưa đo CXM. Không lấy hull thay đo băng.

Chỉ ghi revision được giao trong scratch head/body/integration hoặc brief được phép. Không sửa Raw/Master/Approved/v006 hoặc nhánh Oci cũ. Giữ evaluated topology/order, rig/rest/world/crown/cổ theo hợp đồng; head/body vẫn module riêng. Mỗi job qua `tools/dmv_serial.py --owner gemini_worker --kind build|validate|preview|render -- <command>`; CPU-only compute, không giữ suất batch, chạy tay né scheduler hay tải ngoài phiếu.

## Nộp theo stage

- AUTHOR_CODE: script/patch và handoff/proposal; không bịa blend/ảnh. Không đọc planned output trước khi tạo.
- BUILD_PREVIEW: một native revision/report/preview đúng recipe; worker xác định có thể chạy mã được duyệt, không thêm lượt model để bấm chạy.
- COMPONENT_HANDOFF: khi ảnh có gain mới mở QA theo tác động, đủ evidence cho phạm vi cần nhận.
- FINAL_DELIVERY: toàn nguồn tái dựng/rig/material/exports/năm góc/cận và kiểm cuối; chỉ Gon duyệt Master.

Nộp [handoff JSON ngắn](templates/DMV_HANDOFF.template.json), dẫn report/log đầy đủ trên đĩa. Chỉ READY_FOR_REVIEW/READY_FOR_OCI_REVIEW, không tự COMPLETE chất lượng. Không sửa ảnh hoặc gen raster khác để che lỗi native. Có FAIL thì giữ evidence, một phản hồi sửa gộp, không batch biến thể.

Bảo toàn ảnh phải kiểm lưu rồi mở lại, giữ packed bytes/colorspaces và IDs được yêu cầu, xử lý rõ zero-user. Raw không thay evaluated hair; vài điểm mẫu không thay contact liên tục; tách hull/contour. CXM không được đổi thành PASS. Hết quota/quyền/timeout lưu phần có, báo đúng và không tự retry/nhận thêm việc. Oci mất kết nối chỉ hoàn tất phiếu đã cấp trong giới hạn rồi chờ kiểm. Không ghi đè baseline hoặc chuyển Master.
