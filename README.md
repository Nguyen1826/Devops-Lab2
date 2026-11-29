# NT548 Lab 01: AWS infrastructure as code

Two implementations of the same lab:

- [terraform/](terraform/): original Terraform configuration and modules.
- [cloudformation/](cloudformation/): equivalent CloudFormation stack and deployment instructions.
- [images/](images/): existing lab diagrams.

Both create a VPC, one public and one private subnet in one availability zone,
an internet gateway, a public NAT gateway, route tables, and two Amazon Linux
2023 EC2 instances. SSH to the public instance is restricted to your CIDR;
SSH to the private instance is allowed from the public instance's security group.
Both instances use encrypted 8 GiB gp3 root volumes and require IMDSv2.
The VPC's default security group has no inbound or outbound rules.

## Terraform

Run from the repository root:

```powershell
terraform -chdir=terraform init
terraform -chdir=terraform validate
terraform -chdir=terraform plan -out=tfplan
terraform -chdir=terraform apply tfplan
```

The existing local state, backup, provider cache, lock file, and saved plan were
moved into `terraform/` together with the source. Resource addresses and relative
module paths are unchanged. Generate a fresh plan before applying; the old saved
plan is retained only as an existing local artifact. Do not commit state or plans.

Settings are in `terraform/main.tf` and `terraform/providers.tf`. The current
provider uses AWS profile `learner-lab` and region `us-east-1`.

## CloudFormation

See [cloudformation/README.md](cloudformation/README.md) for validation, deployment,
outputs, SSH, and cleanup commands.

These are independent deployments. Creating the CloudFormation stack creates new
resources; it does not migrate or take over the resources in Terraform state.
Use the owning tool to delete each deployment. EC2, NAT gateways, and public IPv4
addresses incur charges while provisioned.

## Lab 2 - GitHub Actions deployment (AWS Academy)

Start Learner Lab and set the repository Actions secrets `AWS_ACCESS_KEY_ID`,
`AWS_SECRET_ACCESS_KEY`, and `AWS_SESSION_TOKEN` from the current lab session.
Refresh all three when the session credentials expire.

Before the first deployment, create an EC2 key pair named `nt548-lab01-key` in
`us-east-1` and keep its private key locally. The compute module uses the existing
`LabInstanceProfile`; it does not create IAM roles in Learner Lab. Check that
`allowed_ssh_cidr` in `terraform/main.tf` matches your public IP with `/32`.

Push to `main` (or run the workflow manually on `main`). The workflow checks
formatting, validates Terraform, and runs Checkov. If those pass, it creates or
reuses the S3 bucket `nt548-tfstate-<account-id>-<repository-id>`, enables versioning,
encryption and public access blocking, initializes the backend, plans, and applies.
The bucket is outside this Terraform stack so destroying the lab resources does
not delete the state. S3 state locking prevents concurrent state updates.
Pull requests run formatting, validation and Checkov only, without AWS deployment.
Checkov failures block deployment; review its reported findings before retrying.

After a successful run, inspect the deployment outputs in Actions and verify VPC,
subnets, routes, NAT gateway, security groups, and both EC2 instances in AWS.
The workflow automatically applies changes on `main`, so review changes before pushing.

For local commands, initialize the same backend first (replace the bucket name):

```powershell
terraform -chdir=terraform init -reconfigure -backend-config="bucket=nt548-tfstate-<account-id>-<repository-id>"
terraform -chdir=terraform plan
terraform -chdir=terraform destroy
```

Use valid Learner Lab credentials locally for these commands. Destroy lab resources
when finished; keep the state bucket until cleanup is confirmed. If the account or
repository changes, migrate the state before deploying existing infrastructure.

### Checkov exceptions for the lab

Resource-local `checkov:skip` comments document these exceptions; the workflow
still uses `soft_fail: false` and blocks deployment for other failed checks:

- `CKV_AWS_88`: the public EC2 is the lab SSH bastion and requires a public IP.
  SSH ingress is restricted by `allowed_ssh_cidr`.
- `CKV_AWS_24` on private SSH: the only source is the public security group,
  specified by `referenced_security_group_id`, with no public CIDR rule.
- `CKV2_AWS_5`: both security groups are attached to the corresponding instances
  through security module outputs passed to the compute module.
- `CKV2_AWS_12`: the security module manages the same VPC default security group
  with empty ingress and egress lists.
- `CKV2_AWS_11`: VPC Flow Logs are deliberately omitted from this temporary lab.
  Traffic logging remains a security limitation and should be enabled for a
  production deployment. This suppression does not enable logging.

Skipped checks are documented exceptions, not passed security checks. Include
these limitations when reporting Checkov results for the assignment.
