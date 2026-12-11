# DMV Head v001 — bộ thử hình khối trung tính

Kiểm ngày **11/12/2026**. **QA tổng thể: FAIL — chưa đạt nhận diện DMV, chưa phải Head Master.**

Đầu–cổ được tách thành file riêng từ nguồn Genesis 9 đã ghim; mắt, mi, khoang miệng và phụ thuộc rig được giữ. Đây là lượt dựng và kiểm bước 1–4, chưa nghiệm thu biểu cảm, tóc hoặc nhân vật hoàn chỉnh.

| Bước | Kết quả và giới hạn |
|---|---|
| 1. Giao diện đầu–thân | Đã ghi đơn vị, trục, mapping, vòng biên và Body đối chiếu cố định trong `interface.json`. Trùng điểm ở trạng thái trung tính không thay cho nghiệm thu bề mặt hoặc chuyển động. Body đang có tư thế vẫn lệch cổ khoảng 6,3 mm. |
| 2. File Head riêng | File `.blend` mở lại được, không chứa lưới toàn thân ẩn; phụ tải được kiểm trong `fresh_reopen.json`. |
| 3. Fitting nhận diện | **FAIL**: mắt–mí và gốc sống mũi còn mang hình khối phôi; môi trên/miệng còn cứng; hàm–cằm còn nặng. Má đã mềm hơn nhưng chưa tạo đúng tổng thể DMV. |
| 4. Render và đối chiếu | Sáu góc clay Cycles 1080×1440, 64 mẫu, không tóc/texture nhận diện; có baseline cùng điều kiện, ảnh đối chiếu và kiểm độc lập. `qa_review.json` lưu kết luận chi tiết. |

- [File Head chỉnh sửa](../../../04_Working/EXP-001/DMV_HEAD_v001.blend)
- [Bảng sáu góc](DMV_HEAD_v001_six_views.png) · [Đối chiếu ảnh ưu tiên #6](DMV_HEAD_v001_source_comparison.png)
- [QA độc lập](qa_review.json) · [Giao diện cổ](interface.json) · [Kiểm lắp ghép](body_context_manifest.json)
- [Mở lại nguồn](fresh_reopen.json) · [Mở lại OBJ/GLB](export_reimport.json) · [Bảo toàn đầu vào](protected_integrity.json)

Nguồn dựng là `04_Working/EXP-001/DMV_GENESIS_BASE_RAW.blend`; thứ tự ảnh theo `02_Masters/Models/DMV/references/INDEX.md` (#6 trước, #1 sau). Body dùng bản chụp SHA-256 `36a6fabf2f0871e88c9e63a55e912ddfa78da520761f96a1dd5a0918ed69c089`. Các file nguồn, Body và references được giữ nguyên trong lượt tiếp tục; xem phạm vi kiểm hash trong báo cáo bảo toàn.

`.blend` là nguồn chỉnh sửa có driver. OBJ chỉ là lưới tĩnh. GLB giữ lưới/skin/morph đã kiểm nhập lại; không thay thế driver và điều khiển trong Blender, chưa đạt kiểm biểu cảm. Các shape key kế thừa chủ yếu là corrective cơ thể, không phải bộ biểu cảm mặt đã hoàn thiện.

Script dựng cần RAW cùng bản Body đối chiếu cố định trong `.runtime/dmv_head_v001/body_context_36a6fabf2f08.blend`; chưa phải gói dựng độc lập với Scratch. File Head bàn giao được kiểm mở riêng. Tham số và hash nằm trong `provenance.json`, hồ sơ bảy trường ở `version_record.json`.

**CẦN XÁC MINH:** camera/lật gương, giải phẫu bị tóc che và profile thiếu ảnh thật, số đo đầu tuyệt đối, tiếp xúc mắt–mí, quyền asset Amala và phạm vi sử dụng. Phần thay đổi lưới được thực hiện bằng script Blender cục bộ. Oci có dùng AI để viết/kiểm script và xem ảnh clay khi QA; không chạy ComfyUI, FaceID hoặc bộ fit neural trên dữ liệu Daz, không upload tài sản công khai.

NT-01 chưa đạt; NT-02/03 chưa kiểm; NT-04 mới có kiểm mở file, chưa có kiểm kết hợp biểu cảm và tóc. Chưa chuyển tài sản sang Approved/Master. Phần tiếp theo cần tập trung sửa hình khối nhận diện và giao diện lắp ghép trước khi hoàn thiện rig/tóc.


Ảnh [nối cổ Cycles trung tính](DMV_HEAD_v001_neck_context_cycles_3q.png) kiểm riêng bản ghép tĩnh bằng source-ID và một mặt subdivision chung. Mảng tối trong ảnh Workbench đã được tách là nhiễu bóng giả bằng lượt kiểm không bóng và ảnh Cycles; bằng chứng này không nghiệm thu ghép rig hoặc Body đang có tư thế.
