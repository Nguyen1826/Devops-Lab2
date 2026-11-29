# Kết quả nội dung 1 — Terraform và GitHub Actions

File này ghi lại nội dung 1 của Bài thực hành 2: tái sử dụng hạ tầng bài 1,
triển khai bằng Terraform, tự động hóa với GitHub Actions và tích hợp Checkov.
Tên tài nguyên vẫn dùng tiền tố `nt548-lab01` theo cấu hình hiện tại.

## Trạng thái đã xác nhận

- Người thực hiện đã chạy local: `Success! The configuration is valid.`
- Checkov local: **Passed checks: 51, Failed checks: 0, Skipped checks: 6**.
- Log Actions đã xác nhận tạo bucket `nt548-tfstate-642241586213-1474032739`.
- Người thực hiện đã tạo và tải private key của key pair dùng cho EC2.
- Chưa có log `Apply complete!`, kết quả kiểm tra AWS hoặc SSH được lưu trong
  cuộc trao đổi. Các mục bên dưới là kết quả dự kiến và hướng dẫn xác nhận,
  không phải chứng nhận triển khai đã thành công.

## Sau khi chạy thành công sẽ có gì?

Region: **us-east-1**; Availability Zone: **us-east-1a**.

| Thành phần | Cấu hình và vai trò |
|---|---|
| VPC | `nt548-lab01-vpc`, CIDR `10.0.0.0/16`, bật DNS |
| Public subnet | `10.0.1.0/24`, chứa EC2 public và NAT Gateway |
| Private subnet | `10.0.2.0/24`, chứa EC2 private |
| Internet Gateway | Kết nối VPC với Internet |
| Public route table | Route `0.0.0.0/0` tới Internet Gateway, gắn public subnet |
| Private route table | Route `0.0.0.0/0` tới NAT Gateway, gắn private subnet |
| NAT Gateway và Elastic IP | Cho EC2 private chủ động truy cập Internet |
| Public security group | Cho SSH TCP/22 từ `allowed_ssh_cidr` trong `terraform/main.tf` |
| Private security group | Cho SSH TCP/22 từ public security group |
| Default security group | Xóa toàn bộ ingress và egress mặc định |
| EC2 public | Amazon Linux 2023, `t3.micro`, có public IP để SSH |
| EC2 private | Amazon Linux 2023, `t3.micro`, không có public IP |
| Cấu hình cả hai EC2 | Root disk 8 GiB gp3 mã hóa, IMDSv2, detailed monitoring |
| Instance profile | Dùng lại `LabInstanceProfile` của Learner Lab, không tạo IAM role mới |
| S3 state bucket | Lưu `lab2/terraform.tfstate`, bật versioning, mã hóa và chặn public access |

Key pair `nt548-lab01-key` phải tồn tại trước triển khai. File `.pem` được giữ
trên máy cá nhân để SSH, không đưa lên GitHub. Bucket state được workflow tạo
ngoài Terraform stack nên không bị xóa bởi `terraform destroy`.

## GitHub Actions thực hiện những bước nào?

Khi push thay đổi trong `terraform/**` hoặc file workflow lên `main`, hoặc chạy
workflow thủ công trên `main`:

1. Checkout source và cài Terraform 1.14.0.
2. Kiểm tra định dạng Terraform, init không backend và validate.
3. Chạy Checkov; có failed check thì dừng triển khai.
4. Chuẩn bị bucket state, kiểm tra key pair và instance profile.
5. Init S3 backend, chạy plan và lưu `tfplan`.
6. Apply đúng plan vừa tạo, sau đó in outputs.

Pull request chỉ chạy định dạng, validate và Checkov; không apply.
Workflow dùng khóa state S3 và không chạy đồng thời nhiều lần triển khai.
Credentials lấy từ ba GitHub Secrets `AWS_ACCESS_KEY_ID`,
`AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`; phải cập nhật khi phiên Lab hết hạn.

## Kiểm tra sau triển khai

- [ ] GitHub Actions: tất cả bước xanh, Terraform apply có dòng `Apply complete!`.
- [ ] EC2: hai instance `Running` và status checks đạt.
- [ ] VPC: có đủ subnet, Internet Gateway, route tables và route đúng như bảng trên.
- [ ] NAT Gateway: trạng thái `Available`.
- [ ] Security groups: SSH public giới hạn đúng IP hiện tại; SSH private chỉ từ public SG.
- [ ] SSH vào public và từ đó truy cập được private.
- [ ] EC2 private truy cập Internet qua NAT.

Trong Actions → lần chạy thành công → **Deployment outputs**, ghi lại:

| Output | Giá trị thực tế |
|---|---|
| `vpc_id` | Chưa ghi nhận |
| `public_subnet_id` | Chưa ghi nhận |
| `private_subnet_id` | Chưa ghi nhận |
| `public_ec2_id` | Chưa ghi nhận |
| `private_ec2_id` | Chưa ghi nhận |
| `public_ec2_ip` | Chưa ghi nhận |
| `private_ec2_ip` | Chưa ghi nhận |
| `ec2_ami_id` | Chưa ghi nhận |

Ví dụ kiểm tra SSH trên Linux/WSL, thay đường dẫn và IP thực tế:

```bash
chmod 400 /path/to/nt548-lab01-key.pem
ssh -i /path/to/nt548-lab01-key.pem ec2-user@PUBLIC_IP
```

Từ terminal local, dùng public EC2 làm điểm trung chuyển để vào private:

```bash
ssh -i /path/to/nt548-lab01-key.pem \
  -o 'ProxyCommand=ssh -i /path/to/nt548-lab01-key.pem -W %h:%p ec2-user@PUBLIC_IP' \
  ec2-user@PRIVATE_IP
```

Trong EC2 private, `curl -I https://aws.amazon.com` để kiểm tra kết nối HTTPS ra ngoài.
Hai EC2 chưa cài web server; bài này tạo hạ tầng, chưa triển khai ứng dụng.

## Minh chứng dùng cho báo cáo

Lưu ảnh workflow thành công, kết quả Checkov, Deployment outputs, hai EC2,
VPC/subnet/routes/NAT/security groups và kết quả SSH. Ghi link repo và commit
triển khai. Không đưa credentials hoặc nội dung private key vào báo cáo.

Sáu Checkov checks được skip có lý do trong code và README: public IP phục vụ
bastion; SSH private giới hạn bằng SG; hai SG gắn EC2 qua module; default SG
được khóa qua module; Flow Logs chưa bật trong phạm vi lab. **Skipped không có
nghĩa là passed**; cần nêu rõ giới hạn này khi báo cáo.

## Dọn dẹp

EC2, NAT Gateway và địa chỉ IPv4 có thể phát sinh phí/budget trong Lab. Khi làm
xong, cấu hình credentials local hợp lệ và dùng đúng bucket state trước khi xóa:

```bash
terraform -chdir=terraform init -reconfigure \
  -backend-config="bucket=nt548-tfstate-642241586213-1474032739"
terraform -chdir=terraform destroy
```

Đọc plan xóa rồi mới xác nhận. Giữ bucket state đến khi xác nhận dọn dẹp xong.
CloudFormation ở nội dung 2 tạo một bộ hạ tầng riêng và phải dọn bằng CloudFormation.
