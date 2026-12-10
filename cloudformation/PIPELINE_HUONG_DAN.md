# Nội dung 2: CodeCommit → CodeBuild → CloudFormation

Source repo: `https://git-codecommit.${AWS_DEFAULT_REGION}.amazonaws.com/v1/repos/nt548-lab`.
Thực hiện tại `AWS_DEFAULT_REGION`. Các lệnh dưới đây dành cho Linux/WSL, tại thư mục gốc repo.

## 1. Điều kiện về quyền của Learner Lab

Pipeline dùng các role đã tồn tại, không tự tạo hoặc sửa IAM role:

| Tham số | Trust principal cần có | Quyền sử dụng cần có |
|---|---|---|
| `PipelineRoleArn` | `codepipeline.amazonaws.com` | Đọc CodeCommit, dùng artifact S3, chạy CodeBuild, thao tác CloudFormation và pass deployment role |
| `BuildRoleArn` | `codebuild.amazonaws.com` | Log CloudWatch, đọc/ghi artifact S3, tạo/kiểm tra/xóa CloudFormation test stacks, các tài nguyên EC2/VPC/Lambda, đọc SSM AMI và pass Lambda role |
| `CloudFormationRoleArn` | `cloudformation.amazonaws.com` | Tạo/cập nhật/xóa hạ tầng VPC/EC2/Lambda, đọc SSM AMI và pass Lambda role |
| `LambdaRoleArn` | `lambda.amazonaws.com` | Log CloudWatch, describe SG, revoke ingress/egress và tạo tags cho default SG |

Người tạo pipeline cũng cần quyền tạo CodeBuild/CodePipeline/S3/CloudFormation và
`iam:PassRole` tương ứng. ARN có dạng `arn:aws:iam::<account>:role/<name>`.
Một role có thể dùng cho nhiều vị trí chỉ khi trust policy và permissions thực sự
cho phép. Không mặc định `LabRole` có mọi quyền/trust kể trên.

Nếu Lab chặn IAM hoặc không có role phù hợp, dừng ở bước xác nhận quyền và nhờ
giảng viên hỗ trợ. Không dùng AWS credentials cá nhân làm environment variables
cho CodeBuild thay cho service role.

## 2. Kiểm tra local

```bash
conda create -n cfn-lab python=3.12 -y
conda activate cfn-lab
python -m pip install -r cloudformation/requirements-ci.txt
cfn-lint cloudformation/template.yaml cloudformation/pipeline.yaml
```

Không có lỗi và exit code 0 là đạt lint. Lint không tạo tài nguyên AWS.
Taskcat là kiểm thử triển khai thật, không phải chỉ kiểm tra cú pháp.

## 3. Đưa code sang CodeCommit

Cài AWS CLI và cấu hình profile `learner-lab` bằng bộ credentials hiện tại trong
AWS Details của Learner Lab, bao gồm session token. Không commit credentials.

```bash
export AWS_DEFAULT_REGION=YOUR_AWS_REGION
aws sts get-caller-identity --profile learner-lab --region "$AWS_DEFAULT_REGION"
git remote -v
git remote add codecommit https://git-codecommit.${AWS_DEFAULT_REGION}.amazonaws.com/v1/repos/nt548-lab
```

Chỉ `git remote add` nếu remote `codecommit` chưa tồn tại. Commit các file cấu
hình mới sau khi review, rồi push nhánh `main` với credential helper của AWS CLI:

```bash
git -c credential.helper= \
  -c 'credential.helper=!aws --profile learner-lab codecommit credential-helper $@' \
  -c credential.UseHttpPath=true push codecommit main
```

Giữ remote GitHub hiện tại để nộp bài. Push GitHub không tự cập nhật CodeCommit;
cần push sang remote `codecommit` để pipeline nội dung 2 nhận thay đổi.

## 4. Tạo pipeline

Key pair `nt548-lab01-key` phải tồn tại ở `AWS_DEFAULT_REGION`. Xác nhận đủ quota cho
Terraform hiện có, stack Taskcat tạm thời và stack CloudFormation chính. Taskcat
và CloudFormation tạo thêm VPC, NAT Gateway và EC2, tiêu tốn budget Lab.

Thay IP và bốn role ARN bằng giá trị đã được xác nhận ở bước 1:

```bash
aws cloudformation deploy \
  --template-file cloudformation/pipeline.yaml \
  --stack-name nt548-lab2-pipeline \
  --parameter-overrides \
    RepositoryName=nt548-lab BranchName=main \
    AllowedSshCidr=YOUR_PUBLIC_IP/32 \
    PipelineRoleArn=arn:aws:iam::ACCOUNT:role/PIPELINE_ROLE \
    BuildRoleArn=arn:aws:iam::ACCOUNT:role/BUILD_ROLE \
    CloudFormationRoleArn=arn:aws:iam::ACCOUNT:role/CFN_ROLE \
    LambdaRoleArn=arn:aws:iam::ACCOUNT:role/LAMBDA_ROLE \
  --profile learner-lab --region "$AWS_DEFAULT_REGION"
```

Lệnh này tạo pipeline, bucket artifacts và CodeBuild project. Sau khi được tạo,
pipeline có thể chạy ngay; không cần deploy template hạ tầng thủ công.
Pipeline polling nhánh `main` của CodeCommit để tự nhận các commit tiếp theo.

## 5. Pipeline chạy gì?

1. **Source**: lấy code từ `nt548-lab`, nhánh `main`.
2. **Test**: CodeBuild cài tools theo `requirements-ci.txt`, chạy cfn-lint,
   sinh `.taskcat.yml` và `cloudformation/parameters.json` từ environment.
   Taskcat tạo stack thử nghiệm tại `AWS_DEFAULT_REGION` với prefix `nt548-lab2-test`,
   kiểm tra triển khai, rồi dọn stack. Nếu test lỗi, pipeline không deploy.
3. **Deploy**: CloudFormation action dùng template và parameters trong BuildOutput
   để tạo/cập nhật stack `nt548-lab2-cfn`, prefix tài nguyên `nt548-lab2-cfn`.

CodeBuild có timeout 90 phút. Khi build bị hủy/timeout, kiểm tra CloudFormation
và dọn các Taskcat stack còn sót. Báo cáo Taskcat nằm trong `taskcat_outputs/`
và được đưa vào build artifact khi có sẵn.

## 6. Kết quả và minh chứng

- CodePipeline: Source, Test, Deploy đều `Succeeded`.
- CodeBuild logs: cfn-lint đạt; Taskcat test đạt và dọn stack test.
- CloudFormation: `nt548-lab2-cfn` đạt `CREATE_COMPLETE` hoặc `UPDATE_COMPLETE`.
- Kiểm tra VPC, hai subnet, routes, IGW, NAT, SG và hai EC2; kiểm tra SSH như
  hướng dẫn trong README CloudFormation, lấy IP từ Outputs của stack.
- Đổi một tag, commit và push CodeCommit; chụp pipeline tự chạy cập nhật stack.
- Lưu ảnh, log và link GitHub cho báo cáo; không đưa credentials/private key vào đó.

## 7. Dọn dẹp

Dừng pipeline execution trước khi xóa để tránh tạo lại tài nguyên. Xóa stack
`nt548-lab2-cfn` trước, đợi xong rồi xóa `nt548-lab2-pipeline`. Kiểm tra test stacks
và Lambda log groups còn sót. Bucket artifacts được Retain, cần dọn riêng sau
khi chắc chắn không còn cần artifacts/báo cáo. Terraform ở nội dung 1 được quản
lý và dọn riêng bằng Terraform; không xóa tài nguyên Terraform bằng CloudFormation.

## Tài liệu

- [CloudFormation action trong CodePipeline](https://docs.aws.amazon.com/codepipeline/latest/userguide/action-reference-CloudFormation.html)
- [CodeCommit source action](https://docs.aws.amazon.com/codepipeline/latest/userguide/action-reference-CodeCommit.html)
- [Taskcat](https://github.com/aws-ia/taskcat)
