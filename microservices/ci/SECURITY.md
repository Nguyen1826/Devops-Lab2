# Trivy trong pipeline Jenkins

Pipeline thêm stage **Trivy Security Scan** sau Build Docker Images và trước
Deploy and Integration Test. Không cần tài khoản Snyk, registry hoặc API token.

## Phạm vi và chính sách

- Scanner container: `aquasec/trivy:0.76.2`, quét image `nt548/vote`,
  `nt548/result`, `nt548/worker` đúng tag của build hiện tại từ Docker daemon local.
- Quét vulnerability packages hệ điều hành và dependencies Python/Node.js/.NET.
- Ghi tất cả mức severity và cả findings chưa có bản vá vào JSON.
- Chặn deploy nếu có **HIGH/CRITICAL có FixedVersion**, hoặc OS **EOSL**.
- Scanner lỗi, báo cáo thiếu/hỏng hoặc không tải được CVE DB cũng chặn deploy.
- Findings chưa có bản vá hoặc severity thấp hơn vẫn còn trong báo cáo, không
  được xem là đã sửa. Không dùng ignore list để giấu các findings của bài lab.

Đây là vulnerability scan của ba application images, không phải scan toàn bộ
cluster, Jenkins, SonarQube, PostgreSQL/Redis images hoặc runtime secrets.
SonarQube và GitGuardian tiếp tục có vai trò riêng; không đưa mật khẩu vào image.

## Báo cáo và minh chứng

Build → **Artifacts → microservices/reports/security/**:

- `trivy-vote.json`, `trivy-result.json`, `trivy-worker.json`: báo cáo chi tiết.
- `trivy-summary.txt`: số lượng theo severity và findings chặn deploy.

Console Output của stage có summary. Chụp stage scan và phần summary làm minh
chứng tích hợp công cụ bảo mật tùy chọn cho nội dung 3. Chỉ nói đạt chính sách
đã nêu, không kết luận ứng dụng không còn mọi lỗ hổng.

## Những cập nhật để khắc phục findings ban đầu

- Worker chuyển .NET 7/Debian 11 hết hỗ trợ sang .NET 10 / Ubuntu Noble và chạy
  user `app`; cập nhật Npgsql, StackExchange.Redis và Newtonsoft.Json.
- Làm mới package-lock Node.js trong phạm vi version được package.json cho phép.
- Tách Node.js runtime khỏi dev stage: không ship npm, Yarn hoặc nodemon trong
  production image. Compose dev vẫn có nodemon qua target `dev`.
- Cập nhật packages hệ điều hành khi build và nâng pip/setuptools/wheel của vote.

Kết quả quét local ngày 2026-11-29, cùng scanner/database snapshot:

| Image | Findings chặn trước cập nhật | Findings chặn sau cập nhật |
|---|---:|---:|
| vote | 3 | 0 |
| result | 27 | 0 |
| worker | 55 và OS hết hỗ trợ | 0, OS còn hỗ trợ |

Đây là số findings HIGH/CRITICAL có FixedVersion, không phải số CVE duy nhất.
Vẫn còn HIGH chưa có bản vá (vote/result) và 1 CRITICAL chưa có bản vá (result)
trong snapshot này; chúng vẫn hiện trong JSON và summary. Gate đạt không đồng
nghĩa không còn rủi ro.

Sáu unit tests app và bốn tests cho chính sách gate đã đạt local. Triển khai
image mới lên Kubernetes đạt, cả năm pod Running; luồng vote → Redis → worker →
PostgreSQL → result Socket.IO đã kiểm tra thành công. Jenkinsfile mới đã kiểm tra
cú pháp Groovy; cần push và chạy job để xác nhận toàn pipeline từ GitHub.

Vote production image cũng bỏ pip/setuptools/wheel/ensurepip sau khi cài app;
dev/test stages vẫn có công cụ cần thiết. Package build-only không ship trong runtime.

## Chạy local trước khi push

Từ gốc repo, với Docker đang chạy và tag đã build:

```bash
bash microservices/ci/security.sh TAG_CUA_BUILD
```

Script tự tải image scanner và CVE DB nếu chưa có; lần đầu có thể lâu hơn.
DB được cache trong Docker volume `nt548-trivy-cache`. Quét tuần tự để tránh
khóa DB cache. Không mount workspace từ host vào scanner; JSON được lấy qua
stdout và lưu trong workspace, nên hoạt động cả khi Jenkins ở trong container.
Trivy dùng Docker socket đã có trong lab; chỉ dùng pipeline từ source đáng tin.

## Nếu pipeline đỏ ở Trivy

Đọc `trivy-summary.txt`: package, version hiện tại và fixed version. Nâng package
hoặc base image, build lại rồi quét lại. Báo cáo JSON có mã CVE và thông tin chi
tiết. Nếu DB tải lỗi, xử lý kết nối registry/CVE database; không đổi scanner lỗi
thành kết quả pass. Một build từng đạt có thể không đạt ở lần sau khi có CVE mới.

## Tài liệu

- [Cài và chạy Trivy container](https://trivy.dev/docs/latest/getting-started/installation/)
- [.NET support policy](https://dotnet.microsoft.com/en-us/platform/support/policy)
