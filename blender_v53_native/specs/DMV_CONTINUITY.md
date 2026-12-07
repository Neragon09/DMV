# Tiếp tục công việc sau gián đoạn

Mã thực thi: [tools/dmv_continuity.py](tools/dmv_continuity.py) và [tools/dmv_gemini_control.py](tools/dmv_gemini_control.py). Journal: `.runtime/dmv_collaboration/continuity/state.json`. Chính sách thời gian ở DMV_GEMINI_CONTROL.json. Không đọc được quota còn lại theo cách đáng tin cậy thì ghi CẦN XÁC MINH, không đoán.

| Trạng thái | Ý nghĩa và bước tiếp |
|---|---|
| PAUSED_BY_GON | Chặn dispatch; chỉ resume sau chỉ thị Gon và xác minh goal active. |
| WAIT_COORDINATOR | Lease Oci hết; nguyên nhân chưa biết. Job đã giao có thể hoàn tất, kết quả chờ Oci kiểm. |
| RUNNING / WAIT_EXISTING_PROCESS | Có controller/child đúng PID và thời điểm tạo; không launch trùng. |
| WAIT_GEMINI_QUOTA | Mã lỗi quota có cấu trúc từ provider; không gọi thử lặp lại. Chờ bằng chứng đã khôi phục. |
| WAIT_RATE_LIMIT / WAIT_AUTH / WAIT_PERMISSION | Giữ riêng từng nguyên nhân; không coi mọi lỗi là quota. |
| WAIT_RECONCILE / WAIT_INPUT_CHANGED | Timeout, output thiếu, input đổi hoặc trạng thái chưa rõ; xem log, tệp, backend trước khi chọn revision mới. |
| RECOVERY_REVIEW_REQUIRED | Worker đã ghi output sau khi controller biến mất; khôi phục để Oci kiểm, không chạy lại. |
| READY_FOR_OCI_REVIEW | Có phản hồi/tệp phù hợp; chưa nghiệm thu chất lượng. |
| CHANGES_REQUIRED / ACCEPTED_FOR_NEXT_STAGE | Kết luận Oci kèm bằng chứng, không phải Master. |

## Trước và sau mỗi tác vụ

Trước launch, lưu nguyên phiếu và hash prompt/input, identity task, đường dẫn revision, ID hội thoại, timeout và mốc tiếp tục. Journal ghi controller/child PID kèm thời điểm tạo để tránh nhầm PID tái sử dụng. Log stdout/stderr được ghi xuống đĩa trong khi chạy. Sau khi xong, lưu mã thoát, receipt, SHA đầu ra; Gemini chỉ nộp kết quả, Oci ghi review riêng.

Lệnh `watch` là observer Python riêng, tự khởi chạy khi giao phiếu thật, không gọi AI và không khởi chạy việc mới. Nó phát hiện wrapper biến mất, chờ child còn sống, hoặc khôi phục output hoàn tất để review. Hết thời gian sống thì observer dừng; journal vẫn còn và `reconcile` khi Oci trở lại luôn là bước bắt buộc. Không bảo đảm observer sống qua đóng toàn bộ ứng dụng, restart máy hay mọi chính sách Windows; phục hồi từ đĩa là cơ chế dự phòng.

## Lệnh vận hành của Oci

Dùng `.runtime/python_psf_31210/bin/python.exe` gọi các script sau:

- `tools/dmv_continuity.py status` / `reconcile`: đọc, đối chiếu tiến trình/tệp. Không gọi Gemini.
- `resume --reason <chỉ-thị-đã-xác-minh>`: bỏ pause chủ động và cấp lease Oci; không tự xóa trạng thái quota/quyền Gemini.
- `touch`: làm mới lease khi Oci vẫn hoạt động; không thể bỏ pause Gon.
- `clear-worker-wait --evidence <tệp-bằng-chứng>`: chỉ sau khi Oci kiểm đã khôi phục và không còn hoạt động chưa rõ. Không tự retry task cũ.
- `review --task-id <id> --verdict CHANGES_REQUIRED|ACCEPTED_FOR_NEXT_STAGE --evidence <tệp-review>`: phải có tệp thực và hash nguồn/kết quả còn trùng.
- `pause --reason <chỉ-thị-Gon>`: chặn phiếu mới. Đồng thời pause owner tài nguyên để chặn/dừng Blender hợp tác.

Nếu receipt cũ đã có, gọi lại cùng phiếu chỉ đọc lại receipt, không tốn thêm lượt Gemini. Nếu nội dung phiếu/input đổi, phải dùng revision mới. Kết quả đang chạy hoặc mồ côi không được retry tự động. Nếu chưa biết Gemini phía backend còn hoạt động hay không, giữ WAIT_RECONCILE. Phần chưa lưu có thể mất; không cam kết giữ mọi thao tác đang diễn ra.

Kiểm thử bằng tiến trình giả lập và báo cáo `.runtime/dmv_collaboration/continuity_test_report.json`; không đồng nghĩa đã thử mọi cơ chế quota thực tế của nhà cung cấp, reboot hoặc chất lượng DMV.

Worker xác định có thể chạy mã Gemini đã được Oci duyệt và khóa SHA trong lúc model đang WAIT, nhưng không xóa WAIT hoặc gọi thêm AI. Cần review của Oci, đúng command/SHA và không có tác vụ/QA chưa xử lý. Điều này cho phép sử dụng mã đã có khi quota model gián đoạn; không tự phục hồi suy luận hay tạo công việc mới.


## Evidence for terminal native turns

A print timeout alone does not establish that the native turn stopped. Oci may clear the model wait only after identifying the exact conversation, confirming the local CLI is gone and verifying the last generation/tool steps are terminal with no active steps. For HEAD001-GEOMETRY-002, the installed CLI protobuf descriptor mapped CORTEX_STEP_STATUS_CANCELED to 6; the latest generation was 6 and all tool steps terminal. Evidence is in OCI_REVIEW/HEAD001_cancelled_reconcile.json. Re-verify the mapping against the actual installed binary if it changes; do not infer enum meanings from memory or read model reasoning payloads. A corrected task requires a new scoped packet and an explicit review of the failure cause; no automatic model retry.


## Điểm vào sau cập nhật workflow

Khi Gon bấm tiếp tục và goal/tài khoản cho chạy, đọc DMV_RESUME_PLAN.json và OCI_REVIEW/STATUS.json, rồi đối soát đúng task/process/receipt. Lấy bước hiện hành từ resume plan/STATUS. Có output đang chờ thì review trước; không gọi lại model hoặc dựng lại intake đã xong. Handoff/report lớn chỉ mở khi cần, giữ đầy đủ gate phục hồi ở trên. Các stage trong phiếu là runbook, không phải cơ chế mới tự clear wait/dispatch.

## Khôi phục khi bộ duyệt quyền hết quota

Lỗi quota của automatic approval review khác quota Gemini và khác kết luận hành động không an toàn. Nếu action chưa được thực thi thì không ghi thành cập nhật thành công, không sửa journal để giả hoàn tất và không đổi đường dẫn/công cụ nhằm vượt duyệt. Tiếp tục đọc/chuẩn bị phần được phép; ghi blocker và chỉ thử lại khi có căn cứ điều kiện đã thay đổi. Lỗi thật và evidence gốc phải được giữ.

## Checkpoint hiện hành và báo cáo gọn

DMV_RESUME_PLAN.json là nguồn duy nhất cho bước kế; STATUS/queue/current_task chỉ phản chiếu. Không dùng checkpoint lịch sử v005 hoặc phiếu cũ để chạy lại. Có native/ảnh/report thì kiểm trước. Mỗi vòng đọc receipt, handoff ngắn và ảnh; mã mới/diff vẫn duyệt trước chạy, log lớn chỉ mở khi cần. Workflow update không dispatch, không clear pause/WAIT hoặc sửa journal để giả hoàn tất. Phiếu mới chỉ đăng ký khi Gon tiếp tục và đã reconcile tiến trình thực; không AI polling/retry.
