# Nội dung 2 — bước 1: triển khai hạ tầng bằng CloudFormation

Mục tiêu: tạo VPC, public/private subnets, route tables, Internet Gateway, NAT
Gateway và hai EC2 với security groups như bài 1. Chỉ làm phần CloudFormation
trước; CodeBuild, Taskcat và CodePipeline chưa được xác nhận chạy trên AWS.

Template: `cloudformation/template.yaml`. Stack và prefix tài nguyên dùng
`nt548-lab2-cfn`, phân biệt với Terraform `nt548-lab01`.
CloudFormation tạo bộ tài nguyên riêng, không tiếp quản tài nguyên Terraform.

## Cách 1: AWS Console

1. Start Learner Lab, chờ sẵn sàng rồi mở AWS Console.
2. Chọn region triển khai đã chọn.
3. Kiểm tra key pair `nt548-lab01-key` vẫn có trong EC2 → Key Pairs.
4. Vào **CloudFormation → Create stack → With new resources (standard)**.
5. Chọn **Choose an existing template → Upload a template file**, tải lên file
   `cloudformation/template.yaml`, bấm Next.
6. Stack name: **nt548-lab2-cfn**. Điền parameters:

| Parameter | Giá trị |
|---|---|
| ProjectName | `nt548-lab2-cfn` |
| AvailabilityZone | Mặc định là zone `a` của region triển khai |
| VpcCidr | `10.0.0.0/16` |
| PublicSubnetCidr | `10.0.1.0/24` |
| PrivateSubnetCidr | `10.0.2.0/24` |
| AllowedSshCidr | IP public hiện tại của bạn kèm `/32` |
| InstanceType | `t3.micro` |
| KeyName | `nt548-lab01-key` |
| AmiParameter | Giữ nguyên mặc định Amazon Linux 2023 |
| ExistingLambdaRoleArn | `arn:aws:iam::642241586213:role/LabRole` |

7. Configure stack options: có thể để phần IAM service role trống để dùng quyền
   phiên hiện tại. Không chọn tạo role mới. Giữ các tùy chọn khác mặc định.
8. Review: xác nhận parameters, nhất là **ExistingLambdaRoleArn** không được trống.
   Nếu giao diện yêu cầu acknowledge IAM capabilities thì đánh dấu, rồi Submit.
9. Mở tab **Events**, đợi stack **CREATE_COMPLETE**. NAT Gateway có thể cần vài phút.

Truyền `ExistingLambdaRoleArn` làm điều kiện tạo IAM role trong template thành
false. Lambda dùng LabRole có sẵn để khóa default security group của VPC.
Trust policy đã cung cấp có `lambda.amazonaws.com`, nhưng permissions và
`iam:PassRole` vẫn cần được môi trường Lab cho phép; chưa xác nhận bằng deploy.
Không bỏ trống parameter này vì tài khoản hiện tại không có `iam:CreateRole`.

## Cách 2: Linux/WSL và AWS CLI

Cần AWS CLI, Python, cfn-lint và credentials phiên Lab hợp lệ. Nếu dùng profile
`learner-lab`, export profile trước; nếu đã có AWS environment credentials hợp
lệ, có thể chạy trực tiếp script mà không export profile.

```bash
conda activate cfn-lab
# Nếu chưa có môi trường cfn-lab, dùng môi trường Conda của bạn và cài:
python -m pip install cfn-lint==1.61.0

export AWS_PROFILE=learner-lab
export AWS_DEFAULT_REGION=YOUR_AWS_REGION
aws sts get-caller-identity --region "$AWS_DEFAULT_REGION"

# Thay bằng IP public của bạn, không giữ chữ YOUR_PUBLIC_IP.
bash cloudformation/deploy-learner-lab.sh YOUR_PUBLIC_IP/32
```

Chạy tại thư mục gốc repo. Script lint, validate qua AWS, kiểm tra key pair, tạo
hoặc cập nhật stack, chờ deploy xong rồi in Outputs. Script lấy account ID từ
STS để xây ARN LabRole, không chứa AWS credentials.

## Kiểm tra và minh chứng

- Stack `nt548-lab2-cfn`: **CREATE_COMPLETE** (hoặc UPDATE_COMPLETE sau cập nhật).
- Tab **Resources**: các tài nguyên hoàn tất; **Outputs** có VPC/subnet/EC2 IDs và IP.
- VPC Console: public route `0.0.0.0/0` → IGW; private route → NAT Gateway.
- NAT Gateway: Available. EC2: hai instance Running và status checks đạt.
- Public SG: SSH từ IP `/32` của bạn. Private SG: SSH từ public SG.
- Default SG của VPC mới không có inbound/outbound rules.
- SSH public và private bằng key đã tải, theo ví dụ trong `cloudformation/README.md`.
- Chụp stack Events/Resources/Outputs, network, SG, EC2 và kết quả SSH làm báo cáo.

Chỉ sau khi các bước trên đạt mới xác nhận hoàn thành phần triển khai CloudFormation.
Điều này chưa hoàn thành toàn bộ nội dung 2 vì còn yêu cầu CodeBuild/Taskcat/CodePipeline.

## Nếu stack lỗi

Trong tab Events, tìm resource có CREATE_FAILED và đọc Status reason đầu tiên
gây lỗi. Gửi dòng đó để xử lý; các lỗi hủy do rollback thường là hệ quả.
Nếu stack đã ROLLBACK_COMPLETE, sửa nguyên nhân rồi xóa stack thất bại trước
khi tạo lại. Không xóa tài nguyên Terraform để sửa stack CloudFormation.
Nếu báo quota/budget, kiểm tra số EC2, NAT/EIP và VPC đang dùng trước khi chạy lại.

## Dọn dẹp

CloudFormation tạo thêm NAT/EC2/IP, tiêu tốn budget Lab. Sau khi lấy minh chứng,
chọn stack **nt548-lab2-cfn → Delete** và chờ DELETE_COMPLETE. Hoặc dùng CLI:

```bash
aws cloudformation delete-stack --stack-name nt548-lab2-cfn --region "$AWS_DEFAULT_REGION"
aws cloudformation wait stack-delete-complete --stack-name nt548-lab2-cfn --region "$AWS_DEFAULT_REGION"
```

Lambda CloudWatch log group có thể còn lại và cần dọn riêng. Tài nguyên Terraform
không thuộc stack này và được quản lý bằng Terraform.
