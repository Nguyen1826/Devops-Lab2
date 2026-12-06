# NT548 — Bài thực hành 2

Repo triển khai ba nội dung: Terraform/GitHub Actions, CloudFormation/AWS CI/CD,
và microservices/Jenkins/SonarQube/Trivy/Docker/Kubernetes.

**Các lệnh dưới đây chạy trong Linux/WSL, từ thư mục gốc repo**, trừ khi có ghi khác.
Không đưa AWS keys, Sonar token, `.env`, `.pem`, Terraform state hoặc kubeconfig lên Git.

## 1. Tình trạng đã kiểm tra

Đối chiếu GitHub ngày **2026-12-06**: `origin/main` ở commit `1d65080`.
Nhánh này có pipeline Jenkins build/test/deploy Kubernetes nhưng **chưa có stage
Trivy và chưa có `microservices/ci/security.sh`**. Source Trivy đang có local,
cần commit/push trước khi chạy kiểm thử từ GitHub. Không đồng nhất code local
với code đã được Jenkins checkout từ remote.

| Nội dung | Đã có | Cần xác nhận khi test lại |
|---|---|---|
| 1 | Terraform modules, Checkov, workflow plan/apply, S3 state | Actions thành công trên đúng tài khoản đang sử dụng, AWS resources và SSH |
| 2 | Template hạ tầng; từng CREATE_COMPLETE trong Academy; CodeBuild/Taskcat/pipeline templates | Deploy trên tài khoản AWS mới; Source/Test/Deploy đều Succeeded |
| 3 | App Compose hoạt động; Jenkins/SonarQube đạt; build/test/deploy kind đã chạy | Chạy Jenkinsfile mới sau khi push Trivy, lưu báo cáo security và kiểm tra UI |

Kết quả Trivy local ngày 2026-11-29: findings chặn deploy giảm **85 → 0** sau
cập nhật. Vẫn còn HIGH/CRITICAL chưa có bản vá trong báo cáo. Đây là snapshot,
không bảo đảm kết quả giữ nguyên khi CVE database thay đổi.

## 2. Cấu trúc repo

| Đường dẫn | Nội dung |
|---|---|
| `terraform/` | Network, routing, NAT, security, compute |
| `.github/workflows/terraform.yml` | Terraform CI/CD và Checkov |
| `cloudformation/template.yaml` | Hạ tầng tương đương bài 1 |
| `cloudformation/bootstrap-roles.yaml` | Tạo service roles và EC2 instance profile cho AWS cá nhân |
| `cloudformation/pipeline.yaml` | CodeCommit → CodeBuild → CloudFormation |
| `cloudformation/buildspec.yml` | cfn-lint và Taskcat |
| `cloudformation/deploy-personal.sh` | Tạo roles và pipeline trên tài khoản mới |
| `microservices/example-voting-app/` | Docker Example Voting App, giữ license upstream |
| `microservices/Jenkinsfile` | Pipeline nội dung 3 |
| `microservices/ci/` | Jenkins/SonarQube, scripts test/deploy/scan, hướng dẫn |
| `microservices/k8s/` | kind cluster và manifest generator |

## 3. Chuẩn bị tài khoản AWS cá nhân mới

Tài khoản này độc lập với AWS Academy: repo CodeCommit, key pair, roles, state
và tài nguyên cũ không tự xuất hiện trong tài khoản mới. Dùng region **us-east-1**.

### 3.1. Lấy Access key và Secret access key

1. Mở AWS Console → **IAM → Users**.
2. Tạo/chọn IAM user dùng triển khai lab, ví dụ `nt548-deployer`.
3. Tại user → **Security credentials → Access keys → Create access key**.
4. Chọn **Command Line Interface (CLI)** và hoàn tất.
5. Lưu **Access key ID** và **Secret access key** ở nơi riêng. Secret chỉ hiện
   một lần; nếu mất thì tạo bộ mới, không thể xem lại secret cũ.

Không tạo access key cho root. Tạo key không tự cấp quyền: IAM user phải được
quản trị viên tài khoản cấp các quyền cần thiết cho thao tác triển khai. Tạo
bootstrap stack bên dưới cần quyền CloudFormation và quản lý IAM roles/policies/
instance profile; tạo pipeline cần CodeBuild, CodePipeline, S3 và iam:PassRole.
Các role của pipeline được template bootstrap cấp riêng, không dùng AWS keys
làm environment variables trong CodeBuild.

Tài liệu: [AWS CLI với IAM credentials](https://docs.aws.amazon.com/cli/latest/userguide/cli-authentication-user.html).

### 3.2. Cấu hình AWS CLI trong WSL

Cần AWS CLI v2 (`aws --version`). Nhập key vào prompt, không dán vào source:

```bash
aws configure --profile lab2
# AWS Access Key ID: nhập key ID của IAM user
# AWS Secret Access Key: nhập secret key
# Default region name: us-east-1
# Default output format: json

# Loại credentials Academy còn nằm trong shell hiện tại.
unset AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN AWS_SECURITY_TOKEN
export AWS_PROFILE=lab2
export AWS_DEFAULT_REGION=us-east-1
aws sts get-caller-identity
```

Kiểm tra Account là tài khoản mới, không phải Academy `642241586213`.
Access key dài hạn của IAM user không dùng AWS_SESSION_TOKEN. Với credentials
STS/SSO tạm thời, phải dùng token đúng của chính phiên đó.

### 3.3. Lưu credentials vào GitHub Actions Secrets

GitHub repo → **Settings → Secrets and variables → Actions → Repository secrets**:

| Secret | Giá trị |
|---|---|
| `AWS_ACCESS_KEY_ID` | Access key ID mới |
| `AWS_SECRET_ACCESS_KEY` | Secret access key mới |

**Xóa `AWS_SESSION_TOKEN` Academy cũ** nếu đang chuyển sang key dài hạn IAM user.
Không commit `.aws/credentials`, CSV chứa keys hoặc đưa keys vào workflow YAML.
Đối với sử dụng lâu dài, nên chuyển GitHub Actions sang OIDC; workflow lab hiện
vẫn dùng hai secrets trên. Không cần gửi credentials lên chat.

### 3.4. Key pair EC2 và credit

Trong **EC2 → Key Pairs**, tại us-east-1, tạo RSA key pair **nt548-lab01-key** và
lưu file `.pem` local. Đây là SSH key, khác với AWS_SECRET_ACCESS_KEY.
Sửa `allowed_ssh_cidr` trong `terraform/main.tf` thành IP public hiện tại + `/32`.

Kiểm tra **Billing → Free Tier/Credits** và plan thực tế. Có $100 credit không
có nghĩa mọi dịch vụ đều được cấp quyền hoặc miễn phí không giới hạn. Free plan
có thể hạn chế dịch vụ; nếu AWS yêu cầu đổi plan, đọc điều kiện trước khi đổi.
EC2, NAT Gateway, IPv4, build và storage đều có thể tiêu tốn credit/chi phí.
Nên test nội dung 1 và 2 lần lượt rồi dọn, tránh chạy nhiều bộ EC2/NAT song song
hoặc vượt quota vCPU của tài khoản mới.

[AWS Free Tier plans](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html).

## 4. Đưa bản code mới lên GitHub

Tại repo đang có thay đổi local:

```bash
git add .gitattributes .gitignore README.md cloudformation microservices
git status
# Kiểm tra không có .env, .pem, keys, state, kubeconfig hoặc PDF không liên quan.
git commit -m "Document full lab retest and add Trivy security scanning"
git push origin main
```

Không dùng `git add .` nếu repo còn tài liệu riêng không liên quan.
Sau push, kiểm tra trên GitHub có `microservices/ci/security.sh` và stage
`Trivy Security Scan` trong `microservices/Jenkinsfile`.

## 5. Test nội dung 1 — Terraform + GitHub Actions + Checkov

### 5.1. Instance profile cho tài khoản cá nhân

Terraform hiện đọc instance profile **LabInstanceProfile** vốn có sẵn trong
Academy. Trên tài khoản mới, tạo bằng bootstrap stack (chỉ chạy khi chưa có
profile này; không chạy template này để sửa role Academy):

```bash
aws cloudformation deploy \
  --template-file cloudformation/bootstrap-roles.yaml \
  --stack-name nt548-lab2-roles \
  --capabilities CAPABILITY_NAMED_IAM \
  --region us-east-1
```

Template tạo các service roles cho nội dung 2 và EC2 instance profile dùng cho
Terraform. Quyền IAM là cấu hình lab, cần review trước khi dùng ngoài lab.

### 5.2. Kiểm tra local

Cần Terraform >=1.10; CI dùng 1.14.0. Dùng môi trường Conda riêng cho tools:

```bash
terraform -chdir=terraform fmt -check -recursive
terraform -chdir=terraform init -backend=false
terraform -chdir=terraform validate

conda create -n nt548-tools python=3.12 -y
conda activate nt548-tools
python -m pip install checkov -r cloudformation/requirements-ci.txt
checkov -d terraform --framework terraform
```

Không xem skipped checks là passed: các ngoại lệ Checkov có lý do tại resource
(public bastion IP, SG references giữa module, default SG, Flow Logs chưa bật).

### 5.3. Chạy Actions và kiểm tra AWS

Sau khi cập nhật secrets, key pair và SSH CIDR, mở **Actions → Terraform CI and
 deploy → Run workflow → main**. Hoặc push thay đổi Terraform/workflow lên main.

Workflow: fmt → init/validate → Checkov → chuẩn bị S3 backend → plan → apply → outputs.
Bucket: `nt548-tfstate-<ACCOUNT_ID_MOI>-<GITHUB_REPOSITORY_ID>`, state key
`lab2/terraform.tfstate`, bật versioning, mã hóa, block public access và locking.

Kỳ vọng: workflow xanh, `Apply complete!`, hai EC2 Running/status checks đạt,
NAT Available, public route tới IGW, private route tới NAT. Lấy IP từ Outputs,
SSH public rồi private theo ví dụ mục 7. Chụp kết quả làm minh chứng.

**Không dùng state Academy để apply tài khoản mới.** CI runner checkout sạch nên
không lấy state local. Nếu cần plan/destroy local, dùng checkout sạch riêng của
repo và init đúng bucket mới; không copy `.terraform/`, `*.tfstate` hoặc tfplan cũ.

## 6. Test nội dung 2 — CloudFormation + CodeCommit/CodeBuild/Taskcat/CodePipeline

CodeCommit đã mở lại cho tài khoản mới theo [thông báo AWS](https://aws.amazon.com/blogs/devops/aws-codecommit-returns-to-general-availability/).
Khả năng dùng dịch vụ/quyền IAM của tài khoản và plan vẫn phải kiểm tra thực tế.

### 6.1. Tạo repo CodeCommit ở tài khoản mới

Nếu chưa có repo:

```bash
aws codecommit create-repository --repository-name nt548-lab --region us-east-1
```

Đưa nhánh main đã commit vào CodeCommit. Nếu đã có remote `codecommit`, kiểm tra
URL bằng `git remote -v`, không add lại trùng tên:

```bash
git remote add codecommit https://git-codecommit.us-east-1.amazonaws.com/v1/repos/nt548-lab

git -c credential.helper= \
  -c 'credential.helper=!aws --profile lab2 codecommit credential-helper $@' \
  -c credential.UseHttpPath=true push codecommit main
```

Cùng URL repo name nhưng credentials xác định tài khoản; repo Academy không tự
chuyển sang tài khoản mới. Không dùng AWS keys làm GitHub password.

### 6.2. Lint rồi tạo pipeline

```bash
cfn-lint cloudformation/template.yaml cloudformation/pipeline.yaml cloudformation/bootstrap-roles.yaml

# Thay YOUR_PUBLIC_IP bằng IP thật, giữ /32.
bash cloudformation/deploy-personal.sh YOUR_PUBLIC_IP/32
```

Script kiểm tra credentials/repo/branch/key pair, tạo hoặc cập nhật
`nt548-lab2-roles`, đọc các ARN từ Outputs rồi tạo `nt548-lab2-pipeline`.
Không dùng LabRole hardcode từ Academy. Bootstrap không tạo access key.

Các role được tạo có trust riêng cho CodePipeline, CodeBuild, CloudFormation và
Lambda. Deployment permissions gồm các hành động quản lý hạ tầng EC2/VPC, Lambda,
SSM AMI và pass đúng Lambda role. Một số EC2 actions dùng Resource `*` vì tài
nguyên được cấp ID động; đây là role lab, không phải policy production tối thiểu.
Phạm vi bucket/build project dựa trên prefix **nt548-lab2-**, nên giữ stack names
trong hướng dẫn hoặc chỉnh policy khi đổi tên.

### 6.3. Luồng tự động và tiêu chí đạt

1. **Source:** đọc `nt548-lab`, nhánh main từ CodeCommit.
2. **Test:** CodeBuild chạy cfn-lint và **Taskcat test run**. Taskcat tạo stack
   thử thật với hai EC2 và NAT rồi xóa, không chỉ lint cú pháp.
3. **Deploy:** dùng artifact template/parameters tạo stack **nt548-lab2-cfn**.

Nếu đã tạo stack CloudFormation thủ công trong cùng tài khoản, dọn/kiểm tra nó
trước khi chạy Taskcat để tránh nhân đôi hạ tầng và vượt quota. Đừng áp role mới
lên một stack thuộc tài khoản khác. Stack Academy CREATE_COMPLETE không chứng
minh pipeline trên tài khoản mới thành công.

Tiêu chí hoàn thành: Source/Test/Deploy đều **Succeeded**, Taskcat test và cleanup
đạt, stack chính CREATE_COMPLETE/UPDATE_COMPLETE, network/EC2/SSH hoạt động.
Thay một tag, commit/push CodeCommit lần nữa để chứng minh pipeline tự chạy update.

Mở CodeBuild → Build history → logs nếu Test lỗi; mở CloudFormation Events nếu
Deploy lỗi. Taskcat bị hủy/timeout có thể để lại stack test, cần kiểm tra và dọn.
Hướng dẫn [pipeline cũ cho existing roles](cloudformation/PIPELINE_HUONG_DAN.md) và
[deploy thủ công Academy](cloudformation/TRIEN_KHAI_LEARNER_LAB.md) chỉ dùng đúng
môi trường tương ứng; tài khoản cá nhân ưu tiên quy trình trong README này.

## 7. Kiểm tra SSH cho nội dung 1/2

Lấy PUBLIC_IP/PRIVATE_IP từ Terraform Outputs hoặc CloudFormation Outputs:

```bash
chmod 400 /path/to/nt548-lab01-key.pem
ssh -i /path/to/nt548-lab01-key.pem ec2-user@PUBLIC_IP

ssh -i /path/to/nt548-lab01-key.pem \
  -o 'ProxyCommand=ssh -i /path/to/nt548-lab01-key.pem -W %h:%p ec2-user@PUBLIC_IP' \
  ec2-user@PRIVATE_IP
```

Trong private EC2, thử `curl -I https://aws.amazon.com` để kiểm tra đường ra NAT.
Hai EC2 chưa cài ứng dụng web; ứng dụng nội dung 3 chạy local riêng.

## 8. Test nội dung 3 — microservices local

AWS không cần bật để chạy nội dung này. Cần Docker Desktop chạy, WSL integration,
đủ RAM/disk, network để tải image/CVE DB. Hướng dẫn chi tiết tại
[ci/README.md](microservices/ci/README.md), [BUILD_DEPLOY.md](microservices/ci/BUILD_DEPLOY.md)
và [DATABASE_SECRETS.md](microservices/ci/DATABASE_SECRETS.md).

### 8.1. Khởi động Jenkins/SonarQube và kind

```bash
cd microservices/ci
# Chỉ lần đầu: cp .env.example .env, đặt SONAR_DB_PASSWORD ngẫu nhiên trong .env.
sudo sysctl -w vm.max_map_count=524288
docker compose up -d --build
docker compose ps
cd ../..

# Cần kind v0.33.0 trong WSL; xem BUILD_DEPLOY.md nếu chưa cài.
bash microservices/ci/setup-kind.sh
python microservices/ci/configure-db.py
```

Nếu secret/DB đang có và hoạt động, không dùng `--rotate` khi chỉ test lại.
Không xóa `.env` hoặc volumes. Với Docker Desktop nếu kernel setting không áp
vào backend, xem lệnh PowerShell trong ci/README.md.

- Jenkins: http://localhost:8082 — cấu hình đã có giữ trong volume.
- SonarQube: http://localhost:9000 — server name `sonarqube`, project `nt548-voting-app`.
- Jenkins scanner tool name `sonar-scanner`, credential ID `sonarqube-token`.
- Webhook: `http://jenkins:8080/sonarqube-webhook/`; xem ci/README.md nếu chặn URL nội bộ.

Jenkins lab mount Docker socket và chạy root, có quyền điều khiển host Docker.
Chỉ chạy source đáng tin trên máy local; không mở Jenkins này cho PR không đáng tin.

### 8.2. Chạy lại job Jenkins

Job `nt548-voting-app` dùng SCM GitHub, branch `*/main`, Script Path
**microservices/Jenkinsfile**. Bấm Build Now sau khi source mới đã push.

Tám stages cần đạt:

```text
Checkout → Preflight → Tests → SonarQube Analysis → Quality Gate
         → Build Docker Images → Trivy Security Scan → Deploy and Integration Test
```

Unit tests: ba vote, ba result và bốn security-policy tests. SonarQube quét
Python/Node.js, chưa quét worker bằng SonarScanner for .NET; worker được build
và integration-test. Nếu Quality Gate đỏ, xem điều kiện Failed trong SonarQube,
không đổi AWS secrets hoặc tắt Gate.

Trivy quét ba image đúng tag, chặn HIGH/CRITICAL có FixedVersion và OS EOSL;
scanner lỗi cũng chặn deploy. Findings chưa có bản vá vẫn nằm trong báo cáo.
Artifacts → `microservices/reports/security/` có ba JSON và summary.
Xem [SECURITY.md](microservices/ci/SECURITY.md) để đọc đúng phạm vi/giới hạn.

### 8.3. Kubernetes và UI

```bash
cd microservices/ci
docker compose exec -e KUBECONFIG=/var/jenkins_home/.kube/nt548 jenkins kubectl get nodes
docker compose exec -e KUBECONFIG=/var/jenkins_home/.kube/nt548 jenkins kubectl -n nt548-voting get pods,deploy,svc,pvc
cd ../..
```

Node nt548-control-plane Ready; năm pod db/redis/vote/result/worker Running 1/1.
Mở vote **http://localhost:8083**, result **http://localhost:8084**, bỏ phiếu và
kiểm tra cập nhật. Integration test tự kiểm tra HTTP, phiếu ghi tới PostgreSQL
qua Redis/worker và result phát Socket.IO scores.

Nếu cần chạy Compose app riêng (không phải Kubernetes), sau khi cấu hình DB secret:

```bash
cd microservices/example-voting-app
docker compose up -d --build
docker compose ps
```

Compose UI dùng 8080/8081. Không dùng ảnh Compose để thay minh chứng Kubernetes.
Các image mới dùng worker .NET 10, result non-root/port nội bộ 4000; đừng kéo lại
image upstream cũ có connection string/password cố định.

## 9. Minh chứng và dọn dẹp

| Nội dung | Minh chứng |
|---|---|
| 1 | Actions xanh, Checkov, apply outputs, AWS network/EC2/SG và SSH |
| 2 | CodeCommit commit, ba stages Succeeded, CodeBuild cfn-lint/Taskcat logs, stack Outputs/Resources và SSH |
| 3 | Jenkins tám stages xanh, SonarQube Gate, Trivy summary/artifacts, năm pod Running, vote/result cập nhật |

Dọn bằng đúng công cụ sở hữu tài nguyên. Với tài khoản AWS mới, export đúng
AWS_PROFILE và kiểm tra `aws sts get-caller-identity` trước khi dọn.

- **Terraform:** trong checkout sạch, init đúng bucket state mới rồi
  `terraform -chdir=terraform destroy`. Giữ S3 state tới khi xác nhận dọn xong.
- **CloudFormation:** dừng pipeline execution trước; xóa `nt548-lab2-cfn`, các
  Taskcat test stacks còn sót, rồi `nt548-lab2-pipeline`. Bucket artifacts Retain
  và Lambda/CodeBuild log groups có thể cần dọn riêng sau khi lưu minh chứng.
- Chỉ xóa `nt548-lab2-roles` sau khi cả Terraform/CloudFormation đã dọn và không
  còn EC2 dùng profile. Có thể giữ CodeCommit source để nộp; không cần xóa source.
- **Local:** disable Jenkins polling trước khi dọn; `kind delete cluster --name nt548`
  xóa cluster và dữ liệu DB. Trong `microservices/ci`, `docker compose down` giữ
  volumes. Không thêm `-v` nếu còn cần tài khoản, credentials và dữ liệu.

Chưa xác nhận triển khai tài khoản AWS mới trong phiên sửa README này: người
thực hiện cần cấu hình credentials và chạy các bước trên. Credit không thay thế
permissions, quotas hoặc kết quả kiểm thử thực tế.
