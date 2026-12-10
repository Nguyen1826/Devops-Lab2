#!/usr/bin/env bash
# Run from the repository root with valid Learner Lab AWS CLI credentials.
set -euo pipefail

if [[ $# -ne 1 ]]; then
  echo "Usage: bash cloudformation/deploy-learner-lab.sh YOUR_PUBLIC_IP/32" >&2
  exit 2
fi

ssh_cidr=$(python -c 'import ipaddress,sys; n=ipaddress.IPv4Network(sys.argv[1], strict=True); assert n.prefixlen == 32, "Use one IPv4 address with /32"; print(n)' "$1")
region=${AWS_DEFAULT_REGION:?Set AWS_DEFAULT_REGION to the deployment region}
stack=nt548-lab2-cfn
account=$(aws sts get-caller-identity --query Account --output text --region "$region")
lambda_role="arn:aws:iam::${account}:role/LabRole"

cfn-lint cloudformation/template.yaml
aws cloudformation validate-template \
  --template-body file://cloudformation/template.yaml --region "$region"
aws ec2 describe-key-pairs --key-names nt548-lab01-key --region "$region"

aws cloudformation deploy \
  --template-file cloudformation/template.yaml \
  --stack-name "$stack" \
  --capabilities CAPABILITY_IAM \
  --parameter-overrides \
    ProjectName=nt548-lab2-cfn \
    "AllowedSshCidr=$ssh_cidr" \
    KeyName=nt548-lab01-key \
    "ExistingLambdaRoleArn=$lambda_role" \
  --no-fail-on-empty-changeset \
  --region "$region"

aws cloudformation describe-stacks --stack-name "$stack" \
  --query 'Stacks[0].Outputs' --output table --region "$region"
