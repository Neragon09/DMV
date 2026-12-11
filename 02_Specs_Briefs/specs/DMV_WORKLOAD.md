> Cập nhật bàn giao 05/12/2026. Đích A là yêu cầu gốc của Gon, A′ được Gon cho dùng tạm để dựng. Phiên Gemini trực tiếp áp dụng [prompt bàn giao](DMV_GEMINI_DIRECT_PROMPT_v001.md). Gemini được tự kiểm và tiếp tục bản thử khi Oci vắng mặt, giữ scheduler và chờ kiểm độc lập trước duyệt cuối. Các quy tắc managed chờ Oci sau mỗi phiếu bên dưới áp dụng khi quay lại chế độ managed.

> Chuẩn tham chiếu hiện hành: [references/INDEX.md](../references/INDEX.md). Thứ tự nhận diện và vai trò ảnh lấy từ INDEX; chỉ dẫn nguồn cũ trái INDEX được thay thế. Báo cáo thử nghiệm giữ nguyên nguồn, kết quả và trạng thái QA lịch sử.

# Workflow DMV — giao đủ một lần, kiểm theo tác động

Mục tiêu giữ nguyên: DMV native chỉnh sửa/tái sử dụng được, identity theo INDEX (#6 ưu tiên 1; #1 ưu tiên 2), chuẩn v002 165 cm / 92–58–94, đứng thẳng hai tay duỗi, đồ xám, năm góc cùng model, QA và nguồn/exports. Gon duyệt cuối. Nhận một bộ phận không có nghĩa toàn model đạt.

## Điểm vào duy nhất

Khi Gon bấm tiếp tục và tài khoản cho chạy: đọc [DMV_RESUME_PLAN.json](DMV_RESUME_PLAN.json), [STATUS](OCI_REVIEW/STATUS.json), đối soát đúng task/process/receipt trong journal theo [continuity](DMV_CONTINUITY.md). Có output thì kiểm trước, có job thì theo dõi job đó. Nếu chỉ mục lệch, sửa theo evidence thực trước dispatch; không chạy lại việc đã xong. Cập nhật tài liệu không tự khởi chạy sản xuất, xóa pause hay trạng thái WAIT.

## Vai trò và tài nguyên

Gemini là bên làm duy nhất toàn bộ đầu–mặt–tóc, thân–tay–chân–móng, đồ, tích hợp, mã và xuất nguồn. Oci lập phiếu, duyệt diff/lệnh và kiểm độc lập; không sửa thuật toán sản phẩm. Worker xác định chạy mã Gemini đã duyệt/khóa SHA, không cần model bấm chạy.

Một Gemini thực thi, một Blender nặng, mặc định 4 CPU threads; admission từng job, không giữ suất cả batch. Giữ conversation theo nhóm việc; profile nhẹ mặc định, tăng model/effort có lý do cụ thể. Không gọi model để polling, xin format lại báo cáo đủ dùng hoặc tự retry khi quota/timeout. Giới hạn RAM là cơ chế hợp tác, chưa phải hard cap Windows.

| Quy định | Nguồn |
|---|---|
| Identity/profile, biên cổ 1.36–1.39m, topology/rig/world, phân module | [DMV_COLLABORATION.json](DMV_COLLABORATION.json) |
| Lệnh, model/effort và quyền theo phiên | [DMV_GEMINI_CONTROL.json](DMV_GEMINI_CONTROL.json), [hướng dẫn](DMV_GEMINI_CONTROL.md) |
| Tài nguyên | [DMV_RESOURCE_POLICY.json](DMV_RESOURCE_POLICY.json) |
| Công cụ kiểm và giới hạn thực | [DMV_QA_REUSE.json](DMV_QA_REUSE.json) |
| Hợp đồng mỗi phiếu | [DMV_TASK_TEMPLATE.md](DMV_TASK_TEMPLATE.md) |
| Checklist theo giai đoạn và bàn giao cuối | [DMV_HANDOFF_CHECKLIST.md](DMV_HANDOFF_CHECKLIST.md) |

## Một vòng làm việc

1. **Chọn một cải thiện thấy được.** Lỗi có ảnh/vùng cụ thể, tối đa ba tiêu chí A1–A3; gộp các sửa cùng nguyên nhân. Không coi mỗi patch vài dòng là kết quả thiết kế mới. Sửa kỹ thuật bắt buộc là ngoại lệ có ghi rõ, không tính gain ngoại hình.
2. **Điền đủ phiếu trước dispatch.** Nguồn/SHA, Model–Garment–Pose–Scene, quyền sửa/phần khóa, output, conversation/model/effort, timeout, A và B chạy/tái dùng. Nguồn bất biến chỉ dẫn liên kết. Không yêu cầu Gemini đọc cả kho/lịch sử hoặc binary như văn bản.
3. **Gemini nộp mã và handoff ngắn.** Oci đọc diff mới và guard trước khi ALLOW_ONE_TRIAL_BUILD. Không lấy handoff ngắn thay duyệt mã. Lệnh/SHA/quyền phải chính xác, không wildcard hay skip permissions.
4. **Một trial và kiểm A.** Native revision mới, một preview cần thiết; dùng lại before có recipe đúng. Oci mở ảnh thật với tham chiếu và kiểm receipt/input/output guards. Không cải thiện hoặc sinh lỗi: một review gộp CHANGES_REQUIRED, chưa tăng góc/chất lượng và chưa chạy bộ B nặng còn lại.
5. **A có gain mới chạy B theo tác động.** Dùng công cụ cũ được chọn sẵn, chỉ chạy phần mất hiệu lực và hồi quy có căn cứ. REUSED phải có fingerprint phụ thuộc/source, tool/recipe/hash/phạm vi; mtime, tên material hay trông giống không đủ. N/A có lý do, chưa kiểm là CXM. Không đổi metric/ngưỡng để tạo PASS.
6. **Chốt một review và bước kế.** ACCEPTED_FOR_NEXT_STAGE có phạm vi hoặc trả lỗi gộp. Cập nhật một checkpoint và sổ lỗi bằng đường dẫn; STATUS/queue/current_task chỉ phản chiếu resume plan. Hai trial cùng giả thuyết không gain thì đổi cách xử lý có căn cứ; không quét biến thể hay mặc định tăng model.
7. **Cuối cùng kiểm toàn model.** Module đạt cục bộ không miễn QA tích hợp, năm góc/cận, rig, tiếp xúc, số đo, nguồn tái dựng và OBJ/GLB. Chỉ Gon duyệt Master/Approved.

## Giảm lượng trao đổi và kiểm lặp

Mặc định Oci đọc receipt, một handoff ngắn, ảnh before–after/tham chiếu và một review. Handoff trình bày khoảng một trang: thay đổi thật, A1–A3, tệp/SHA, checks/evidence, lỗi/CXM, bước kế; log/arrays/graphs để trên đĩa. Báo cáo tương đương đã đủ thì dùng luôn, không gọi Gemini để đổi định dạng.

Chỉ mở dữ liệu sâu khi có FAIL, hash/phạm vi không khớp, cần chứng minh tái dùng hoặc duyệt mã mới. Trước mỗi kiểm hỏi: kết quả quyết định nhận, trả hay chọn cách sửa nào? Không đổi được quyết định thì không chạy. Một vòng chẩn đoán phải giải quyết một câu hỏi cụ thể. Không xây framework/validator cho mỗi revision; chỉ bổ sung khoảng trống QA thực sự và giữ tiêu chí gốc. Không chạy lại test điều phối vì sửa docs.

Bảo toàn sau lưu–mở lại, raw/evaluated Curves, hull/contour, fixed-plane/grid/local-extrema và finite-radius/centerline là các phạm vi khác nhau. Giữ report FAIL gốc và giới hạn; không đổi định nghĩa để hợp thức hóa kết quả. Số đo giải phẫu/đo băng thực chưa có căn cứ vẫn CẦN XÁC MINH.

## Ghi hiệu quả và phục hồi

Ghi calls/build/QA time/revision bị trả và gain được Oci xác nhận nếu đo được; thiếu là null/CXM. Usage phải ghi per-call hay cumulative conversation, không cộng lặp hoặc suy ra phần trăm quota Plus. Chưa có số liệu thì chưa hứa mức tiết kiệm.

Quota/quyền/timeout/mất điều phối: giữ journal, task/input/output SHA, PID+stamp, conversation, receipt và next_action; lần tiếp tục reconcile trước. Print timeout không chứng minh backend đã dừng. Không tự retry AI, không tự clear WAIT/pause. Đây là runbook cho Oci và công cụ hiện có; không phải một dịch vụ mới tự đánh thức hoặc tự duyệt chất lượng.


## Tăng tốc theo số liệu đo ngày 04/12/2026

Số liệu gốc: [DMV_SPEED_AUDIT_20261204.json](OCI_REVIEW/DMV_SPEED_AUDIT_20261204.json). 42 build trong journal: 11 nhận cục bộ, 24 trả, 6 WAIT_RECONCILE, 1 chờ review tại thời điểm lấy mẫu. Tỷ lệ nhận trong35build đã kết luận31.4%; đây không phải tỷ lệ hoàn thiện DMV hoặc tỷ lệ đạt chất lượng thị giác toàn module. Benchmark một preview giữ nguyên camera/actor/source:56.078s fullportrait so37.547s crop210×110, giảm33.0% trong lần đo, chưa phải hệ số tốc độ toàn dự án/quota.

1. **Giao theo kết quả nhìn thấy.** Một phiếu giải quyết trọn một lỗi thị giác có A1–A3 bắt buộc; chọn việc theo mức ảnh hưởng đến ảnh đích và mức chắc chắn của phương pháp. Không chia một vấn đề thành nhiều phiếu đổi vài thông số rồi cộng phần trăm tiến độ. Ưu tiên hình khối/nhận diện/phom trước vi chi tiết phản xạ.
2. **Dừng vòng sửa thiếu kết quả.** Tối đa một trial chính và một sửa có căn cứ cho cùng phương pháp. Khi cùng lỗi thị giác qua hai submission vẫn thiếu tiêu chí bắt buộc, phiếu sau phải thay đổi phương pháp/cấu trúc trên evidence cụ thể; không đặt tên mới cho shader/AO sweep. Không tăng model đơn thuần. Chưa giải được hướng khó thì lập root-cause question rõ và tiếp tục phần độc lập còn làm được; không tự dừng goal hoặc bỏ lỗi khỏi phạm vi.
3. **Mã theo delta.** Khi có script Gemini đã được duyệt phù hợp, mặc định nộp patch theo hàm/khối, baseSHA và handoff ngắn; Oci duyệt diff và guards. Chỉ viết lại fullscript khi cách dựng thực sự đổi. Không ép thay đổi lớn thành patch thông số, không tự viết thuật toán sản phẩm.
4. **Render vùng trước.** Công cụ render hiện có hỗ trợ `current_task.qa_border_pixels=[x0,y0,x1,y1]`, pixel gốc trên frame đầy đủ, gốc trên trái, có padding quanh vùng cần kiểm. Chỉ xuất QA scratch; giữ lens/frame/seed/light/sample, metadata ghi kích thước PNG thật cùng frame và border. Dùng ảnh full đã có làm before và giữ khác biệt noise/denoiser là giới hạn. Vùng fail dừng sớm; vùng có gain mới mở ảnh ngữ cảnh/góc hồi quy. Full-context và5view cuối vẫn bắt buộc, không dùng crop thay nghiệm thu toàn model.
5. **Giảm tải Oci.** Một lần đọc receipt+handoff+diff mới+ảnh cần thiết; một review gộp/trial. Chỉ mở sâu khi FAIL quyết định hành động kế. Checkpoint ghi ở chuyển stage; `DMV_RESUME_PLAN.json` là điểm vào, các chỉ mục khác là mirror. Không lặp đọc tài liệu bất biến, kiểm toàn nguồn hay gọi AI để polling. Reconcile PID/stamp/input/output trước resume vẫn bắt buộc.
6. **Đo ba phiếu tiếp theo.** Ghi cải thiện thị giác đạt đủ tiêu chí, calls, trial, thời gian Gemini/build/render và thời gian review/phục hồi; tách chờ quota/quyền/Gon. Mục tiêu vận hành thử: một vòng author–build–preview–review khoảng10–15phút khi không có chờ ngoài, không phải cam kết. Chỉ công bố tốc độ/quota tiết kiệm khi đo được. Kịch bản tăng nhận cục bộ31.4% lên60% sẽ giảm trial trung bình khoảng47.6%, nhưng chưa chứng minh có thể đạt tỷ lệ60% hoặc tương đương tốc độ hoàn thiện DMV.

Gemini duy nhất làm sản phẩm; Oci điều phối/QA; một Gemini, một Blender nặng,4threads, per-job lease. Mọi invariant/số đo/identity/Gonfinal/Master gate giữ nguyên. Không thêm framework hay batch mới cho mỗi revision.


## Điều chỉnh tốc độ: giảm vòng trả lại và thời gian điều phối

Hai vòng FACE003/004 có trung bình 24.445 phút; khoảng 74.1% nằm ngoài thời gian gọi model và build (gồm QA, phục hồi, review và khoảng chờ, chưa tách riêng thời gian Oci). Mục tiêu thử nghiệm 10–15 phút/vòng tương ứng nhanh hơn 1.63–2.44 lần nếu đạt, chưa phải tốc độ hoàn thiện dự án đã đo. Tỷ lệ nhận cục bộ 31.4% không được dùng làm tỷ lệ hoàn thiện hay dự báo quota.

- Oci chỉ đọc trạng thái hiện hành, diff cần duyệt và ảnh liên quan; mỗi kiểm tra phải trả lời một câu hỏi ảnh hưởng tới quyết định. Không mở lại toàn lịch sử/nguồn bất biến hoặc suy đoán nhiều nhánh chưa xảy ra.
- Trước build, dùng bằng chứng API/topology đã có để loại lỗi hiển nhiên. Gặp blocker chưa rõ thì một câu hỏi chẩn đoán có giới hạn; không xây lại framework. Mức 10–15 phút là chỉ tiêu, không phải lý do cắt QA hay giết job đang chạy đúng.
- Giữ một Gemini/một Blender nặng/4 threads. Có thể chuẩn bị mã cho việc độc lập trong khi QA đang chạy nếu nguồn và phạm vi không phụ thuộc kết quả; chưa được tích hợp hoặc render batch kế tiếp trước review.
- Preview vùng lỗi trước. Không có cải thiện thị giác thì trả một review gộp và dừng phần kiểm nặng còn lại của trial. Một phương pháp tối đa một trial chính và một sửa có căn cứ; ngoại lệ API phải ghi riêng.
- Mỗi chuyển stage chỉ ghi một checkpoint hiện hành; các alias source phải trỏ đúng bản đã nhận cục bộ để tránh chạy lại bản cũ. Sau ba phiếu hoàn tất mới so sánh thời gian/calls/build/rejection; số phiếu thực tế lấy từ `DMV_SPEED_AUDIT_20261204.json`, không suy từ số phiếu đã lên kế hoạch.
- Mục tiêu cuối, tiêu chí số đo và ảnh, rig/neck/topology, năm góc và quyền duyệt Gon giữ nguyên. Token và phần trăm quota tiết kiệm vẫn CẦN XÁC MINH.


## Bộ skill Blender 5.3 — áp dụng từ lần tiếp tục ngày 05/12/2026

Quy chuẩn kỹ thuật lấy trực tiếp từ [blender-garment-3d/SKILL.md](../../../.agents/skills/blender-garment-3d/SKILL.md), mục 5; bắt buộc đọc ba tài liệu `references/blender5_quality_and_rigging.md`, `references/character_clothing_hair_face_53.md`, `references/reference_fit_and_uv_workflow.md` khi bắt đầu nhóm việc tương ứng, và chỉ đọc lại khi revision đổi. Workload quy định lúc dùng và trách nhiệm; không sao chép toàn bộ công thức từ skill. Khóa source theo INDEX, v002, topology, rig/world và cổ theo hợp đồng được ưu tiên. Quy tắc chung trong skill không cho phép tự apply transform/đổi rig/topology/ẩn mặt Body của nguồn DMV đang khóa.

| Công cụ trong skill | Người dùng và thời điểm | Đầu ra / giới hạn chính |
|---|---|---|
| `audit_blender_scene.py` | Oci kiểm baseline chưa có báo cáo, sau sửa geometry/rig liên quan và trước bàn giao | JSON sàng lọc; process tách biệt, không lưu blend. `validate()` có thể sửa RAM. Contact chỉ là bounding box; BVH cần cùng hệ tọa độ. Không thay bộ đo/contact/native đang khóa. |
| `face_identity_landmark_audit.py` | Oci kiểm mặt trên ảnh có sẵn ngay lần tiếp tục kế; sau sửa mặt/UV/góc liên quan | JSON cosine + lỗi từng vùng + overlay ba khung. Điểm số/band chỉ hỗ trợ chẩn đoán, không tự PASS nhận diện hoặc số đo 3D. |
| `face_delight_and_align.py` | Gemini chuẩn bị nguồn cho phiếu face-fit/UV khi cần | Ảnh căn mắt, mask và texture dẫn xuất trong scratch; chỉ sửa roll, không tạo góc chính diện thật hoặc albedo đo được. |
| `reconstruct_3d_face_3ddfa.py` | Gemini tạo guide 3D nếu chẩn đoán baseline cho thấy cần | Neutral/expression OBJ + params; kích thước mặc định là giả định CXM. Chỉ làm guide `REF_`, không thay topology Body/Head hoặc thành model đã duyệt. |

Thứ tự tiếp tục: reconcile → ảnh và landmark baseline → phiếu phân tích nhân vật/Connection Map, kiểm khác biệt pose/lens và nguồn ưu tiên → Gemini sửa hình khối theo landmarks; chuẩn bị đầu vào/guide nếu cần → fit UV → preview vùng → QA theo tác động → cân look khi hình khối/UV đã đạt. Giữ đầy đủ kiểm cuối năm góc, rig/material/scripts/OBJ/GLB và Gon duyệt. Không chạy cả bốn script ở mỗi vòng, không dựng lại ảnh đã có và không gọi AI để chạy kiểm/polling.

Recipe bước đầu: [DMV_FACE_BASELINE_AUDIT_20261205.json](OCI_REVIEW/DMV_FACE_BASELINE_AUDIT_20261205.json). Chỉ thực thi khi Gon tiếp tục và sau reconcile/quyền/tài nguyên; bản cập nhật này không dispatch. Công cụ/chính xác SHA, phạm vi và giới hạn ở [DMV_QA_REUSE.json](DMV_QA_REUSE.json). Kiểm tra dependency/model cục bộ trước khi dùng, không tự tải/cài, không MCP. Gemini thực hiện mọi thay đổi sản phẩm; Oci chỉ giao và kiểm. Mọi output nháp vào `.runtime/`, không sửa `01_Raw/`, `02_Masters/`, `P<N>_<Project>/03_Working/`. Thời gian và quota thực tế của công cụ mới chưa được đo ở lần cập nhật này.
