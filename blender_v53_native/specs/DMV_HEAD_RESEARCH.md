# DMV Head — bàn giao nghiên cứu đã chắt lọc

Cập nhật 10/12/2026. Nguồn: nhánh Head tại `b2a4a3e9fc12f4e2fa53d72bb5a7eeb103256fa7`, bảo toàn qua tag `archive/chatgpt-head-20261210`. Giữ kết luận và công cụ tái sử dụng; script thử từng vòng, workflow cũ và báo cáo chi tiết truy qua mốc lưu trữ. Đây là ghi nhận từ hồ sơ đã commit; lượt tích hợp không chạy Blender, mở ảnh hay xác minh lại artifact.

## Tiếp nhận hiện tại

- [AGENTS.md](../../AGENTS.md) giữ quy định và NT-01–04/WP-01–08. [DNA v002](../chatgpt_head/DMV_HEAD_DNA_v002.md) và [JSON](../chatgpt_head/DMV_HEAD_DNA_v002.json) là draft hiện hành; v001 ở lịch sử.
- Native v791 giữ bất biến; nguồn, hash và interface theo [manifest](../BINARY_ASSETS_MANIFEST.json) và [DMV_COLLABORATION.json](DMV_COLLABORATION.json). Bảo toàn nội dung Body/FACE009 đã có trên main.
- Mức nghiên cứu cuối được hồ sơ ghi nhận là WP-04 exploratory, SS04C làm control tạm; **NT-01 chưa đạt**, NT-02–04 chưa được xác lập. Không có neutral identity hoặc Master được duyệt bởi đợt tích hợp này.
- IR08 đã có code nhưng checkpoint cuối trong snapshot vẫn ghi runtime pending. Kết quả cuối IR08 **CẦN XÁC MINH** bằng run/receipt thực tế, không suy từ tên commit hay trạng thái workflow.
- PS09 từng được ghi nhận save/reopen thành công trong runner tạm; chưa thiết lập bản candidate bền vững. Git không chứa `.blend` mới từ đợt nghiên cứu này.

## Phương pháp đáng giữ

1. Khóa source hash, quyền chỉ đọc và snapshot mesh/rig trước thử nghiệm; so nguồn riêng với dữ liệu render tạm.
2. Giữ hash world coordinates, polygon và triangle thực sau save/reopen trong phiên Blender mới. Tessellation có thể đổi dù số đỉnh không đổi.
3. Tính lại mapping trên mesh evaluated hiện tại; không dùng lại vertex IDs khi pose, modifier hoặc hình khối đã đổi. Sai domain vertex/triangle phải dừng bằng assertion.
4. Kiểm riêng từng trường mắt/mũi/môi, sau đó kiểm lại toàn bộ union ROI, collision và reset. Qua kiểm từng vùng chưa chứng minh tổ hợp đạt.
5. Phân biệt BVH candidate pairs, strict transverse contact, khoảng cách và độ xuyên. Kiểm sampled/local không chứng nhận collision liên tục, rig pose-safe hoặc likeness.
6. Ưu tiên silhouette và primary form trước chi tiết. So toàn đầu và cận cảnh ở cùng camera/ánh sáng; thông số thử không phải số đo giải phẫu.
7. UV camera recovery là giả thuyết chiếu lại. R7 có held-out p95 khoảng 11,25 px; không tuyên bố camera được hiệu chuẩn độc lập.

## Kết luận và phương án đã loại

Các số dưới đây là **kết quả được hồ sơ nguồn ghi nhận**, không phải phép đo mới trong lần chắt lọc. Artifact Actions có hạn lưu; link tồn tại không bảo đảm file còn tải được.

| Nhóm | Kết luận cần giữ | Nguồn |
|---|---|---|
| H02 / H01 | Tăng màu iris 1,5× và tăng bán kính chân tóc chỉ tạo thay đổi nhỏ; không chọn làm giải pháp nhận diện hoặc thiết kế tóc. | [Nhật ký gốc](https://github.com/Neragon09/DMV/blob/b2a4a3e9fc12f4e2fa53d72bb5a7eeb103256fa7/blender_v53_native/chatgpt_head/DEFECT_REGISTER.md) |
| H03 / H03-C | Làm mượt cục bộ giảm proxy nhưng gain thị giác nhỏ; chỉnh profile tiếp theo tạo nhăn dưới cằm nên bị loại. Cần tìm đúng hình khối nguồn và nguồn FACE009 tương thích. | [Nhật ký gốc](https://github.com/Neragon09/DMV/blob/b2a4a3e9fc12f4e2fa53d72bb5a7eeb103256fa7/blender_v53_native/chatgpt_head/DEFECT_REGISTER.md) |
| H06-D | Topology evaluated thay theo pose gây IndexError. Không coi mapping neutral là an toàn cho mọi pose. | [Commit](https://github.com/Neragon09/DMV/commit/6e9443029f8284155c53b530896397435351b0d2) |
| R7 | Fit từ UV giữ lại có residual đuôi lớn; chỉ dùng làm giả thuyết camera, không phải bằng chứng nhận diện. | [Run 47995394345](https://github.com/Neragon09/DMV/actions/runs/47995394345) |
| R13 | Aperture rays 870/744 → 905/796, connectivity/reset và lash diagnostic được ghi nhận đạt; max root drift khoảng 0,399 mm. Chỉ neutral diagnostic, chưa chứng minh attachment khi pose hoặc likeness. | [Run 48001578255](https://github.com/Neragon09/DMV/actions/runs/48001578255), [checkpoint](https://github.com/Neragon09/DMV/blob/b2a4a3e9fc12f4e2fa53d72bb5a7eeb103256fa7/blender_v53_native/chatgpt_head/PRIMARY_SCULPT_RESEARCH_CHECKPOINT.md) |
| PS01–PS06 | PS01 4 mm tạo gờ má–hàm; gain 2 mm không rõ. PS06-A là giả thuyết compression/taper tạm, không phải primary form đã duyệt. | [Checkpoint](https://github.com/Neragon09/DMV/blob/b2a4a3e9fc12f4e2fa53d72bb5a7eeb103256fa7/blender_v53_native/chatgpt_head/PRIMARY_SCULPT_RESEARCH_CHECKPOINT.md) |
| PS07–PS09 | PS07/08 lỗi persistence/tessellation; PS09 dùng hybrid bake và đúng scene, được ghi nhận exact world/triangle/polygon hashes sau fresh reopen. Không suy ra nguyên nhân duy nhất của PS07 từ bản sửa kết hợp. | [Run 48015878658](https://github.com/Neragon09/DMV/actions/runs/48015878658), [source PS09](https://github.com/Neragon09/DMV/commit/d1cecdf085084c4e413fa3a6a64f882a1737e0df) |
| SS01–SS04C | Tính lại eye/lash trên PS09; nose/lip .8 mm là trial. SS04/B bị lỗi eye solver dù trường không chồng nhau; cần parity support graph và kiểm union lại. SS04C giữ làm control nghiên cứu, không phải identity đã duyệt. | [Checkpoint](https://github.com/Neragon09/DMV/blob/b2a4a3e9fc12f4e2fa53d72bb5a7eeb103256fa7/blender_v53_native/chatgpt_head/PRIMARY_SCULPT_RESEARCH_CHECKPOINT.md), [source SS04C](https://github.com/Neragon09/DMV/commit/da3ec72) |
| IR04 / IR04B | IR04 sai domain mask vertex/triangle; IR04B sửa domain, giữ gate. Cheek trial qua kỹ thuật nhưng gain likeness chưa rõ nên không chọn. | [Run 48227922351](https://github.com/Neragon09/DMV/actions/runs/48227922351) |
| IR05 / IR06 | Lip projection và lower-face trial qua kỹ thuật nhưng chưa tạo likeness thuyết phục; giữ SS04C, không promote. Không dùng biên độ trial làm target 3D. | [IR05](https://github.com/Neragon09/DMV/actions/runs/48229953673), [IR06](https://github.com/Neragon09/DMV/actions/runs/48232711929) |
| IR07 / IR08 | Camera ảnh hưởng tỷ lệ biểu kiến nhưng shape gap còn. IR08 thử contour môi từ bilateral ray support; kết quả cuối chưa được xác minh trong snapshot bàn giao. | [IR07](https://github.com/Neragon09/DMV/actions/runs/48235265186), [source IR08](https://github.com/Neragon09/DMV/commit/40e13b6) |

## Công cụ được giữ trên main

- [contact_geometry.py](../chatgpt_head/contact_geometry.py): classifier thuần Python cùng 6 test tổng hợp, dùng trên các cặp tam giác đã chọn; trả ambiguous/degenerate riêng, không coi chúng là PASS.
- [runtime kit](../chatgpt_head/runtime/README.md): bootstrap Linux x64, pin version/build/hash, kiểm checksum và 3 test offline. Không thay Blender Windows đang cài và không tự tải/chạy trong đợt tích hợp.
- Hướng dẫn chạy test và giới hạn nằm trong README runtime. Không nhập workflow cũ hoặc tự bật lịch.

## Công việc tiếp theo

1. Kiểm nguồn được cấp quyền, đúng source/Gold hash và nguồn `.blend` dùng tái lập; không áp delta FACE009 lên source khác.
2. Đọc run/receipt cuối IR08 và xem ảnh thực; ghi rõ bằng chứng còn hoặc đã hết hạn. Nếu thiếu artifact, ghi Chưa kiểm và tái tạo có phạm vi từ source commit lưu trữ.
3. Tái đo R01–R12 có script, raw landmarks và camera/expression metadata; giải quyết các dải tỷ lệ không bao phủ giá trị được báo cáo. Không tự khóa mm hoặc ngưỡng mới.
4. Chọn hình khối dựa trên đối chiếu Origin (1) và Gold, render clay nhiều góc; trình chủ dự án duyệt neutral trước WP-05.
5. Sau neutral mới hoàn thiện facial rig, tóc, reset và clean reopen theo NT-02–04. Mọi gate chưa có bằng chứng giữ Chưa kiểm.

## Truy nguyên và phạm vi loại khỏi main

[Tag lưu trữ](https://github.com/Neragon09/DMV/tree/archive/chatgpt-head-20261210) giữ toàn bộ lịch sử Head tại `b2a4a3e9fc12f4e2fa53d72bb5a7eeb103256fa7`; không phải nhánh phát triển tiếp. Các script thử nghiệm, 13 workflow, QA cũ, DNA v001 và Body v005/v006 nằm tại tag, không nhập vào main trong đợt này. Body v005/v006 cần review riêng với Body hiện hành. Không xóa asset, release, artifact, ảnh nguồn hoặc nội dung Body/FACE009 trên main. Xóa nhánh không làm mất các commit được tag giữ lại.
