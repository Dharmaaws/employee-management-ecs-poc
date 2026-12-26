# Employee Management API - GitHub Actions + Terraform + AWS ECS Fargate

This is a learning POC. It builds a Flask API, tests it, scans it with Trivy,
builds a Docker image, pushes the image to ECR, and deploys it to ECS Fargate.

## Architecture and important POC trade-offs

- Terraform creates a VPC with two public subnets, an internet gateway, ECR,
  ECS cluster/service, ALB, security groups, CloudWatch log group, IAM roles,
  and a GitHub OIDC deployment role.
- ECS tasks run in public subnets with public IPs for this cost-conscious POC.
  Their security group permits inbound port 5000 only from the ALB security group.
  For production, prefer private subnets with NAT or VPC endpoints.
- The ALB is public HTTP-only for the demo. Production should use HTTPS/ACM,
  a domain, WAF where appropriate, private tasks, and stricter egress.
- ECS service starts with desired_count=0. The first successful GitHub deploy
  registers the real image and scales the service to two tasks.
- Terraform state is local for this POC. Do not commit state files. Use a
  secured S3 backend with locking for team/production use.
- This POC does not configure a NAT Gateway, database, custom domain, HTTPS,
  autoscaling, or production-grade secrets management.

## Repository structure

```text
.
├── app.py
├── tests/test_app.py
├── requirements.txt
├── requirements-dev.txt
├── Dockerfile
├── .dockerignore
├── .gitignore
├── ecs/task-definition.json
├── .github/workflows/ci.yml
├── .github/workflows/deploy-ecs.yml
└── terraform/
    ├── versions.tf
    ├── providers.tf
    ├── variables.tf
    ├── main.tf
    ├── outputs.tf
    └── terraform.tfvars.example
```

## Phase 1 - Local application test

Requirements: Python 3.12+, Docker, Git, AWS CLI v2, Terraform 1.6+.

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements-dev.txt
pytest -v
python app.py
```

Open another terminal and test:

```bash
curl http://127.0.0.1:5000/
curl http://127.0.0.1:5000/health
curl http://127.0.0.1:5000/employees
```

Expected: `/health` returns HTTP 200 and `{"status":"healthy"}`.

## Phase 2 - Build and test Docker locally

```bash
docker build -t employee-management:local .
docker run --rm -p 5000:5000 employee-management:local
```

Test `http://localhost:5000/health`. Stop with Ctrl+C.

## Phase 3 - Push the project to GitHub

1. Create/use a repository and push these files to branch `main`.
2. The CI workflow runs on pull requests to main and pushes to main/feature branches.
3. The deploy workflow runs only on pushes to main or manual dispatch.
4. Protect main with pull request review and required CI checks before production use.

## Phase 4 - Provision AWS with Terraform

Use an AWS account where you are authorised to create resources. Configure AWS CLI:

```bash
aws configure
aws sts get-caller-identity
```

Create your Terraform variables file:

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
```

On Windows PowerShell, use:
```powershell
Copy-Item terraform.tfvars.example terraform.tfvars
```

Edit `terraform.tfvars` and set your actual GitHub owner and repository name.
Do not put AWS access keys in this file.

Run:

```bash
terraform init
terraform fmt -recursive
terraform validate
terraform plan -out=tfplan
terraform apply tfplan
```

Save the outputs:

```bash
terraform output
terraform output -raw github_actions_role_arn
terraform output -raw ecr_repository_url
terraform output -raw ecs_cluster_name
terraform output -raw ecs_service_name
terraform output -raw alb_dns_name
```

The ECS service is intentionally created with zero tasks until the first
successful deployment. The ALB DNS name will not serve the app yet.

### OIDC provider note

Terraform creates the GitHub OIDC provider. AWS accounts generally need only
one provider for `token.actions.githubusercontent.com`. If it already exists,
remove the provider resource from this module and reference/import the existing
provider instead. Do not try to create a duplicate.

## Phase 5 - Configure GitHub repository settings

In GitHub repository Settings:

### Actions variables

Settings -> Secrets and variables -> Actions -> Variables:

| Name | Value |
|---|---|
| AWS_REGION | ap-south-1 |
| ECR_REPOSITORY | employee-management-poc |
| ECS_CLUSTER | employee-management-poc-cluster |
| ECS_SERVICE | employee-management-poc-service |
| ECS_EXECUTION_ROLE_ARN | value of `terraform output -raw ecs_execution_role_arn` |
| ECS_TASK_ROLE_ARN | value of `terraform output -raw ecs_task_role_arn` |

Use the exact names and ARNs from Terraform outputs if you changed project_name/environment.

### Actions secret

Settings -> Secrets and variables -> Actions -> Secrets:

| Name | Value |
|---|---|
| AWS_GITHUB_ACTIONS_ROLE_ARN | value of `terraform output -raw github_actions_role_arn` |

This is a role ARN, not an access key. Do not create AWS_ACCESS_KEY_ID or
AWS_SECRET_ACCESS_KEY secrets for this OIDC workflow.

### GitHub Environment

Create an environment named `production` under Settings -> Environments.
Set its deployment branch restriction to `main`. The IAM trust policy accepts
the production environment subject and the main-branch subject; keep the
environment restriction in place so another branch cannot deploy.
For a real team, configure required reviewers as well.

## Phase 6 - Deploy

1. Confirm Terraform apply succeeded.
2. Confirm the GitHub variables and role ARN secret are configured.
3. Push a change to the main branch.
4. Open Actions -> Employee API - Build and Deploy to ECS.
5. Confirm ECR push, task-definition registration and ECS service stability.
6. Open the ALB DNS output in a browser.

Test:

```bash
curl http://YOUR_ALB_DNS/
curl http://YOUR_ALB_DNS/health
curl http://YOUR_ALB_DNS/employees
```

Expected health response:

```json
{"status":"healthy"}
```

## Phase 7 - Troubleshooting

### GitHub cannot assume role
- Check `id-token: write` in workflow permissions.
- Check role ARN secret.
- Check OIDC provider URL and audience.
- Check IAM trust policy subject exactly matches
  `repo:OWNER/REPOSITORY:ref:refs/heads/main`.
- Ensure deployment comes from main, not featuredemo.

### ECR push denied
- Check the GitHub role policy has ECR push permissions for the repository.
- Check ECR repository name and AWS region.

### ECS tasks fail to start
- ECS -> Cluster -> Service -> Tasks -> stopped task reason.
- Check task execution role includes AmazonECSTaskExecutionRolePolicy.
- Check image URI/tag and container logs in CloudWatch.
- Check task CPU/memory and container port 5000.

### ALB returns 503
- Check ECS desired/running task count.
- Check target group targets are healthy.
- Check ALB SG permits port 80 from the internet.
- Check ECS SG permits port 5000 from the ALB SG.
- Check `/health` returns HTTP 200 inside the container.

### Terraform says OIDC provider already exists
Reuse the existing AWS IAM OIDC provider. Do not create another provider with
the same URL. Import it into Terraform state if this module should manage it.

## Phase 8 - Clean up to stop ongoing charges

After collecting evidence/screenshots, destroy the POC:

```bash
cd terraform
terraform destroy
```

Confirm the plan before approving destruction. Check the AWS console afterward
for any retained ECR images or other resources. The ECR repository is configured
with force_delete for this disposable POC.

## Production hardening checklist

- Move ECS tasks to private subnets.
- Use NAT Gateway or VPC endpoints as appropriate.
- Add HTTPS listener and ACM certificate.
- Use remote Terraform state in encrypted S3 with locking.
- Restrict GitHub OIDC trust to exact repository/environment/branch.
- Review least-privilege IAM permissions.
- Add image signing, SBOM and vulnerability policy.
- Add secrets through Secrets Manager or Parameter Store.
- Configure ECS deployment circuit breaker/rollback and alarms.
- Add WAF, domain, autoscaling, backups and operational runbooks as required.
