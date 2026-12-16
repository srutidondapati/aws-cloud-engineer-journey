# PropertyLite Architecture (Week 12 final state)

## Final-state diagram

```mermaid
flowchart TB
  user(["Internet users"])
  gh(["GitHub push to main"])
  subgraph aws["AWS us-west-1"]
    oidc["IAM role via OIDC"]
    ecr["ECR repository"]
    sm["Secrets Manager (DB password)"]
    cw["CloudWatch dashboard + alarms"]
    sns["SNS email alerts"]
    subgraph vpc["VPC 10.0.0.0/16"]
      igw["Internet Gateway"]
      subgraph pub["Public subnets (2 AZs)"]
        alb["Application Load Balancer"]
        nat["NAT Gateway"]
      end
      subgraph priv["Private subnets (2 AZs)"]
        ecs["ECS Fargate service (2 tasks)"]
        rds[("RDS MySQL")]
      end
    end
  end
  user --> igw
  igw --> alb
  alb --> ecs
  ecs --> rds
  ecs -.->|outbound| nat
  nat --> igw
  gh --> oidc
  oidc -->|push image, deploy| ecr
  ecr -.->|image pull| ecs
  sm -.->|password at task start| ecs
  ecs --> cw
  cw --> sns
```

## What I consolidated vs. replaced

| Week | Built then | Final state |
|---|---|---|
| 1-2 | MFA, budget alert, IAM user, least-privilege policies | Kept as account setup. The two roles the app needs (ECS execution, GitHub deploy) are now Terraform, scoped to one resource each |
| 3 | EC2 instance running PropertyLite | **Replaced** by ECS Fargate |
| 4 | RDS MySQL | **Consolidated**, rebuilt in Terraform, password managed by Secrets Manager |
| 4 | S3 lifecycle rule, DynamoDB table | Not in the final environment (RDS is the data store) |
| 5 | VPC, public/private subnets, NAT | **Consolidated** into Terraform (one NAT gateway) |
| 6 | ALB + Auto Scaling Group on EC2 | ALB **consolidated** (now targets task IPs). ASG **replaced** by an ECS service with 2 tasks |
| 7 | API Gateway + Lambda + SQS | Not in the final environment |
| 8 | Terraform | Now the only way anything is created |
| 9 | ECR + ECS Fargate | **Consolidated**, moved into private subnets behind the ALB |
| 10 | GitHub Actions with OIDC | **Consolidated**, retargeted, trust limited to this repo's `main` branch |
| 11 | CloudWatch dashboard and alarm, cost review | **Consolidated** into Terraform, pointed at the final names |

## Key design decisions

_Write 3-5 sentences in your own words on: why tasks sit in private subnets, why the DB password is never in code, and why there are two AZs._

## Known gaps

- One NAT gateway (single point of failure for outbound traffic).
- No autoscaling: the ASG scaling policy from Week 6 was not carried over, so the service runs a fixed 2 tasks.
- HTTP only (no TLS or WAF), and the Flask development server.
- Local Terraform state.
