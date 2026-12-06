# Well-Architected Review: PropertyLite (capstone in progress)
 
**Workload:** PropertyLite API running on ECS Fargate (image from ECR, infrastructure in Terraform, deployed by GitHub Actions using AWS OIDC).
**Region:** us-west-1
**Reviewed:** Week 11, using what I observed in the CloudWatch and Cost Explorer labs.
**Scoring:** 1 = weak, 5 = strong. These are my own judgment calls.
 
## Summary
 
| Pillar | Score | Gap | Fix |
|---|---|---|---|
| Operational Excellence | 3 | Monitoring was added only this week and lives outside Terraform; no runbook | Put the dashboard and alarm in Terraform; add memory and task-count alarms; write a short runbook |
| Security | 2 | Console work was done as the root user | Use an IAM user or IAM Identity Center with MFA for daily work; lock root away with MFA |
| Reliability | 2 | One Fargate task, no load balancer, no health-check-driven replacement | Run 2 tasks across two AZs behind an ALB with health checks and the ECS deployment circuit breaker |
| Performance Efficiency | 3 | Task size (0.25 vCPU / 512 MB) was chosen without data; no autoscaling | Use Container Insights during a load test to rightsize, then add target-tracking autoscaling |
| Cost Optimization | 3 | An orphaned Elastic IP caused $0.78 of this week's $0.79 bill | Release it; add an AWS Budgets alert; tag resources and `terraform destroy` after each session |
| Sustainability | 2 | Always-on compute and forgotten leftover resources | Scale non-prod to zero when idle; move tasks to Graviton (ARM64); delete idle resources promptly |
 
**Biggest risk:** Reliability (single point of failure). **Cheapest win:** Cost (releasing the idle IP).
 
---
 
## 1. Operational Excellence (3/5)
 
- **What's working:** infrastructure is defined as code (Terraform), and deployments are automated with GitHub Actions.
- **Gap:** until this week there was no monitoring at all. The dashboard and alarm I created are manual CLI commands, so they are not reproducible, and the alarm covers only CPU. There is no runbook for what to do when it fires.
- **Fix:** add the `aws_cloudwatch_dashboard` and `aws_cloudwatch_metric_alarm` resources to Terraform, add alarms for memory and running task count, and write a short runbook (check the service events, check recent deploys, roll back to the previous task definition revision).
 
## 2. Security (2/5)
 
- **What's working:** GitHub Actions authenticates with OIDC, so there are no long-lived access keys stored in GitHub.
- **Gap:** I did console work as the root user. Root has unrestricted access and cannot be limited by IAM policies, so a compromised session would be catastrophic.
- **Fix:** use an IAM user or IAM Identity Center with MFA and least-privilege permissions for day-to-day work; enable MFA on root and use it only for the few tasks that require it (for example, turning on IAM access to billing).
 
## 3. Reliability (2/5)
 
- **What's working:** ECS restarts a task that crashes, and the service reached a steady state after each deployment.
- **Gap:** the service runs a single task with no load balancer. If that task or its Availability Zone fails, the app is down until a replacement starts. There are no health checks beyond the container itself.
- **Fix:** set the desired count to 2 and spread tasks across two AZs behind an Application Load Balancer with health checks; turn on the ECS deployment circuit breaker with rollback so a bad deploy reverts automatically.
 
## 4. Performance Efficiency (3/5)
 
- **What's working:** Fargate removes server management, and the CloudWatch alarm showed I can detect CPU saturation. My load test pushed CPU to about 100% on a 0.25 vCPU task.
- **Gap:** the task size was picked arbitrarily and there is no autoscaling, so a traffic spike would saturate the single task (as my test showed).
- **Fix:** enable Container Insights during a load test to see CPU and memory per task, rightsize the task, then add target-tracking autoscaling on average CPU (for example, a target of 60%).
 
## 5. Cost Optimization (3/5)
 
- **What's working:** Fargate bills per second, and I used Cost Explorer to check spend.
- **Gap:** Cost Explorer showed Amazon VPC at $0.78 of the week's $0.79. The cause was an Elastic IP (54.219.80.207) left allocated and unattached after the resource using it was deleted. Public IPv4 addresses cost $0.005/hour even when idle. There is also no budget alert, so I only found this by looking.
- **Fix:** release the Elastic IP (about $3.65/month saved); create an AWS Budgets alert at a small threshold such as $5; tag resources by week/project and run `terraform destroy` at the end of each session.
 
## 6. Sustainability (2/5)
 
- **What's working:** Fargate shares underlying hardware efficiently, and I destroy lab infrastructure between weeks.
- **Gap:** the service runs 24/7 whether or not anyone uses it, and leftover resources (like the idle IP) kept consuming capacity for days without anyone noticing.
- **Fix:** scale non-production services to zero outside working hours; switch the task to ARM64/Graviton, which does the same work with less energy and cost where the image supports it; delete idle resources promptly.
 
---
 
## Evidence
 
- CloudWatch dashboard and ALARM email: see `README.md` and `screenshots/`.
- Cost Explorer (last 7 days, grouped by service, credits excluded): VPC $0.78, ECS $0.01, S3 $0.0003.
 
