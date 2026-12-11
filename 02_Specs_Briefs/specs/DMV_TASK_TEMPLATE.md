# Phiếu giao việc DMV

Một work item = một cải thiện nhìn thấy được. Gemini làm sản phẩm, Oci điều phối/kiểm, Gon duyệt cuối. Điền đủ sáu dòng trước dispatch; nguồn bất biến dẫn contract, không chép lại cả kho. Phiếu hiện hành lấy từ DMV_RESUME_PLAN.json.

| Dòng | Nội dung bắt buộc |
|---|---|
| 1. Vấn đề | Work item / task ID / stage; defect ID; vùng/góc; ảnh đã mở; nguyên nhân có bằng chứng hoặc giả thuyết CXM; đúng một câu hỏi thiết kế. |
| 2. Kết quả ảnh | Tối đa ba A1–A3 cụ thể, before và tham chiếu/SHA; recipe/camera/framing/seed/resolution/samples; điều kiện trả ngay nếu không gain hoặc lỗi mới. |
| 3. Nguồn và khóa | Model–Garment–Pose–Scene; input manifest đường dẫn/SHA/vai trò; native không phải Master; được sửa object/property/vùng nào, phần giữ nguyên; dẫn cổ/topology/rig/world/identity/profile. Đơn vị/transform/ngưỡng rõ; không đổi protocol đo. |
| 4. Thực hiện | Revision mới khác input; script/patch/output; quyền đọc/ghi/lệnh chính xác; conversation/model/effort/lý do tăng; timeout/scheduler từng job. Phân biệt file model cần đọc với binary worker dùng. Không tự batch/quét biến thể hoặc tự retry. |
| 5. Bàn giao và kiểm | Handoff ngắn + artifact/SHA; preview tối thiểu; B chạy mới bằng tool ID/phạm vi; B tái dùng bằng report/phụ thuộc/tool/recipe/hash. Công cụ hardcoded phải chỉ rõ việc tham số hóa cần thiết, không chạy nhầm nguồn. N/A có lý do, thiếu bằng chứng là CXM. |
| 6. Chốt và phục hồi | Một review gộp nhận/trả có phạm vi; lỗi mở; next_action; journal/receipt/PID-stamp/conversation để phục hồi. Hai lần cùng giả thuyết không gain thì đổi cách có căn cứ. Không tự COMPLETE/Master/Approved. |

## Đầu ra theo giai đoạn

| Giai đoạn | Tệp phải có | Giới hạn kết luận |
|---|---|---|
| AUTHOR_CODE | Mã/patch + handoff, input SHA, lệnh/tham số/rủi ro | Chưa có ảnh/native; chưa nghiệm thu chất lượng. Oci duyệt mã mới/diff trước chạy. |
| BUILD_PREVIEW | Native mới + mã/tham số + report/output SHA + một preview; Oci có thể render | Chưa tự tăng góc/chất lượng/exports. |
| COMPONENT_HANDOFF | A có gain Oci đã mở, B theo tác động, bằng chứng tái dùng, CXM/lỗi mở | Chỉ nhận phạm vi ghi trong review. |
| FINAL_DELIVERY | Toàn bộ checklist nguồn/exports/QA/năm góc/cận | Gon duyệt cuối; technical PASS chưa đủ. |

Sửa kỹ thuật bắt buộc có thể không tạo gain mới: phải ghi ngoại lệ và không tính vào cải thiện thiết kế. Không bắt làm render mới nếu chứng minh phụ thuộc ảnh không đổi. Không lấy tiết kiệm làm lý do bỏ guard, kiểm mã mới, tiếp xúc hay số đo bắt buộc.

Dùng [packet mẫu](templates/DMV_TASK_PACKET.template.json) và [handoff mẫu](templates/DMV_HANDOFF.template.json), hoặc output tương đương đã đủ. Stage là metadata runbook, không phải flag CLI mới. Packet/input đã đăng ký bất biến; khi input/prompt đổi dùng revision mới. Không gọi model để định dạng lại output hợp lệ.

Phiếu và recipe bước tiếp lấy từ [DMV_RESUME_PLAN.json](DMV_RESUME_PLAN.json); không dùng phiếu lịch sử làm lệnh hiện hành. Checklist thực hiện: [DMV_HANDOFF_CHECKLIST.md](DMV_HANDOFF_CHECKLIST.md). Các mẫu không tự chạy hay tự kiểm đủ nội dung.


## Chọn skill Blender 5.3 cho phiếu mới

Dẫn `policy.blender_53_skill_upgrade` trong DMV_WORKLOAD.json và các ID mới trong DMV_QA_REUSE.json. Phiếu face-fit/UV phải có phân tích nhân vật, landmark và Connection Map; phân biệt ảnh gốc/ảnh căn roll/texture dẫn xuất/guide 3DDFA, source/output SHA và giả định CXM. Ghi công cụ nào chạy mới, công cụ nào tái dùng hoặc N/A có lý do. Gemini làm mọi đầu vào và thay đổi sản phẩm; Oci dùng scene/identity audit độc lập. Điểm cosine, guide giả định và bounding-box contact không thay nghiệm thu hình ảnh, số đo hay tiếp xúc thực. Không tự áp công thức chung để đổi topology/rig/world/neck đang khóa.
