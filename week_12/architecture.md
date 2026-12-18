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

**Private Subnets**: ECS tasks run in private subnets so they cannot be accessed directly from the public internet. Incoming API traffic passes through the Application Load Balancer, while the NAT Gateway provides outbound internet access when tasks need to retrieve container images or communicate with AWS services.

**Secrets Management**: The database password is not stored in application code, Docker images, or GitHub. RDS manages the master password through AWS Secrets Manager, and the ECS task execution role has permission to retrieve the secret when tasks start. This reduces the risk of exposing database credentials.

**High Availability Across Two AZs**: The VPC uses two Availability Zones, with public and private subnets in each. The ALB distributes incoming requests across the ECS tasks, and the ECS service maintains two running tasks. This provides redundancy if an individual task or Availability Zone becomes unavailable, although the single NAT Gateway remains a limitation.

## Known gaps

- One NAT gateway (single point of failure for outbound traffic).
- No autoscaling: the ASG scaling policy from Week 6 was not carried over, so the service runs a fixed 2 tasks.
- HTTP only (no TLS or WAF), and the Flask development server.
- Local Terraform state.

## Summary

The final PropertyLite environment consolidates the earlier weekly AWS exercises into a single application architecture. Terraform manages the infrastructure, GitHub Actions deploys application updates using OIDC, ECS Fargate runs the API, and RDS stores property data. Secrets Manager protects database credentials, while CloudWatch and SNS provide monitoring and alert notifications.

### Capstone Walkthrough Link:
[Week 12 Walkthrough](https://drive.google.com/file/d/102gm9hjxL1NZgsimB1ruPoqKNS4LlO9D/view?usp=sharing)
