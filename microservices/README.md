# Nội dung 3 — Example Voting App

Hướng dẫn dựng Jenkins và SonarQube: [ci/README.md](ci/README.md).

Quét bảo mật image bằng Trivy và đọc báo cáo: [ci/SECURITY.md](ci/SECURITY.md).

Source ứng dụng được lấy từ [dockersamples/example-voting-app](https://github.com/dockersamples/example-voting-app).

- Upstream commit: `63e9150ca17af4ed05880d4245e486481f73fcb4`.
- Ngày lấy: 2026-11-29.
- License: Apache-2.0, giữ nguyên trong `example-voting-app/LICENSE`.
- Source được copy vào repo Lab2 như các file thông thường, không phải submodule.
  Thư mục `.git` upstream không nằm trong source ứng dụng được đưa vào Lab2.

Ứng dụng gồm vote (Python), result (Node.js), worker (.NET), Redis và PostgreSQL.
Các Dockerfile, Compose và Kubernetes manifests được giữ theo upstream.
Jenkins pipeline, unit tests và cấu hình deploy kind Kubernetes đã được bổ sung:
xem [ci/BUILD_DEPLOY.md](ci/BUILD_DEPLOY.md). SonarQube phân tích vote/result;
worker .NET được compile và integration-test nhưng chưa quét bằng SonarScanner for .NET.

## Chạy thử trên Linux/WSL

Cấu hình mật khẩu PostgreSQL runtime trước khi chạy Compose theo
[DATABASE_SECRETS.md](ci/DATABASE_SECRETS.md). Không còn dùng password demo cố định.

Cần Docker đang chạy và Docker Compose v2:

```bash
cd microservices/example-voting-app
docker compose up -d --build
docker compose ps
```

- Vote: http://localhost:8080
- Result: http://localhost:8081

Nếu lỗi, xem `docker compose logs --tail=100`. Dừng ứng dụng bằng
`docker compose down` tại cùng thư mục. Người thực hiện đã xác nhận build/chạy
Compose thành công và bỏ phiếu cập nhật kết quả. Kết quả pipeline Kubernetes
cần xác nhận riêng theo hướng dẫn build/deploy.
