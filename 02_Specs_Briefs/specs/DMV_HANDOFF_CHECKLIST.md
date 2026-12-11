# Checklist bàn giao DMV

> Chuẩn tham chiếu hiện hành: [references/INDEX.md](../references/INDEX.md). Thứ tự nhận diện và vai trò ảnh lấy từ INDEX; chỉ dẫn nguồn cũ trái INDEX được thay thế. Báo cáo thử nghiệm giữ nguyên nguồn, kết quả và trạng thái QA lịch sử.

Dùng với [phiếu giao việc](DMV_TASK_TEMPLATE.md). Chỉ đánh dấu khi có evidence thực. Chưa chạy = CXM; FAIL giữ bản gốc. Gemini nộp READY_FOR_REVIEW, Oci ghi review độc lập, Gon duyệt cuối.

## Trước khi giao

- [ ] Gon cho tiếp tục, tài khoản cho chạy; reconcile task/receipt/process/PID-stamp, không bỏ pause/WAIT hay kết quả chờ review.
- [ ] Chọn công cụ Blender 5.3 theo `policy.blender_53_skill_upgrade`/DMV_QA_REUSE.json; baseline landmark và Connection Map khi làm face-fit; ghi reuse/N/A, không chạy cả bốn tool mỗi trial.
- [ ] Đủ sáu dòng phiếu: một lỗi có ảnh, tối đa ba A1–A3, nguồn/SHA, quyền đổi/khóa, output mới, lệnh/model/effort/conversation, kiểm A/B và phục hồi.
- [ ] Tái dùng nguồn/code/conversation/công cụ; model chỉ đọc phần cần thiết, không binary như text hoặc nguyên lịch sử.
- [ ] Một Gemini, một job Blender nặng, 4 threads mặc định, admission từng job.

## Nhận mã và build

- [ ] Script/patch/input SHA đúng; không denied action, sửa input hoặc output đè nguồn.
- [ ] Oci duyệt diff mới: cú pháp, đơn vị/transform, phạm vi ghi, guard, tài nguyên và API liên quan. Handoff ngắn không thay kiểm mã.
- [ ] Khóa command/SHA trước ALLOW_ONE_TRIAL_BUILD; worker chạy mã đã duyệt, không gọi AI để bấm chạy.
- [ ] Code-only chưa được kết luận ảnh, số đo hay native đạt.

## Kiểm A — quyết định có kiểm sâu hay không

- [ ] Receipt/output/native SHA/guard cơ bản hợp lệ.
- [ ] Oci mở ảnh thật before–after và tham chiếu; camera/recipe/framing đối chiếu đúng, không đổi ánh sáng để tạo cải thiện giả.
- [ ] A1–A3 có gain cụ thể và không lỗi mới/đổi identity/phạm vi. Phân biệt gain mới, giữ gain cũ và sửa kỹ thuật.
- [ ] A không đạt: một review gộp CHANGES_REQUIRED, ghi vùng/ảnh/lỗi; chưa tăng góc/chất lượng hoặc chạy phần B nặng còn lại.

## Kiểm B — chỉ phần bị tác động và hồi quy cần thiết

| Thay đổi | Kiểm độc lập cần chọn | Tái dùng chỉ khi |
|---|---|---|
| Mesh/Body/head | Evaluated geometry, topology/order, vùng khóa, rig/rest/world, chiều cao/phần giải phẫu liên quan | Fingerprint và mọi phụ thuộc liên quan giữ nguyên |
| Kích thước/tỷ lệ | Protocol/metric/cao độ khóa, hull và contour riêng; report gốc không bị thay verdict | Hình học đo và tool/protocol/hash không đổi; chưa suy ra đo băng thực |
| Tóc Curves | Raw/evaluated, root/tip/radius/frame/binding và tiếp xúc trong phạm vi | Mesh-only hoặc raw không thay được evaluated/finite-radius |
| Vải sát da | Actual solidified topology, da–vải và tự xuyên theo predicate gốc | Các miền/dependencies được chứng minh không đổi; vài điểm mẫu không đủ |
| Shader/UV/texture | Graph/ảnh/byte/colorspace/binding sau lưu–mở lại, hành vi render liên quan | Graph/image/coordinates và phụ thuộc thật giữ nguyên, không chỉ tên |
| Camera/QA | Actor hash và recipe/khung | Không sửa actor để tạo so sánh dễ đạt |

- [ ] Chọn ID trong DMV_QA_REUSE.json; ghi phạm vi, giới hạn và nguồn thật. Công cụ hardcoded không chạy nhầm revision.
- [ ] REUSED dẫn report + source/phụ thuộc + tool/recipe hash; không dùng mtime. Kiểm thiếu ghi CXM; khoảng trống thật mới bổ sung công cụ.
- [ ] Cosine/landmark là hỗ trợ; guide 3DDFA scale giả định ghi CXM; contact bounding box/BVH local của generic audit không thay world-space surface/rig/native checks. Mọi thay đổi sản phẩm do Gemini.
- [ ] FAIL giữ report gốc; chỉ chạy lại kiểm mất hiệu lực. Không đổi ngưỡng/cao độ/metric để PASS, không lấy pre-Solidify thay kiểm cuối.
- [ ] Đủ A/B mới ACCEPTED_FOR_NEXT_STAGE có phạm vi; toàn model chưa đạt vẫn giữ lỗi mở.

## Handoff và checkpoint — đủ để quyết định một lượt

- [ ] Một báo cáo ngắn: thay đổi thực, A1–A3, artifact/SHA, ảnh, checks/evidence, lỗi/CXM, bước kế. Log/arrays lớn chỉ dẫn đường dẫn.
- [ ] Tách Gemini tự kiểm, Oci kiểm độc lập và REUSED; không tự COMPLETE/PASS chất lượng bằng lời báo cáo.
- [ ] Calls/time nếu đo được; usage per-call hay cumulative rõ; chưa đo = null, không suy ra %quota Plus.
- [ ] Review Oci nêu ảnh đã mở, verdict/phạm vi, lỗi còn mở và một bước kế; không chép nguyên báo cáo vào nhiều chỉ mục.
- [ ] Resume plan, STATUS, queue, current_task cùng bước; tệp đã có không còn ghi pending render/not_launched.
- [ ] Gián đoạn giữ task/input/output SHA, PID-stamp, conversation, receipt và journal. Không retry AI tự động; timeout chưa chứng minh backend dừng.

## Bàn giao cuối cho Gon — giữ nguyên đầy đủ

- [ ] Identity theo INDEX (#6 ưu tiên 1; #1 ưu tiên 2), v002 165/92–58–94; đứng thẳng hai tay duỗi, hình thể và đồ xám như tham chiếu, da/mắt/tóc tự nhiên.
- [ ] Front, front 3/4, right, back, rear 3/4 cùng một model; 1080×1440/64 samples và cận cần thiết; Oci mở đủ.
- [ ] Tích hợp đúng baseline/delta, head/body tách module; cổ/topology/rig/world/vùng chung kiểm mới, không thay scene toàn bộ để ghi đè lane khác.
- [ ] Số đo từ mesh thật theo protocol khóa; hull/contour/fixed-plane/grid/local diagnostic và các kết quả FAIL/CXM tách rõ; không tự xác nhận đo băng thực/size chưa đủ dữ kiện.
- [ ] Giải phẫu tay/chân/ngón/móng, mặt sau, chất liệu và tiếp xúc tóc–da–vải đủ phạm vi; không che lỗi bằng ảnh sinh 2D.
- [ ] Blend mở/chỉnh được, rig/material/texture đủ; scripts/tham số/input dựng lại, dependency và SHA manifest, báo cáo QA.
- [ ] OBJ/GLB từ đúng model, mở lại kiểm mesh/material/texture/kích thước; có file chưa đủ đạt.
- [ ] Lưu hồ sơ nguồn/review; chỉ Gon duyệt Master/Approved. Tiết kiệm không giảm các tiêu chí cuối.
