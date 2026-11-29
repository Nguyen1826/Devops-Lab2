# Nội dung 3 — Example Voting App

Hướng dẫn dựng Jenkins và SonarQube: [ci/README.md](ci/README.md).

Source ứng dụng được lấy từ [dockersamples/example-voting-app](https://github.com/dockersamples/example-voting-app).

- Upstream commit: `63e9150ca17af4ed05880d4245e486481f73fcb4`.
- Ngày lấy: 2026-11-29.
- License: Apache-2.0, giữ nguyên trong `example-voting-app/LICENSE`.
- Source được copy vào repo Lab2 như các file thông thường, không phải submodule.
  Thư mục `.git` upstream không nằm trong source ứng dụng được đưa vào Lab2.

Ứng dụng gồm vote (Python), result (Node.js), worker (.NET), Redis và PostgreSQL.
Các Dockerfile, Compose và Kubernetes manifests được giữ theo upstream.
Jenkins pipeline, kiểm thử và tích hợp SonarQube cho bài thực hành chưa được
bổ sung ở bước lấy source này.

## Chạy thử trên Linux/WSL

Cần Docker đang chạy và Docker Compose v2:

```bash
cd microservices/example-voting-app
docker compose up -d --build
docker compose ps
```

- Vote: http://localhost:8080
- Result: http://localhost:8081

Nếu lỗi, xem `docker compose logs --tail=100`. Dừng ứng dụng bằng
`docker compose down` tại cùng thư mục. Chưa chạy build hoặc ứng dụng để xác
nhận hoạt động ở thời điểm lấy source; cần thực hiện trên máy Linux/WSL của bạn.
