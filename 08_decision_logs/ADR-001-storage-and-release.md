# ADR-001 — GitHub + Google Drive
Quyết định v4.6.1: nhập nguyên byte phần văn bản từ các ZIP lịch sử vào 05_versions, tránh commit ảnh/mesh lớn; lưu full ZIP trên Drive và đăng ký hash từng member. Giữ layout v4.6 để không phá workflow.
Lý do: traceability, agent onboarding, bảo mật, tái tạo bản cũ, giảm kích thước repo.
Hệ quả: clone Git không đủ dữ liệu để build mọi bản cũ; lấy archive đúng từ Drive, kiểm hash. Snapshot import không khôi phục lịch sử Git nguyên bản. Không đổi geometry trong consolidation.
