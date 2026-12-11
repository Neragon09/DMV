# DMV — trạng thái hiện tại

> Chuẩn tham chiếu hiện hành: [references/INDEX.md](../references/INDEX.md). Thứ tự nhận diện và vai trò ảnh lấy từ INDEX; chỉ dẫn nguồn cũ trái INDEX được thay thế. Báo cáo thử nghiệm giữ nguyên nguồn, kết quả và trạng thái QA lịch sử.

Cập nhật 28/11/2026. Mục tiêu vẫn đang thực hiện, ngoại hình **CHƯA ĐẠT**. Đây là trạng thái mới nhất; các mốc cũ đã lưu trong `.runtime/facefit/research_v528/DMV_NATIVE_STATUS_before_WIP016.md`.

## Bản có thể review

- [WIP v016 — năm góc](../../P1_DMV_Model/04_Reviews/DMV_NATIVE_PROGRESS_v016/five_views.png) và [nguồn Blender chỉnh sửa được](../../P1_DMV_Model/04_Reviews/DMV_NATIVE_PROGRESS_v016/DMV_NATIVE_PROGRESS_v016.blend).
- Nguồn512 SHA `F5F23D6C0D360D66C5F37E3FE0D2079F01C6D2206B653908B4D45812B4172EBE`. Năm góc từ cùng model/camera/studio, Cycles48samples. Ba góc đầu từ515; hai góc sau được tiếp tục bằng522 sau khi tiến trình cũ đã dừng, có hash ảnh và hồ sơ tiếp tục render.
- Kiểm độc lập trên mesh:165cm, vòng ngực/eo/mông92–58–94 theo protocol convex-hull. Body kín,0strict crossing; áo0xuyên da/0giao cắt; ba thành phần mắtPASS. Rig53xương,18image datablocks đóng gói, không linkedlibrary ngoài.49kg là metadata; không suy cân nặng từ mesh.
- So v015: đầu/mắt thu5% theo đề xuất tỷ lệ chưa duyệt; tóc476 đã gắn lại. Da thân cân bằng hơn, chuyển tông cổ490 mềm hơn trong lượt kiểm riêng, áo xám0,0855 gần tông mục tiêu hơn. Giữ body381/áo396. QA độc lập đã mở đủ5góc và cho đóng WIP016; không phê duyệt Master hoặc toàn bộ ngoại hình.

## Chưa đạt

- Tóc còn hàng/gờ ở crown, đai ngang sau đầu, dải cứng và web. Mặt/mắt, da, tay/chân cònCGI. Phom ngực nhọn, vải chưa tự nhiên. Gáy bị tóc che không chứng minh đã sửa xong.
- Chưa có GLB/OBJ cuối, HD cuối, kiểm toàn bộ ống sợi tóc hoặc chứng nhận mọi pose. Identity theo INDEX (#6 ưu tiên 1; #1 ưu tiên 2); v005 chỉ là tham chiếu chất lượng/đứng/đồ xám. Bộ số đo chuẩn vẫn profilev002, không dùng số105–62–95 cũ.

## Các nhánh vừa kiểm

- Áo499 và520 đều qua kiểm hình học nhưng bị QA loại do gờ/biên chấm và phom phồng cứng.516 còn1self-crossing nên không render. Không đưa các nhánh này vào WIP016.
- Tóc495/511 bị loại vì mất độ đọc sợi, crown thành khối mũ, đai ngang/web còn.519 có hướng mái chéo và độ dài tốt hơn, nhưng rễ rời đầu.525 bám đầu hơn nhưng gom thành hai đuôi, gãy ở vai và rối tại cửa thoát; QA chưa cho sinh sợi dày.
- Body547 giữ làm nhánh có số đo/lưới đạt, chưa ghép vào model chính. Áo646/652 qua geometry nhưng root+QA loại vì mảng cúp đúc và đườngU cứng.649 đẩy rộng hơn bị xuyên da;656 sửa tiếp xúc da thành PASS nhưng còn8strictself,659 làm mượt cục bộ vẫn8strictself. Ảnh chẩn đoán mặt giữa666 vẫn thấy phom cúp; không dùng các nhánh này để xuất bản. Bước kế là dựng lưới áo mới từ phom có kiểm soát, vẫn kiểm độ dày và da–vải đầy đủ.
- Tóc653/654 dùng Curves nội suy theo UV/da đầu, khoảng23.690/52.841 sợi. Root+QA thấy flow dài và đuôi rõ hơn baseline584, nhưng cap/mái vẫn mảng liền, ngôi sáng rộng; chưa chọn. Shader655 bị loại vì bạc/xám.650 tăng phồng thành dạng mũ cũng không chọn.
-663 chia ba miền mái/lọn trái/phía sau, khoảng52.911 sợi; phép quay rig45° giữ nguyên hình học cục bộ. Tuy nhiên hai ảnh có đoạn tóc hình thang/chữ nhật ở thái dương trái. Chưa chọn, cần tìm đúng node gây lỗi trước khi render tiếp.
- Kiểm danh sách object xác nhận source512 chưa có mi306.658 gắn lại188 sợi mi theo affine.95 của đầu469;660 tìm thấy tiếp xúc ở phần sợi tự do, không phải chân.662 chỉ uốn bảy sợi tối đa0,15mm, giữ chân mi. Audit tam giác thực:0 giao cắt với Body/Head/nhãn cầu/hai giác mạc; mesh kín. Root+QA xem hai cặp và zoom: gain nhỏ, chưa thấy hồi quy rõ; cho giữ module để ghép sau, chưa công nhận toàn mặt/likeness đạt.
-664 xác nhận vùng mặt không có mặt phẳng shading, customnormals hay sharpedges;665 bỏ texture vẫn thấy gợn cằm. Cần sửa hình học cằm, giữ nguyên mắt/mũi/miệng và UV. Màu clay của665 chỉ để chẩn đoán.
- WIP016/source512 giữ nguyên; chưa có Master/Approved mới. Chứng cứ mới: `.runtime/facefit/research_v667/decisions.json`. Origin(1), profilev002, protectedv006 và nguồn512 vừa đối chiếu SHA-256, không đổi.

## Kết quả kiểm mới nhất

- Giữ module673 sửa giữa cằm và690 sửa hàm bên/phần trên gáy.690 qua kiểm hình học165/92–58–94,0giao cắt da–áo,0mi–đầu/mắt; root+QA xem sáu cặp, xác nhận gain nhỏ và giữ nét mặt. Gáy thấp, dải ngang thấp và gợn cổ bên vẫn chưa hết.
-684 bake màu sang cổ,695 cân màu thân trên cổ không xóa được đường răng cưa.693 tách kênh xác nhận đường có trongBaseColor.702 thấy813đỉnh SDK tại chỗ ghép nhận trọng số0 sauBoolean; thêm trọng số cho cutter không đổi kết quả. Trên đầu trướcBoolean, vùng cổ vốn có trọng số1;703 tính lại từ evaluatedrest không phải cách sửa riêng đường ghép.
-705 bake lớp pha cổ703 sangUV, giữ hình học, UVtọa độ và ảnh nguồn không đổi. Hai ảnh front/3q đã hết đường răng cưa rõ; root+QA cho giữ module705. Chưa xác nhận mọi góc cổ, không coi gáy hoặc likeness toàn mặt đạt.705 chứa gain690 nhưng chưa ghépbody547/áo mới/tóc mới vào bản chính.
- Phom thân trên áo mới có gain đượcQA xác nhận ở683.686 thêm volume quần từ mặt cắt chân/hông thực: da–vảiPASS, còn52strictself.689 giữ trực tiếp lướiVoxel, bỏQuadriFlow/Subdiv: còn2strictself ở mép tay, đáy quần hết lỗi giao cắt đã thấy; da–vảiPASS. Các thử làm phẳng/cắt thêm/đổi thuật toán độ dày không đạt, không xuất bản.
-708 chỉ fair107đỉnh phía trong gần hai lỗi gấu tay, giữ nguyên mép: còn1strictself0,127mm, chưa đạt.709 đang kiểm nhánh tay dài thêm khoảng13mm và cổ tròn thấp; chỉ loại hai mảnh tam giác rời từ704, giữ đúng năm cửa mở. Chưa có kết luận cuối của709.
- Tóc672 vẫn là nền nghiên cứu tốt hơn663 về loại artifact; cap/sợi thưa cònFAIL.677 bịQA loại do gờ/bướu đỉnh đầu. Không có bước sinh ảnhAI ngoài workspace.
- WIP016/source512 giữ nguyên, không có Master/Approved mới. SHA origin(1), profilev002, protectedv006 và512 vừa kiểm lại. Chứng cứ mới: `.runtime/facefit/research_v707/decisions.json`; ảnh tạm và nguồn nghiên cứu vẫn trong Scratch.

## Bảo toàn và chứng cứ

## Tiếp tục sau mốc707 — 28/11/2026

- QA độc lập loại toàn bộ áo709 vì các bậc ngang dù phép kiểm hình học đạt.715 dựng lại đường loft chân bằng tâm diện tích mặt cắt và đường cong trơn; root cùng QA đã xem bốn cặp716, xác nhận hết các vòng nhún lớn. Vẫn FAIL so ảnh mục tiêu: rãnh dọc bụng, gờ dưới ngực, đường chữ T sau lưng, gấu tay răng cưa và cổ chưa hoàn thiện.
-713 ghép đầu705 với thân547, giữ SDK đầu/mắt/mi; kiểm độc lập đạt165/92–58–94, lưới thân kín,0strict crossing và0tiếp xúc mi với đầu/mắt.720 ghép tiếp trang phục715 hoàn chỉnh và tóc672 vào cùng rig53xương; phép kiểm thực trên bản ghép đạt số đo, da–vải, độ dày0,6mm và mi. Kiểm liên tục bán kính/giao cắt toàn bộ tóc vẫn CẦN XÁC MINH. Đây là nguồn nghiên cứu, chưa thay WIP016.
-722 bị lỗi khung máy cắt đầu/chân, đã dừng vì lỗi ảnh thực và giữ chứng cứ.724 cập nhật transform máy trước khi gắn studio, thêm phép chiếu bounding box toàn thân trước mỗi góc; đang render lại năm góc của cùng model720. Chưa công nhận ảnh đạt.
-723 chỉnh bề mặt vải phía trước từ715 bằng trường membrane có giới hạn8mm, giữ nguyên thân; kiểm độc lập số đo, da–vải, tự giao và topology đều đạt.725 đang render đối chiếu cùng máy/đèn với715. Đây là chỉnh phom tĩnh, chưa phải mô phỏng vật liệu may đã hiệu chuẩn.
-718 làm mềm riêng hình học gáy sau phép ghép Boolean, giữ mặt trước và thân dưới; số đo/lưới/mi đạt. Chưa có kết luận ngoại hình trước khi xem đối chiếu726 bằng vật liệu ảnh và clay đồng nhất.
- Mục tiêu tổng thể vẫn FAIL/đang làm: độ giống origin(1), tóc, da, giải phẫu tay/chân và chất lượng vải chưa đạt ảnh tham chiếu. Không có Master/Approved mới; không dùng các phép kiểm đạt riêng lẻ để kết luận toàn bộ model đã đạt.

- Không có Master/Approved mới. Ảnh origin(1), profilev002 và protectedv006 đã đối chiếu lại SHA khi đóng WIP016; không sửa các nguồn này.
- Hồ sơ7trường, QA và phép đo nằm trong thư mục WIP016. Chi tiết R&D: `.runtime/facefit/research_v528/decisions.json`. Ảnh tạm, crop, diff và nghiên cứu giữ trong Scratch.


## Kiểm tiếp tới mốc748

-724 đã xuất đủ năm góc từ cùng model720, khóa hash bảy mesh actor ở mọi góc. Root và QA độc lập xem đủ bộ, bốn zoom4× cùng origin(1)/target: **FAIL**, chưa phát hành WIP mới. Coverage đủ đầu/chân; tóc, da, chi tiết tay/chân và vải còn thiếu chất lượng. Chứng cứ: `.runtime/facefit/full_model_QA_v744/five_views.png`.
-718 được root+QA giữ như gain cục bộ: giữa gáy bớt gợn trong cả ảnh màu và clay. Hai bên gáy, dải ngang thấp và mảng tông vẫn cần sửa. Chưa công nhận toàn cổ hoặc identity đạt.
-723 chỉ gain nhỏ,731 vẫn có mảng cúp/rãnh, chưa chọn.738 và743 thử trường biến dạng lớn đều **FAIL hình học**: có giao cắt thật; không render hoặc giảm ngưỡng để vượt kiểm. Bước mới747 dựng lại bề mặt bằng volume union thay vì kéo các tam giác cũ qua nếp gấp.
-739 cắt gấu tay thực trên lưới bằng mặt phẳng, giữ số đo và độ dày0,6mm: đủ phép kiểm hình học PASS. Bốn ảnh745 đã được root xem, mép tay mượt hơn rõ; đang chờ QA độc lập. Các lỗi cổ/phom/vải vẫn còn.
-732 dựng60.000 sợi Curves chỉnh sửa được nhưng ảnh còn lỗi. Phép kiểm độc lập746 phát hiện điểm tóc nằm trong Body, có12 nhân chứng xác nhận bằng tổng góc khối trên mọi tam giác.740 chỉnh tiếp xúc đã hết khoảng trống lớn trước ngực trong ảnh749, nhưng kiểm750 vẫn tìm ra điểm xuyên ở đầu; **chưa đạt**. Không coi kiểm điểm là chứng nhận đường cong liên tục hoặc toàn bán kính sợi.
-Đã cài Point Cloud Utils0.34.0 từ wheel PyPI, kiểm SHA256, trong `.runtime/geometry_qa_libs` để đo mesh nội bộ; không gửi ảnh hoặc mesh ra ngoài.751 đang thử giữ đường dẫn tóc gốc, chỉ chuyển gốc sợi trong80mm đầu, thay vì dịch cả đuôi tóc.
-WIP016/source512, origin(1), profilev002 và protectedv006 vừa kiểm SHA, không đổi. Không có Master/Approved mới. Mục tiêu tổng thể tiếp tục, chưa đạt; chứng cứ chi tiết trong `.runtime/facefit/research_v748/decisions.json`.


## Ti?p t?c t?i trjumph_project ? ki?m ??nh v836

?? s?a9script ???ngd?n, ki?m l?i SHA v? b? ph?n gi?i t?n th?m?c c?. Bi?nb?n `.runtime/workspace_rename_20261128/migration.json`.

B?n gh?p791 (`250CDE080EDEAE5FB645534C3E09E5A5C5E4CBD25930672971E9532762C97BBB`) qua ph?p ?o165/92?58?94, Body/??x?m/closedlash gates m?i; continuoushair v?nCXM. ?? xem ??10macro5g?u v? gi?778 nh? c?i thi?n th?nhph?n. 831l?ngm?y c? nh?nh?u?i ph?, ch?a ch?n; 795t?c ch?gi? h??ng nghi?nc?u. B?nch?n v?nth?/lumpy, ??ghi l?i ri?ng. Nh?ndi?n, ch?tli?u v? h?nhth? to?nm?u v?nFAIL. Kh?ng c?p nh?t WIP016 hayMaster.

Chi ti?t `.runtime/facefit/resume_record_v836/decisions.json`. H??ng ?ang ch?y: ngu?ntexture/gate833, c?u tr?c l?n838, l?c c?ng d?c v?i842. M?c ti?u g?c gi? nguy?n.


## Workload tiết kiệm — 02/12/2026

Đang dùng `DMV_WORKLOAD.json` và bộ chạy `tools/run_dmv_workload.py`: một luồng chính, một Blender nặng, hash cache, tự kiểm phần thay đổi và tạo một bảng ảnh. Cache đã kiểm chứng: batch lặp không đổi chạy0Blender trong khoảng1giây. Batch thêm góc gần nhất dùng7cache,4render,0lần kiểm body mới. Đây là số liệu máy chạy, chưa phải phần trăm quota Plus.

Đã xem đủ3góc của mặt ưu tiên nguồn1: giữ hướng vật liệu, hình thể không đổi. Hai thử nghiệm làm mượt hàm đã đo lại theo165/92–58–94; bản2,5mm qua kiểm body nhưng vẫn chưa đạt hình ảnh, chưa chọn nguyên trạng. Biên bản `.runtime/dmv_workload/jaw_fair_2/visual_review.json`. Không chuyển Master/Approved.

Tiếp theo: lọn tóc native từ nguồn có sẵn787/838; một preview trước, không chạy lại các nhánh hàm đã loại. Mục tiêu đầy đủ giữ nguyên và chưa đạt.
