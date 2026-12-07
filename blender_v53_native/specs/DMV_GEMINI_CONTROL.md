# Oci giao việc trực tiếp cho Gemini

Kênh đã kiểm: native `agy.exe --print --output-format json --conversation <id>`. Không dùng lại extension/polling UI. [Workflow](DMV_WORKLOAD.md), [phiếu](DMV_TASK_TEMPLATE.md), [checklist](DMV_HANDOFF_CHECKLIST.md). Receipt chỉ nhận tệp, không duyệt chất lượng.

## Hai loại tác vụ hiện có

1. **Model viết/sửa/quyết định:** packet gồm task_id/component/workdir/prompt_file/model/effort/inputs/allowed_commands/expected_artifacts/timeout_seconds/resume_hint; conversation_id nối nhóm việc. Python PSF gọi `tools/dmv_gemini_control.py --task <packet>`. [Mẫu](templates/DMV_TASK_PACKET.template.json) có placeholder, không chạy trực tiếp.
2. **Chạy mã đã có, không AI:** Oci kiểm, khóa SHA và ghi authorization/command, gọi `tools/dmv_run_approved.py --task <build-packet>`. Runner đòi reviewer Oci, producer Gemini, ALLOW_ONE_TRIAL_BUILD và command/hash khớp; vẫn có pause/single-executor/review gates.

Một work item đi qua nhiều stage nhưng không phải mỗi stage một lượt AI. Stage trong phiếu là metadata runbook, không phải CLI flag hoặc engine tự tạo build packet/QA.

## Quyền và thông tin

- Input bất biến/output revision mới; giữ packet/input đã vào journal. Sửa bằng review/addendum hoặc revision mới sau đối soát.
- Model chỉ đọc tệp cần; binary worker dùng không phải text input. Manifest tách read_existing_files/write_new_files; grants không phải checklist đọc hết và không mở output trước khi tạo.
- Exact file/command grants riêng phiên; không wildcard/skip. Model/effort đúng cặp config. Không IDE/CLI cùng ghi nguồn.
- Oci đọc receipt/handoff ngắn/ảnh trước; mở thêm log/graph khi cần. Mã mới vẫn duyệt trước execution. Không gửi lại lịch sử dài.

## Gate và phục hồi

Controller đã có journal trước launch, input/output hash, observer không AI, chặn duplicate/input đổi/kết quả chờ kiểm, kiểm response/conversation/denied action/tệp. Nội dung phiếu và chất lượng thị giác do Oci kiểm, không giả định tự động.

Timeout/mất wrapper theo [continuity](DMV_CONTINUITY.md), không tự retry hay gọi model hỏi tiến độ. Exact grants không phải cách ly Windows; optional terminal sandbox cũ đã chặn Python. Tôn trọng pause Gon và trạng thái goal/tài khoản.

Khi tiếp tục: đọc [resume plan](DMV_RESUME_PLAN.json), kiểm task đang dở và dùng mã đã nộp; không gọi lại CLI chỉ để nhận cùng receipt.
