#!/usr/bin/env bash
# Run from repository root after configuring AWS_PROFILE for the new account.
set -euo pipefail
cidr=${1:?Usage: bash cloudformation/deploy-personal.sh YOUR_PUBLIC_IP/32}
python -c 'import ipaddress,sys; assert ipaddress.IPv4Network(sys.argv[1], strict=True).prefixlen == 32' "$cidr"
region=${AWS_DEFAULT_REGION:?Set AWS_DEFAULT_REGION to the deployment region}
aws sts get-caller-identity --region "$region"
aws codecommit get-repository --repository-name nt548-lab --region "$region" >/dev/null
aws codecommit get-branch --repository-name nt548-lab --branch-name main --region "$region" >/dev/null
aws ec2 describe-key-pairs --key-names nt548-lab01-key --region "$region" >/dev/null
aws cloudformation deploy --template-file cloudformation/bootstrap-roles.yaml \
  --stack-name nt548-lab2-roles --capabilities CAPABILITY_NAMED_IAM \
  --region "$region" --no-fail-on-empty-changeset
role_arn() {
  aws cloudformation describe-stacks --stack-name nt548-lab2-roles --region "$region" \
    --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue | [0]" --output text
}
aws cloudformation deploy --template-file cloudformation/pipeline.yaml \
  --stack-name nt548-lab2-pipeline --region "$region" \
  --parameter-overrides RepositoryName=nt548-lab BranchName=main \
    "AllowedSshCidr=$cidr" KeyName=nt548-lab01-key \
    "PipelineRoleArn=$(role_arn PipelineRoleArn)" \
    "BuildRoleArn=$(role_arn BuildRoleArn)" \
    "CloudFormationRoleArn=$(role_arn CloudFormationRoleArn)" \
    "LambdaRoleArn=$(role_arn LambdaRoleArn)" \
  --no-fail-on-empty-changeset
aws cloudformation describe-stacks --stack-name nt548-lab2-pipeline \
  --query 'Stacks[0].Outputs' --output table --region "$region"
