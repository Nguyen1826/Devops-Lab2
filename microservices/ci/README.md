# Dựng Jenkins và SonarQube trên Docker Desktop / WSL

Khi hai dịch vụ đã cấu hình xong, làm tiếp [PIPELINE.md](PIPELINE.md) để tạo job.

Chạy tại `microservices/ci`. Stack này độc lập với Example Voting App và AWS.
Vote/result tiếp tục dùng 8080/8081; Jenkins dùng **8082**, SonarQube dùng **9000**.
PostgreSQL riêng cho SonarQube không publish port ra máy host.

## 1. Chuẩn bị

Cần Docker Desktop đang chạy, đã bật WSL integration và `docker compose version`
hoạt động. Jenkins + SonarQube + database cần thêm RAM bên cạnh ứng dụng; nên
dành khoảng 8 GiB cho môi trường Docker/WSL nếu máy đủ RAM. Nếu thiếu RAM có thể
tạm dừng Voting App bằng `docker compose stop` tại thư mục ứng dụng.

SonarQube cần `vm.max_map_count >= 524288`. Trong WSL chạy:

```bash
sudo sysctl -w vm.max_map_count=524288
```

Với Docker Desktop WSL 2 backend, nếu SonarQube vẫn báo giới hạn thấp, chạy từ
PowerShell để đặt trên backend Docker Desktop:

```powershell
wsl -d docker-desktop -u root sysctl -w vm.max_map_count=524288
```

Có thể phải đặt lại sau khi WSL/Docker Desktop khởi động lại. Không tắt
Elasticsearch bootstrap checks để bỏ qua yêu cầu này.

## 2. Tạo cấu hình local và khởi động

```bash
cd /mnt/d/Nguyen/DEVOPS/Devops-Lab2/microservices/ci
cp .env.example .env
```

Sửa `.env`: thay giá trị `SONAR_DB_PASSWORD` bằng mật khẩu dài ngẫu nhiên. Có thể
chạy `openssl rand -hex 24` để lấy giá trị. File `.env` được gitignore.
Giữ nguyên mật khẩu sau khi database đã tạo; đổi biến môi trường không tự đổi
mật khẩu của PostgreSQL trong volume hiện có.

```bash
docker compose config --quiet
docker compose up -d
docker compose ps
docker compose logs --tail=100 jenkins sonarqube
```

Chờ Jenkins khởi động và SonarQube báo hoạt động, lần đầu có thể mất vài phút.
`Up` chỉ có nghĩa process đang chạy; kiểm tra thêm giao diện hoặc API:

```bash
curl -fsS http://localhost:9000/api/system/status
```

Kỳ vọng `status` là `UP`. Nếu lỗi connection/refused hoặc STARTING thì đợi rồi
kiểm tra logs; nếu RESTARTING hoặc lỗi bộ nhớ/kernel thì xử lý trước.

## 3. Thiết lập Jenkins lần đầu

1. Mở http://localhost:8082.
2. Lấy mật khẩu mở khóa bằng lệnh sau (không commit hoặc gửi mật khẩu lên chat):

```bash
docker compose exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword
```

3. Nhập mật khẩu → **Install suggested plugins** → tạo tài khoản admin riêng.
4. Jenkins URL trên trình duyệt: `http://localhost:8082/`.
5. **Manage Jenkins → Plugins → Available plugins**: cài **SonarQube Scanner**
   nếu chưa có. Git và Pipeline thường đã có trong suggested plugins.

## 4. Thiết lập SonarQube và kết nối Jenkins

1. Mở http://localhost:9000. Đăng nhập lần đầu `admin` / `admin`, rồi đổi mật khẩu.
2. **Create project → Local project / Manually**: tạo project key
   `nt548-voting-app`. Tên menu có thể khác theo phiên bản Community.
3. Trong tài khoản SonarQube, **My Account → Security**, tạo token phân tích có
   quyền Execute Analysis trên project. Giữ token local, không đưa vào Git.
4. Jenkins → **Manage Jenkins → Credentials → System → Global credentials**:
   thêm **Secret text**, secret là token, ID là `sonarqube-token`.
5. Jenkins → **Manage Jenkins → System → SonarQube servers**:
   - Name: `sonarqube`
   - Server URL: **`http://sonarqube:9000`**
   - Server authentication token: chọn `sonarqube-token`.
   - Bật tùy chọn inject environment variables nếu phiên bản plugin yêu cầu.
6. SonarQube → project → **Project Settings → Webhooks → Create**:
   - Name: `jenkins`
   - URL: **`http://jenkins:8080/sonarqube-webhook/`** (giữ dấu `/` cuối).

Trong Docker network, dùng tên service và port bên trong container. Không dùng
`localhost:9000` trong cấu hình Jenkins vì localhost lúc đó là container Jenkins.
Webhook phục vụ bước chờ Quality Gate khi bổ sung pipeline.

Nếu tạo webhook báo `Invalid URL` kèm nội dung chặn local/site-local addresses,
SonarQube đang từ chối địa chỉ Docker nội bộ. Trong **Administration →
Configuration → General Settings → Security**, tìm cấu hình webhook. Nếu phiên
bản có danh sách địa chỉ được phép, cho phép địa chỉ/subnet của Jenkins trong
Docker network. Nếu chỉ có **Enable local webhooks validation**, môi trường lab
local này có thể đặt thành **false** để dùng webhook nội bộ. Tùy chọn này nới
kiểm tra đích webhook trên toàn instance; không áp dụng nguyên trạng cho server
public hoặc nhiều người dùng. Lưu rồi tạo lại URL `http://jenkins:8080/sonarqube-webhook/`.
Nếu thông báo chỉ là lỗi định dạng hoặc hostname không resolve, lấy đầy đủ lỗi
để kiểm tra riêng; không đổi sang localhost vì đó là container SonarQube.

Kiểm tra Jenkins truy cập được API SonarQube:

```bash
docker compose exec jenkins curl -fsS http://sonarqube:9000/api/system/status
```

## 5. Trạng thái hoàn thành của bước này

- Jenkins mở được, đăng nhập bằng admin riêng.
- SonarQube có status UP, có project và token trong Jenkins Credentials.
- Jenkins gọi được SonarQube bằng tên service trên network chung.
- Chưa có kết quả analysis hoặc pipeline ở bước dựng dịch vụ này.

Compose hiện dùng image Jenkins tùy chỉnh có Docker CLI/Buildx, kind và kubectl,
chạy root với Docker socket cho build/deploy của lab local. Cần chạy
`docker compose up -d --build jenkins` khi cập nhật từ image tiêu chuẩn trước đó.
Làm theo [BUILD_DEPLOY.md](BUILD_DEPLOY.md) để tạo cluster và kết nối Jenkins.
Thiết lập này có quyền điều khiển host Docker; chỉ dùng source đáng tin trong
lab local, không mở Jenkins ra Internet để nhận build không đáng tin.

## Dừng và xem lỗi

```bash
docker compose logs --tail=200 sonarqube sonar-db jenkins
docker compose down
```

Named volumes giữ cấu hình Jenkins, plugins, tài khoản, SonarQube và database.
Không dùng `down -v` nếu muốn giữ dữ liệu. Cổng giao diện chỉ bind loopback để
truy cập local. Các image tag `lts-jdk21` và `community` thay đổi theo upstream;
ghi lại image digest khi chốt môi trường nộp bài.

## Tài liệu

- [Jenkins trên Docker](https://www.jenkins.io/doc/book/installing/docker/)
- [SonarQube Docker](https://docs.sonarsource.com/sonarqube-community-build/server-installation/from-docker-image/set-up-and-start-container)
- [SonarQube Linux prerequisites](https://docs.sonarsource.com/sonarqube-community-build/server-installation/pre-installation/linux)
