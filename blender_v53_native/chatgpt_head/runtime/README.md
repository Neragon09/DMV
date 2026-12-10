# DMV Head — công cụ QA và runtime tái sử dụng

Nguồn: commit `b2a4a3e9fc12f4e2fa53d72bb5a7eeb103256fa7`, tag `archive/chatgpt-head-20261210`; chắt lọc ngày 10/12/2026. Bootstrap, lock và test được giữ nguyên byte. README này thay nhật ký sự cố cũ bằng hướng dẫn dùng và giới hạn.

## Kiểm offline

Chạy từ gốc repo DMV với Python 3.11 trở lên; không cần Blender hay tải dữ liệu mạng:

```sh
python -B blender_v53_native/chatgpt_head/contact_geometry.py
python -B blender_v53_native/chatgpt_head/runtime/test_runtime_bootstrap.py
```

Kỳ vọng 6 test classifier và 3 test runtime. Python embedded có `._pth` cô lập có thể cần thêm thư mục runtime vào `sys.path` khi chạy test. Test tổng hợp chỉ kiểm thuật toán và guard; không xác nhận mesh thật, nhận diện hoặc collision liên tục.

## Bootstrap Linux GitHub runner

```sh
python -B blender_v53_native/chatgpt_head/runtime/runtime_bootstrap.py   blender_v53_native/chatgpt_head/runtime/runtime_lock.json   /tmp/dmv-blender-archives /tmp/dmv-blender53
```

Thư mục install phải chưa tồn tại. Cần Linux x64, curl, tar/xz, mạng tới nguồn được cho phép và đủ dung lượng. Bộ này pin Blender 5.3.0 build `02f0899d78e3`; **không chạy trên Windows**, không thay bộ Blender Windows được workspace chỉ định. Lệnh bootstrap có tải và thực thi Blender; chỉ chạy khi thực sự có tác vụ được giao, không phải bước mặc định của kiểm offline.

Bootstrap xác minh hash checksum list, đối chiếu mục archive, hash archive và version/build sau giải nén, rồi ghi `runtime_receipt.json`. Cache chỉ là nguồn vận chuyển, vẫn kiểm hash mỗi lần dùng. Guard từ chối lock pending hoặc phiên bản/nguồn ngoài pin.

## Nguồn tin cậy và giới hạn

- Archive SHA-256: `dacb8264197a3f7fda6001285a5a506fc97ee943881261c2c3bd63c882f22e05`.
- Checksum-file SHA-256: `94f6b7fddba74a12b39a18b8f0b5ddb2859a0f5db825001335a9ca6705665f5d`.
- [runtime_lock.json](runtime_lock.json) giữ provenance đầy đủ: archive/chksum do chủ dự án cung cấp qua release, archive có đối chiếu nguồn bên thứ ba; official checksum endpoint chưa được xác minh độc lập ở checkpoint gốc.
- `VERIFIED_PIN` là trạng thái pin được kế thừa, không phải bằng chứng lượt tích hợp này đã tải lại, xác minh nhà phát hành hoặc chạy Blender. Kết quả actual install/native QA xem [bàn giao nghiên cứu](../../specs/DMV_HEAD_RESEARCH.md) và run tương ứng trong lịch sử.
- Source `.blend`, ảnh, camera, mapping và rig vẫn cần kiểm riêng. Runtime đạt hoặc test offline đạt không suy ra NT-01–04 đạt.

Không nhập workflow thử nghiệm, thay lịch, tải archive hoặc dựng/render trong đợt chắt lọc.
