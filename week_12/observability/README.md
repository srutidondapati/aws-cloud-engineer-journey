# PropertyLite: Week 12 Capstone (Mandatory Core)

PropertyLite (a Flask API) running on AWS in `us-west-1`, defined entirely in Terraform.

## Architecture

Internet -> **ALB** (public subnets, 2 AZs) -> **ECS Fargate tasks** (private subnets, 2 AZs) -> **RDS MySQL** (private subnets).
A NAT gateway gives the tasks outbound access (ECR, Secrets Manager, CloudWatch Logs).
GitHub Actions builds and deploys on every push to `main` that touches the app. CloudWatch alarms notify by email through SNS.

Diagram: _TBD (add image to this folder)_

## Core items and where they live (`week_12/terraform/`)

| Core item | Files |
|---|---|
| 1. Network (VPC, 2 public + 2 private subnets, NAT) | `01-network.tf` |
| 2. Compute (ECS Fargate behind an ALB) | `02-ecr.tf`, `02-alb.tf`, `02-ecs.tf` |
| 3. Data (RDS MySQL, DB password in Secrets Manager) | `03-rds.tf`, plus `propertylite/app.py` and `propertylite/seed.py` |
| 4. Delivery (GitHub Actions + OIDC, no stored AWS keys) | `cicd.tf`, `.github/workflows/deploy.yml` |
| 5. Observability (dashboard, 2 alarms, SNS email) | `05-monitoring.tf` |
| Shared | `versions.tf`, `variables.tf`, `outputs.tf` |

## Prerequisites

Terraform >= 1.5, AWS CLI configured for the target account, and Python 3 (used in the seed command below).

## Deploy from scratch

```bash
cd week_12/terraform
echo 'alert_email = "you@example.com"' > terraform.tfvars   # not committed
terraform init
terraform apply
```

1. Confirm the SNS subscription email from AWS.
2. ECR starts empty, so run the workflow once: GitHub -> Actions -> "Deploy PropertyLite to ECS" -> Run workflow. Wait for a green check.
3. Seed the database (a one-off task inside the VPC):

```bash
SUBNET=$(terraform output -json private_subnet_ids | python3 -c "import sys,json;print(json.load(sys.stdin)[0])")
aws ecs run-task --region us-west-1 \
  --cluster $(terraform output -raw cluster_name) --launch-type FARGATE \
  --task-definition propertylite \
  --network-configuration "awsvpcConfiguration={subnets=[$SUBNET],securityGroups=[$(terraform output -raw ecs_security_group_id)],assignPublicIp=DISABLED}" \
  --overrides '{"containerOverrides":[{"name":"propertylite","command":["python3","seed.py"]}]}'
```

The task log (`/ecs/propertylite`) should print `rows in rets_property: 3`.

## Verify

```bash
ALB=$(terraform output -raw alb_dns_name)
curl http://$ALB/health            # {"status":"ok","version":...}
curl http://$ALB/properties        # listings served from RDS
curl http://$ALB/properties/R100234
terraform plan                     # No changes
```

## Delivery pipeline

A push to `main` that touches `propertylite/**` triggers: assume an AWS role through OIDC -> build image -> push to ECR (commit SHA + `latest`) -> `update-service --force-new-deployment` -> wait until stable.
The role can only be assumed by this repo's `main` branch, and can only push to this ECR repo and update this ECS service.

## Observability

Dashboard `propertylite-dashboard`: ECS CPU/memory, ALB requests and 5xx, target health, RDS CPU/connections.
Alarms: `propertylite-high-cpu` (above 70% for 2 minutes) and `propertylite-unhealthy-targets`. Both email through SNS.
Screenshots: see `observability/`.

## Teardown

```bash
cd week_12/terraform
terraform destroy
```

This deletes the database and its data, and the ECR images. Afterward, check that the Billing dashboard is near $0 and save a screenshot as `billing-screenshot.png`.

## Known limitations

- One NAT gateway (single point of failure for outbound traffic).
- HTTP only, no TLS or WAF.
- Local Terraform state (not a remote backend).
- Database seeding is a manual step after each rebuild, and holds 3 sample rows.
- Flask development server, not a production WSGI server.

## Depth items

_TBD: write-ups and measurements to be added._

## Walkthrough

_TBD: link to recorded video._
