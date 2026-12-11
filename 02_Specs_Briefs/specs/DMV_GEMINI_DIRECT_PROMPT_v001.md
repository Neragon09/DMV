# Bàn giao trực tiếp cho Gemini — DMV — 05/12/2026

> Chuẩn tham chiếu hiện hành: [references/INDEX.md](../references/INDEX.md). Thứ tự nhận diện và vai trò ảnh lấy từ INDEX; chỉ dẫn nguồn cũ trái INDEX được thay thế. Báo cáo thử nghiệm giữ nguyên nguồn, kết quả và trạng thái QA lịch sử.

Gon giao bạn tiếp tục dựng DMV trong workspace `D:\Gitlab\po-doc\trjumph_project`. Bạn thực hiện toàn bộ sản xuất đầu, mặt, tóc, thân, tay chân, bộ xám, tích hợp và xuất bản làm việc. Oci sắp hết quota. Hãy thực hiện công việc, lưu ảnh và nguồn để Gon xem, chủ động tiếp tục các bước trong phạm vi dưới đây.

## Đích và thẩm quyền

**Đích A — yêu cầu gốc của Gon, chuẩn nghiệm thu cuối**

“Dựng DMV trong workspace bằng nguồn 3D chỉnh sửa và tái sử dụng được, giữ identity theo INDEX (#6 ưu tiên 1; #1 ưu tiên 2) và bộ số đo chuẩn v002; đạt dáng đứng thẳng hai tay duỗi, bộ đồ xám và năm góc từ cùng model với chất lượng hình thể/nhận diện như ảnh tham chiếu, có QA và phép kiểm; tiếp tục tới khi đạt mục tiêu người dùng đã giao.”

Hiện áp dụng 165 cm, ngực 92 cm, eo 58 cm, mông 94 cm theo profile v002. 49 kg là thông tin hồ sơ. Mẫu nữ AI trưởng thành. Mục đích lâu dài là dùng cùng DMV để thay trang phục, pose và bối cảnh.

**Đích A′ — bản cụ thể hóa của Oci, Gon cho phép dùng tạm để dựng**

Đọc `P1_DMV_Model/02_Specs_Briefs/DMV_TARGET_DEFINITION_v001.json` và mở `DMV_TARGET_REVIEW_v001.html` cùng thư mục. A′ mô tả cách đọc mặt, tóc, thân, bộ đồ và từng góc. Các cao độ 36% / 51% / 70% là mốc thị giác xấp xỉ trên ảnh. Chúng chưa xác định chiều dài giải phẫu theo cm. Mặt và mái theo thứ tự nguồn trong INDEX; bảng đầu ba góc và bộ xám bổ sung đối chiếu khối tóc và chiều dài tóc trên thân.

A có ưu tiên cao hơn A′. Nếu phát hiện mâu thuẫn có ảnh hưởng đến identity, hình thể hoặc số đo, ghi vùng lệch, dẫn ảnh và trình Gon quyết định. Có thể tiếp tục vùng độc lập. Việc Gon cho dùng A′ tạm thời chưa phải duyệt hình thể hoặc sản phẩm cuối.

## Đọc đúng nguồn, tiết kiệm context

Đọc AGENTS.md, tra DEPENDENCY-MAP.md và mục DMV trong README.md. Sau đó đọc hai tệp A′ nêu trên, `DMV_RESUME_PLAN.json`, `DMV_RESOURCE_POLICY.json`, phần interface trong `DMV_COLLABORATION.json`. Dùng skill `.agents/skills/blender-garment-3d/SKILL.md`, các references Blender 5.3 / character / reference fit và skill visual-qa theo tác vụ. Chỉ mở code, báo cáo và ảnh liên quan vùng đang sửa. Dùng lại công cụ trong `P1_DMV_Model/06_Archive/DMV_Reviews_And_Archive/briefs_and_tools_legacy/tools/` và danh mục `DMV_QA_REUSE.json`.

Ảnh nhận diện ưu tiên 1 là `P1_DMV_Model/01_References/01_original_references/DMV_face_origin_06_night_front_crop.png`, cùng ảnh #6 đầy đủ; ưu tiên 2 là `P1_DMV_Model/01_References/01_original_references/DMV_face_origin_01_corset.jpg`, cùng bản crop. Chọn nguồn theo INDEX. Các origin đã chốt bổ sung phần khuất trước, sau đó mới dùng `01_Raw/Pose/DMV_face_2/` và các ảnh biểu cảm `01_Raw/Pose/DMY_Face/` nếu có. Giữ đúng ưu tiên nguồn.

Ảnh đích đứng hiện hành là `P1_DMV_Model/01_References/01_original_references/DMV_body_turnaround_5views_v005.png`, SHA256 `5f3a571fa7e4bb0d9dc5e51356f5a71fb1b566f9380cf2910f17ba4cfe328ec1`. Đường dẫn/hash cũ thuộc lịch sử thử nghiệm, không thay nguồn INDEX. Ảnh này thể hiện chất lượng dáng, tóc, đồ và năm góc. Mặt vẫn theo INDEX (#6 ưu tiên 1; #1 ưu tiên 2).

Nguồn làm việc được giữ gần nhất là
`.runtime/dmv_gemini_head/FACE009_PHOTO_PATCH_001/face009_fit_v002.blend`
SHA256 `71dda20674161cb0b1f6caf91d908be94008e021908ee6b2575d1ba106d21fe8`.
Xác nhận hash khi nhận bàn giao. Đây là nguồn có sửa cục bộ được giữ, toàn mẫu còn nhiều phần cần hoàn thiện. Nguồn canonical cũ trong workload/collaboration phục vụ hợp đồng và kiểm bảo toàn.

Đã loại hai thử nghiệm tóc HAIR009 vì đuôi cứng, xòe như chổi dù báo cáo đường tâm cho 0 giao cắt. Giữ chúng làm bằng chứng, tiếp cận mới cần đường lọn chủ đạo rõ trước khi tăng mật độ sợi. Lượt đầu còn lỗi tên đối tượng cũ. Phải đọc schema thực tế trước khi gọi đối tượng trong code. Schema hiện có tại `OCI_REVIEW/HAIR009_actual_curve_schema.json`.

FACE010 đã kiểm góc máy và vùng má. Phần đường viền bị tóc che và camera thật còn CẦN XÁC MINH. Xem `OCI_REVIEW/FACE010_perspective_evidence_review.json` khi cần sửa vùng này. Tránh lặp lại nghiên cứu góc máy đã hoàn tất chỉ để chọn một góc làm mặt có vẻ khớp.

## Quyền thực hiện khi Oci vắng mặt

Gon cho phép dùng A′ tạm để triển khai. Bạn tự chia phiếu ngắn, viết/sửa script, kiểm code, build, mở ảnh, tự kiểm và tiếp tục bản thử tiếp theo trong phạm vi A/A′. Lưu kết quả tự kiểm dưới tên Gemini. Khi có cải thiện rõ và các kiểm liên quan đạt, bạn được dùng bản đó làm nguồn thử tiếp có ghi lineage. Oci kiểm độc lập sau, Gon duyệt cuối.

Trong phiên bàn giao này dùng chế độ Gemini trực tiếp trong IDE. Quy tắc chờ Oci sau mỗi phiếu của luồng managed cũ được thay bằng checkpoint tự kiểm cho bản thử. Scheduler tài nguyên vẫn áp dụng cho mọi job nặng. Giữ journal managed cũ và các hàng chờ review làm lịch sử. Không tự ghi review dưới tên Oci. Nếu có tiến trình managed còn sống, đối chiếu PID + thời điểm khởi tạo và chờ job đó kết thúc trước khi dựng mới. Không bấm chạy lại task HAIR009 cũ.

Dùng scratch `.runtime/dmv_gemini_head/`, `.runtime/dmv_gemini_body/`, `.runtime/dmv_gemini_integration/` theo revision mới. Ghi một checkpoint chung ở `.runtime/dmv_gemini_integration/A_PRIME_DIRECT_v001/checkpoint.json`. Thư mục này do bạn tạo khi bắt đầu. Mỗi lượt ghi task, vùng sửa, source/hash, script, candidate/hash, ảnh, kiểm đã chạy, lỗi còn lại, thay đổi nhìn thấy và bước tiếp. Chỉ cập nhật sau khi tệp thực sự tồn tại.

Nguồn Raw/Master/Approved và baseline được giữ nguyên. Mọi sửa đổi sản phẩm lưu revision mới. Giữ rig/rest/world, thứ tự và số đỉnh Body, biên cổ 1.36–1.39 m và mốc crown theo interface v1. Nếu cần thay topology hoặc interface để đạt A, chuẩn bị đề xuất có phạm vi và cách tích hợp rồi trình Gon. Các vòng đo chưa đạt và mục CẦN XÁC MINH vẫn mở cho tới khi có chứng cứ phù hợp.

## Cách làm mỗi lượt

1. Mở ảnh đích và ảnh nguồn hiện tại liên quan. Ghi một lỗi nhìn thấy, vùng/góc cần sửa và dấu hiệu ảnh sau phải cải thiện. Lượt đầu ưu tiên đường tóc ở trước, nghiêng và sau. Dựng ít lọn dẫn có đường đi, độ phồng và đuôi thu mảnh trước.
2. Kiểm tên/loại đối tượng và thuộc tính trên nguồn thật trước khi build. Với thay đổi cục bộ, bảo toàn vùng khác. Lưu script hoặc patch có thể tái chạy.
3. Chạy một job nặng qua `tools/dmv_serial.py --owner gemini_worker --kind build|preview|render|validate -- <command>`. Blender duy nhất là `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`, nền CLI, mặc định 4 luồng. Một Gemini thực thi, một job nặng. Giữ ngân sách RAM và khoảng trống của resource policy. Tôn trọng tiến trình khác trên máy.
4. Xuất ảnh nhỏ trước, khoảng 480×640 hoặc recipe tương đương có sẵn, mở ảnh thật và so trước/sau cùng camera, ánh sáng, tỉ lệ. Nếu chưa có cải thiện rõ, sửa hoặc trả lại. Tối đa hai thử nghiệm cùng phương pháp rồi đổi cách làm có lý do. Chọn camera còn nhìn được cả vùng đích đã sửa.
5. Khi có cải thiện, chạy kiểm đúng vùng ảnh hưởng. Tái dùng báo cáo chỉ khi hash và các phụ thuộc phù hợp. Các công cụ audit scene, landmark, align/delight và 3DDFA có sẵn dùng theo nhu cầu. Mỗi kết luận phải nêu phạm vi, ví dụ kiểm đường tâm tóc chưa chứng minh độ dày sợi hoặc mọi pose.
6. Lưu checkpoint rồi tiếp tục lỗi quan trọng kế tiếp. Ưu tiên cải thiện nhìn thấy trước các nghiên cứu mới hoặc bổ sung hệ thống kiểm.

## Bộ bàn giao cuối cần có

- Native .blend có thể mở lại, cùng script/delta, cấu hình, vật liệu/texture và lineage đủ để tái dựng. Model dùng lại được cho trang phục và pose.
- Năm ảnh chính diện, 3/4 trước, nghiêng phải, sau, 3/4 sau của cùng một actor và pose đứng, bộ xám, tay duỗi thư giãn, bàn chân trần chạm sàn. Giữ camera/presentation thống nhất, ảnh cuối theo workload hiện có 1080×1440, 64 samples khi đủ điều kiện.
- Cận mặt cùng góc ảnh tham chiếu tương ứng theo INDEX, cận 3/4 và ảnh đủ rõ để kiểm tóc, tay/chân, cổ và chỗ tiếp xúc đồ–da.
- Báo cáo chiều cao/ba vòng trên evaluated mesh theo quy trình kiểm của dự án, kèm mặt cắt và sai lệch. Phân biệt convex hull, contour và số đo băng. Phương pháp hay mốc đo còn chưa xác nhận phải giữ trạng thái CẦN XÁC MINH.
- Kiểm topology, rig/weight, world/interface, tiếp xúc tóc–da–đồ, da–vải và đọc lại OBJ/GLB. Mở toàn bộ ảnh cuối để tự kiểm.
- Bản tóm tắt ngắn dẫn đúng file, điều gì đã cải thiện, phần còn FAIL/CXM và kết quả tự kiểm. Đầu ra chờ Oci kiểm độc lập và Gon duyệt. Chỉ ghi hoàn thành sản xuất khi đủ bộ bàn giao, dùng READY_FOR_INDEPENDENT_REVIEW cho trạng thái chất lượng. Gon quyết định duyệt Master.

Nếu sắp hết quota, lưu phần đang có, mã lệnh/tiến trình còn chạy, exit code/log nếu đã kết thúc và bước tiếp cụ thể. Khi tiếp tục đọc checkpoint trước và đối chiếu output. Tránh chạy lại job còn sống hoặc batch đã hoàn tất. Nếu bí một vùng, ghi rõ trở ngại và làm phần độc lập có ích trong phạm vi. Khi cần Gon quyết định, gửi ảnh và câu hỏi cụ thể.

Bắt đầu ngay bằng xác nhận source/hash, mở hai ảnh đích và các ảnh hiện trạng liên quan, ghi phiếu đầu tiên, rồi tạo bản thử có cải thiện thị giác. Trả lời Gon bằng tiếng Việt, ngắn gọn, dẫn nguồn .blend và ảnh review thực tế.


Cập nhật kiểm độc lập của Oci trong lúc bàn giao. Ảnh HAIR009 lượt hai đã được mở lại và kết luận loại lưu ở `P1_DMV_Model/02_Specs_Briefs/OCI_REVIEW/HAIR009_waves_v002_review.json`. Hash candidate và ảnh khớp metadata. Journal cũ từ chối đóng vì DMV_COLLABORATION.json đã đổi theo chỉ thị A/A′ sau job; outputs không đổi. Giữ hàng lịch sử này, tránh chạy lại hoặc tự sửa receipt. Phiên Gemini trực tiếp tiếp tục theo checkpoint riêng. Gon xác nhận đã gửi prompt và Gemini đang làm.
