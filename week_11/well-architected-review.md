# Well-Architected Review: PropertyLite
 
PropertyLite is my API running on ECS Fargate in us-west-1. It is built with Terraform and deployed with GitHub Actions. Scores run from 1 (weak) to 5 (strong).
 
| Pillar | What it means | Score | Gap | Fix |
|---|---|---|---|---|
| Operational Excellence | Can I run and monitor it well? | 3 | I only added monitoring this week, by hand | Put the dashboard and alarm in Terraform |
| Security | Is it protected? | 2 | I used the root user in the console | Use an IAM user with MFA instead |
| Reliability | Does it stay up when something fails? | 2 | Only one task and no load balancer | Run 2 tasks behind a load balancer |
| Performance Efficiency | Is it the right size and speed? | 3 | I picked the task size without any data | Rightsize it using load-test data, then add autoscaling |
| Cost Optimization | Am I avoiding wasted money? | 3 | An unused Elastic IP cost $0.78 of this week's $0.79 | Release it and set up an AWS Budgets alert |
| Sustainability | Am I avoiding wasted resources? | 2 | It runs 24/7 and I forgot idle resources | Delete idle resources and shut down non-prod when not in use |
 
**Biggest risk:** Reliability, because one failed task means the app is down.
**Easiest win:** Cost, because releasing the unused IP takes one command.
 
