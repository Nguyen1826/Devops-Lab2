# Pipeline đầu tiên: checkout, SonarQube, Quality Gate

Pipeline file: `microservices/Jenkinsfile`.
Phạm vi hiện tại: phân tích source `vote` (Python) và `result` (JavaScript).
Chưa có unit/integration tests, coverage, Docker build/push, .NET worker scan
hoặc Kubernetes deployment. Pipeline này là bước đầu của nội dung 3, chưa phải
kết quả hoàn thành toàn bộ yêu cầu.

## Chuẩn bị Jenkins

- Git và Pipeline plugins đã cài.
- SonarQube Scanner plugin đã cài.
- Manage Jenkins → Tools → SonarQube Scanner installations:
  Name **sonar-scanner**, bật Install automatically, chọn phiên bản có sẵn.
- Manage Jenkins → System → SonarQube servers: Name **sonarqube**,
  URL `http://sonarqube:9000`, Secret text credential ID **sonarqube-token**.
- SonarQube project key **nt548-voting-app** và token có Execute Analysis.
- Project webhook `http://jenkins:8080/sonarqube-webhook/`, Secret trống theo
  thiết lập hiện tại. Nếu đã đặt webhook secret thì cần cấu hình credential
  riêng cho `waitForQualityGate`; không dùng analysis token làm webhook secret.

## Push source trước khi tạo job

Trong repo Lab2, review và commit source cùng hai file pipeline/scan mới.
Không đưa `.env`, token hoặc private key vào commit. Có thể chạy `git status`
để kiểm tra trước khi push lên nhánh `main` của GitHub repo Lab2.
Jenkins lấy source đã push trên GitHub, không thấy file chỉ có ở máy local.

## Tạo Pipeline job

1. Jenkins → New Item → tên **nt548-voting-app** → chọn **Pipeline** → OK.
2. Trong phần Pipeline:
   - Definition: **Pipeline script from SCM**.
   - SCM: **Git**.
   - Repository URL: `https://github.com/Nguyen1826/Devops-Lab2.git`.
   - Credentials: để trống nếu repo public; repo private cần credential đọc repo.
   - Branch Specifier: ***/main**.
   - Script Path: **microservices/Jenkinsfile**.
3. Save → **Build Now** → mở build đầu tiên → **Console Output**.

Kỳ vọng ba stage: Checkout → SonarQube Analysis → Quality Gate.
Lần đầu Jenkins cần tải scanner và scanner có thể tải runtime/analyzers,
nên cần kết nối Internet và có thể mất vài phút.
Sau lần chạy đầu, `pollSCM` kiểm tra thay đổi trên nhánh GitHub khoảng mỗi 5 phút.
Đây là polling, không cần mở Jenkins local ra Internet cho GitHub webhook.

## Đọc kết quả

- Analysis thành công: mở project trên SonarQube để xem Issues, Security Hotspots,
  duplication và Quality Gate. Không có coverage reports ở pipeline hiện tại.
- Quality Gate không đạt: build dừng; đọc findings và sửa rồi push lại. Không
  tắt Gate hoặc bỏ check chỉ để lấy build xanh.
- Quality Gate chờ quá 10 phút: kiểm tra webhook deliveries trong SonarQube,
  trạng thái background task và URL/network Jenkins.
- Tool not found: tên scanner trong Tools phải đúng `sonar-scanner`.
- Installation not found: tên SonarQube server phải đúng `sonarqube`.
- Unauthorized: kiểm tra credential `sonarqube-token`, token còn hạn, đúng project.
- Jenkinsfile not found: kiểm tra Script Path, branch và file đã push.

Chụp Jenkins stages/Console Output và dashboard SonarQube cho báo cáo, nhưng
ghi đúng phạm vi phân tích. Bước tiếp theo là bổ sung test, agent có Docker,
build images và deploy Kubernetes.
