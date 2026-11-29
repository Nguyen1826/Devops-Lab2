# PostgreSQL passwords và cảnh báo GitGuardian

Source mẫu upstream từng chứa mật khẩu demo cố định trong connection strings,
Compose và Kubernetes YAML. Các giá trị đó đã được bỏ khỏi source hiện tại.
Result/worker đọc `POSTGRES_PASSWORD` tại runtime và không có fallback password.

## Cấp secret local

Ứng dụng Compose đọc `.env` tại `microservices/example-voting-app/.env`.
File này được gitignore và không được đưa vào Docker build context.
Kubernetes deployments dùng `secretKeyRef` tới Secret `voting-db`, key
`POSTGRES_PASSWORD`, trong namespace `nt548-voting`. Manifest và build artifacts
chỉ chứa tham chiếu, không chứa giá trị secret (kể cả base64).
Jenkins sử dụng Secret đã cấp trên cluster; không cần đưa mật khẩu vào Jenkinsfile.

Sau khi Jenkins đã kết nối cluster, chạy từ gốc repo trên máy local:

```bash
python microservices/ci/configure-db.py
```

Script tạo mật khẩu ngẫu nhiên nếu `.env` chưa có, tạo/cập nhật Kubernetes Secret
qua stdin và đổi mật khẩu của DB đang chạy bằng ALTER ROLE. Script không in mật
khẩu và giữ nguyên dữ liệu/volumes. Chạy `--rotate` để sinh mật khẩu mới kể cả khi
`.env` đã có giá trị:

```bash
python microservices/ci/configure-db.py --rotate
```

Nếu thao tác lỗi giữa chừng, giữ nguyên `.env` và chạy lại không có `--rotate`
để tiếp tục đồng bộ cùng một mật khẩu; không xóa `.env` hoặc sinh thêm giá trị
mới khi chưa xử lý xong các client.

Đây là thao tác thay đổi mật khẩu thật. Sau đó phải rebuild/redeploy clients ngay
để sử dụng secret mới. Với Compose:

```bash
docker compose -f microservices/example-voting-app/docker-compose.yml up -d --build result worker db
```

Với Kubernetes, chạy Jenkins pipeline dùng source đã sửa. Pipeline nạp image mới,
pod đọc Secret qua environment; resourceVersion của Secret được đưa vào pod
annotation để cập nhật pod khi secret đổi. Không cần xóa PVC hoặc database.
Không chỉ đổi POSTGRES_PASSWORD trong Compose: PostgreSQL volume đã có dữ liệu
không tự đổi mật khẩu SQL từ environment. Vì vậy script thực hiện ALTER ROLE.

Không chạy script này từ Jenkins Console hoặc commit `.env`. Không dùng lệnh in
`docker compose config`, `kubectl get secret -o yaml`, hoặc dump environment vào
log/báo cáo. Khi kiểm tra Compose, dùng `docker compose config --quiet`.

Kubernetes Secrets không đồng nghĩa mã hóa bảo mật mặc định: base64 chỉ là encoding,
cluster admin đọc được Secret. Môi trường production cần RBAC và bảo vệ etcd phù hợp.

## Các ví dụ upstream khác

`docker-compose.images.yml` đã đổi result/worker sang build source local có hỗ
trợ environment; không dùng lại image upstream có connection string cố định.
Docker Swarm example cần build trước các image `nt548/result:local` và
`nt548/worker:local`, đồng thời cấp biến môi trường khi deploy stack.
Kubernetes YAML upstream trong `k8s-specifications` cũng cần Secret `voting-db`
ở đúng namespace và các image local tương ứng; pipeline chính dùng render.py
với tag riêng, không dùng bộ YAML upstream này.

## Cảnh báo đã xuất hiện trên GitHub

Commit sửa source không tự xóa dữ liệu trong commit cũ hoặc tự đóng incident.
Đổi mật khẩu thật trước, xác nhận ứng dụng hoạt động với secret mới, rồi review
incident trên GitGuardian. Nếu cảnh báo chỉ giá trị demo upstream và đã vô hiệu
hóa trong các DB dùng nó, ghi rõ xử lý khi đánh dấu resolved. Nếu cảnh báo trỏ tới
secret khác, cần xử lý riêng, không suy đoán tất cả đều là giá trị demo.

Nếu cần loại secret khỏi toàn bộ lịch sử, phải phối hợp trước vì rewrite history
và force-push ảnh hưởng các bản clone. Chưa rewrite history hoặc force-push trong
bản sửa này. Các image/container cũ cũng có thể giữ giá trị demo; không push
những image cũ lên registry. Sau khi xác nhận bản mới hoạt động, có thể dọn riêng
image cũ không còn dùng.

Tham khảo: [GitHub xử lý secret đã commit](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository),
[Kubernetes Secrets](https://kubernetes.io/docs/concepts/configuration/secret/).
