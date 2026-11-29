# Cập nhật Jenkins để build, test và deploy Kubernetes

Chạy trên Docker Desktop + WSL, không cần AWS hoặc Docker Hub account.
Cluster Kubernetes kind local tên `nt548`, namespace `nt548-voting`.

## Kết quả kiểm tra local ngày 2026-11-29

- Ba Flask unit tests và ba Node.js unit tests đạt trong Docker build test stages.
- Image vote, result và worker build thành công.
- Image Jenkins có Docker Buildx, kind và kubectl build thành công; container
  Jenkins đã được cập nhật với volume dữ liệu hiện có.
- Cluster kind `nt548` / Kubernetes v1.35.0 Ready, Jenkins kết nối được API nội bộ.
- Script deploy đã chạy với tag `local-check`: năm deployments đạt rollout,
  năm pods Running; HTTP vote/result đạt và phiếu thử đã đến PostgreSQL.
- Đây là kiểm tra trực tiếp các thành phần/script local; chưa xác nhận lần
  Jenkins job chạy toàn bộ Jenkinsfile mới từ GitHub. Cần push rồi Build Now.

## 1. Cập nhật Jenkins

Trong WSL:

```bash
cd /mnt/d/Nguyen/DEVOPS/Devops-Lab2/microservices/ci
docker compose up -d --build jenkins
docker compose exec jenkins docker version
docker compose exec jenkins docker buildx version
docker compose exec jenkins kind version
docker compose exec jenkins kubectl version --client
```

Jenkins có image mới kèm Docker CLI/Buildx, kind, kubectl và Python. Volume
`jenkins_home` giữ nguyên job, plugin, credentials và tài khoản. Chờ Jenkins
khởi động lại trước khi chạy job. Không dùng `down -v`.

Để đơn giản cho **lab local chỉ chạy source đáng tin**, Jenkins chạy bằng root
và mount Docker socket. Pipeline có quyền điều khiển Docker Desktop, kể cả các
container khác. Không dùng thiết lập này cho Jenkins public hoặc build PR không
đáng tin; môi trường đó cần agent riêng và phân quyền phù hợp.

## 2. Cài kind trong WSL

Nếu `kind version` chưa có, cài binary cho kiến trúc WSL:

```bash
case "$(uname -m)" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  *) echo 'Unsupported architecture'; exit 1 ;;
esac
curl -fsSL "https://kind.sigs.k8s.io/dl/v0.33.0/kind-linux-${arch}" -o /tmp/nt548-kind
sudo install -m 0755 /tmp/nt548-kind /usr/local/bin/kind
kind version
```

## 3. Chuẩn bị cluster và kết nối Jenkins

```bash
cd /mnt/d/Nguyen/DEVOPS/Devops-Lab2
bash microservices/ci/setup-kind.sh
```

Script tạo cluster nếu chưa có, dùng `kindest/node:v1.35.0`, chờ control plane,
kết nối Jenkins vào network `kind`, lưu kubeconfig nội bộ ngoài workspace tại
`/var/jenkins_home/.kube/nt548`, rồi in danh sách nodes. Kubeconfig có quyền
admin của cluster lab; không commit vào Git hoặc đăng trong báo cáo.

Nếu Jenkins được recreate bởi Compose, chạy lại script này để nối lại network.
Nếu đã có cluster `nt548` với port mappings khác, không tự xóa cluster đang dùng;
kiểm tra cấu hình trước khi quyết định tạo lại.

Cluster dùng hai port **8083** (vote) và **8084** (result), tách với Docker Compose
app đang chạy ở 8080/8081. Dành đủ tài nguyên cho Jenkins, SonarQube và cluster;
có thể stop Compose app cũ nếu thiếu RAM. Không cần bật Kubernetes của Docker
Desktop vì ở đây dùng cluster kind riêng.

## 4. Push và chạy pipeline

Trước lần deploy đầu, cấp mật khẩu theo [DATABASE_SECRETS.md](DATABASE_SECRETS.md):
chạy `python microservices/ci/configure-db.py` từ gốc repo. Secret chỉ lưu local và
trên cluster, không nằm trong source/artifacts. Khi cần thay mật khẩu dùng
`--rotate` rồi rebuild/redeploy ngay; giữ nguyên dữ liệu PostgreSQL.

Review/commit các file thay đổi trong `microservices`, `.gitattributes` và
`.gitignore`; push nhánh `main` lên GitHub. File `.env` phải giữ local.
Jenkins job vẫn dùng Script Path `microservices/Jenkinsfile`, server
`sonarqube`, tool `sonar-scanner` và credential `sonarqube-token` như trước.
Build Now hoặc chờ polling. Pipeline dừng khi test/Gate/build/deploy thất bại.

Các image `nt548/vote`, `nt548/result`, `nt548/worker` có tag
`b<build-number>-<commit>`. kind load đưa đúng image vừa build vào node, và
manifest đặt `imagePullPolicy: IfNotPresent` để không kéo nhầm image upstream.
Database có PVC để giữ phiếu khi cập nhật deployment; xóa cluster sẽ mất dữ liệu.
Redis không lưu bền; đây là lab demo, chưa có bảo đảm chống mất phiếu khi Redis restart.
Database dùng mật khẩu runtime từ Secret `voting-db` và không expose ra host.

## 5. Xác nhận kết quả

Pipeline phải kết thúc `SUCCESS`, cả bảy stages đạt. Mở build → Artifacts để
xem test logs, manifest, danh sách resources và `smoke.txt`.
Integration test gửi một phiếu giả lập với voter ID theo tag build, rồi poll SQL
để xác nhận worker đã ghi phiếu. Nó cũng kiểm tra vote/result HTTP và nhận
Socket.IO scores từ result để xác nhận đọc DB; chưa kiểm thử trình duyệt tự động.
Mở trình duyệt để xác nhận UI:

- http://localhost:8083 — vote trên Kubernetes.
- http://localhost:8084 — result trên Kubernetes.

Xem cluster qua Jenkins container (chạy từ `microservices/ci`):

```bash
docker compose exec -e KUBECONFIG=/var/jenkins_home/.kube/nt548 jenkins \
  kubectl -n nt548-voting get pods,deploy,svc,pvc
```

## Nếu thất bại

- `fatal: not in a git directory` khi lấy Jenkinsfile, kèm `dubious ownership`
  khi kiểm tra Git cache: volume cũ thuộc user jenkins nhưng lab hiện chạy root.
  Dockerfile đã thêm safe.directory chỉ cho `/var/jenkins_home/caches/*` và
  `/var/jenkins_home/workspace/*`. Rebuild image Jenkins để giữ bản sửa sau recreate;
  không cần xóa job, credentials hoặc volume.

- Preflight không thấy cluster/kubeconfig: chạy lại `setup-kind.sh`.
- Connection refused tới API: Jenkins phải có network `kind` và kubeconfig
  `--internal`; không dùng API `127.0.0.1` của host trong container.
- ImagePullBackOff: xem stage kind load, image tag và events.
- Pod Pending: kiểm tra RAM/CPU và PVC; script deploy in events khi lỗi.
- Integration test lỗi: xem logs vote/worker/db; không bỏ test để deploy xanh.
- Sau rolling update, test chọn pod vote theo label `nt548-build` của đúng build
  và loại pod có deletionTimestamp. Service vote/result cũng trỏ tới build mới.
  HTTP smoke test retry tối đa 10 lần để chờ network cập nhật; lỗi kéo dài vẫn
  làm pipeline thất bại. Không dùng `exec deployment/vote` để tránh chọn pod cũ.
- Gate lỗi: xem SonarQube, không tắt Gate. Unit tests hiện chưa xuất coverage.

Worker vẫn giữ .NET 7 từ upstream, các dependency cũ có thể có cảnh báo bảo mật.
Node runtime result đã đổi từ 18 lên 22. Đây chưa phải cấu hình production đã
được harden; Trivy/Snyk và nâng dependency có thể làm ở phần bảo mật tùy chọn.

## Dọn dẹp

Dừng/disable job polling trước khi dọn để tránh pipeline triển khai lại.
`kind delete cluster --name nt548` xóa cluster lab và dữ liệu DB bên trong.
Giữ hoặc xóa image build của lab theo nhu cầu, không dùng Docker prune toàn máy.
Jenkins/SonarQube dừng bằng `docker compose down` trong `microservices/ci`,
không thêm `-v` nếu muốn giữ dữ liệu.

Tham khảo: [kind quick start](https://kind.sigs.k8s.io/docs/user/quick-start/),
[Jenkins Docker](https://www.jenkins.io/doc/book/installing/docker/).
