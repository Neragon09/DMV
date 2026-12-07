# DMV 3D Master — v4.7
Kho phát triển private. Baseline quản trị: v4.6.1. Candidate đầu mới: v4.7, chưa nghiệm thu.

Bắt đầu với [AGENTS.md](AGENTS.md), [roadmap](00_project/ROADMAP.md), [requirements](02_requirements/locked_measurements.md), [changelog](CHANGELOG.md), [asset registry](09_asset_registry/README.md).
- [blender_v53_native](blender_v53_native/README.md): nhánh **Blender 5.3 native** kế thừa từ workspace `trjumph_project` (hồ sơ `v002`, workflow tự động 2 cổng duyệt `DMV_WORKLOAD.json`, 19 script mới nhất trong `tools/`, và [BINARY_ASSETS_MANIFEST.json](blender_v53_native/BINARY_ASSETS_MANIFEST.json) ghi SHA-256 các file `.blend` nền lưu ngoài Git).
- [05_versions](05_versions): bản sao nguyên byte tài liệu, script, JSON, CSV và log từ v1.0–v4.5; thư mục phiên bản ngang hàng.
- [v4.7](v4.7): semantic landmark candidate từ ảnh gốc, chưa nghiệm thu và chưa ghép body.
- [v4.6](v4.6): MakeHuman head candidate, QA, preview và pipeline hiện hành; giữ nguyên đường dẫn cho Actions.
- [Google Drive](https://drive.google.com/drive/folders/1MztjMF102dTtCGEdlKeC3qnutH317QrE): 10 ZIP lịch sử, ảnh nguồn, mesh lớn, dữ liệu nhị phân. [Manifest](09_asset_registry/manifest.json) ghi SHA-256 từng ZIP và từng member.
- v4.4 là full-body fallback; v4.6 chỉ là đầu ứng viên, chưa duyệt nhận diện, chưa nối cổ.
- Rebuild v4.6: `node v4.6/pipeline/fit_head.mjs`; [QA workflow](.github/workflows/dmv-v46-qa.yml).

Khôi phục bản build lịch sử: tải ZIP từ Drive, giữ cấu trúc thư mục gốc, đọc README riêng của phiên bản. Bản Git chỉ chứa phần văn bản của các ZIP lịch sử, không phải môi trường build độc lập. Không thay đổi quyền chia sẻ hoặc công khai dữ liệu mẫu.
