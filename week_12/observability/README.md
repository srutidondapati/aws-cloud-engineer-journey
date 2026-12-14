# PropertyLite: Week 12 Capstone (Mandatory Core)

Mandatory Core Implementation

PropertyLite is a containerized Flask API deployed on AWS using Terraform. The capstone brings together networking, container orchestration, managed database services, CI/CD automation, and cloud monitoring into one integrated application.

AWS Region: us-west-1
Compute: Amazon ECS with AWS Fargate
Database: Amazon RDS for MySQL
Infrastructure as Code: Terraform
CI/CD: GitHub Actions with AWS OIDC

## Architecture
The application uses a three-tier architecture:

1. Networking: A VPC spanning two Availability Zones, with public and private subnets and a NAT Gateway.
2. Application: An Application Load Balancer routes incoming HTTP requests to containerized Flask application tasks running on ECS Fargate in private subnets.
3. Database: An RDS MySQL instance stores property listings and is accessible from the ECS tasks.

A NAT Gateway provides outbound connectivity from the private subnets for services such as ECR, Secrets Manager, and CloudWatch Logs.

GitHub Actions deploys application updates through AWS IAM OIDC authentication. CloudWatch monitors the application and sends alarm notifications through SNS

## Architecture Diagram
flowchart TB
    User([Internet / API Client])

    subgraph AWS["AWS — us-west-1"]
        subgraph VPC["PropertyLite VPC"]
            subgraph Public["Public Subnets — 2 Availability Zones"]
                ALB["Application Load Balancer<br/>HTTP :80"]
                NAT["NAT Gateway"]
            end

            subgraph Private["Private Subnets — 2 Availability Zones"]
                subgraph ECS["Amazon ECS — Fargate"]
                    Task1["PropertyLite Task 1<br/>Flask API :8080"]
                    Task2["PropertyLite Task 2<br/>Flask API :8080"]
                end

                RDS[("Amazon RDS<br/>MySQL Database")]
            end

            IGW["Internet Gateway"]
        end

        ECR["Amazon ECR<br/>Container Images"]
        Secrets["AWS Secrets Manager"]
        Logs["Amazon CloudWatch Logs"]
        Monitor["CloudWatch Dashboard & Alarms"]
        SNS["Amazon SNS<br/>Email Notifications"]
    end

    User --> ALB
    ALB --> Task1
    ALB --> Task2
    Task1 --> RDS
    Task2 --> RDS

    ALB --> IGW
    NAT --> IGW
    Task1 -. "Outbound access" .-> NAT
    Task2 -. "Outbound access" .-> NAT
    NAT -.-> ECR
    NAT -.-> Secrets
    NAT -.-> Logs

    Task1 -. "Application metrics" .-> Monitor
    Task2 -. "Application metrics" .-> Monitor
    Monitor --> SNS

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
