# AWS Cloud Engineer Journey

## Week 01: Root vs IAM vs Shared Responsibility Model:
  - The root user account is the master account that is automatically created along with your AWS account, has no limitations to power, but should only be used for billing or MFA tasks. The IAM account is a user account with specific permissions assigned to by the root account. This account is used for everyday work such as operating AWS CLI or operating within the set boundaries/permissions. The shared responsibility model ensures the guidelines between the user and AWS, highlighting that the user is responsible for protecting their work and account while AWS handles the physical components of where the data is stored. AWS stored the data and secures the cloud while the user is entirely responsible for making sure their work is secured with the right passwords and account IDs by efficiently using the root and IAM users.

## Week 02: IAM Policies:
### S3UploaderOnly-sruti

This policy allows the 's3-test-user' to upload and download specific objects in the 'my-training-bucket-sruti' S3 bucket.

The policy allows:
- 's3:PutObject': allows user to upload objects
- 's3:GetObject': allows user to retrieve/download objects

Scope:
- The policy uses the scope of the training bucket, 'arn:aws:s3:::my-training-bucket-sruti/*'.
- The '/\*' ensures that the permissions apply to objects inside the bucket since without the '/\*' only refers to the bucket itself, not the objects.
- This policy limits the users access to this particular bucket rather than giving the user all access to the S3 resources.

## Week 03: Compute: EC2:
Launched an EC2 instance to host the PropertyLite Flask application.

### What I did
- Launched property-api-01 using Amazon Linux 2023.
- Configured the training-key.pem SSH key and restricted SSH access to my IP address.
- Configured the security group to allow application traffic on TCP port 8080.
- Installed Python, pip, and Flask 3.0.3.
- Transferred the application file to the instance and ran the Flask API.
- Tested the /health and /properties/R100234 endpoints.
- Created a snapshot of the EC2 instance's EBS root volume.
  
### Key concepts
- EC2: Provides virtual compute instances for running applications.
- Security groups: Act as instance-level virtual firewalls that control inbound and outbound traffic.
- EBS: Provides persistent block storage for EC2 instances.
- EBS snapshots: Capture a point-in-time backup of an EBS volume.

Key takeaway: EC2 provides control over the compute environment, while security groups and SSH key handling help control access to the instance.

## Week 04: Storage & Databases:
Explored the differences between object, block, file, relational, and NoSQL storage, and worked with Amazon RDS as the relational database option.

### RDS setup
- Created an RDS database instance named training-db.
- Selected MySQL as the database engine.
- Configured the database for private access rather than public internet access.
- Reviewed the role of an EC2 instance in the same VPC as a controlled connection point to a private database.
The database setup was part of the storage and database lab. The later serverless exercise used a separate DynamoDB Properties table populated with sample listing data.

### Storage and database concepts
- S3: Object storage for files and other unstructured data.
- EBS: Block storage commonly attached to EC2 instances.
- EFS: Shared file storage that can be mounted by multiple compute resources.
- RDS: Managed relational databases, including MySQL.
- DynamoDB: Managed NoSQL database designed for key-value and document data.
Key takeaway: Storage choices depend on the access pattern and data model. Relational databases are useful for structured data and SQL queries, while DynamoDB supports key-based access patterns without managing database servers.

## Week 05: Networking:

Built a training-vpc with 2 public and 2 private subnets across 2AZs, an Internet Gateway and one Nat Gateway. Then launched a bastion in public subnet and a private instance inside a private subnet.

- VPC (Virtual Private Cloud): own logically isolated network inside AWS, you can control its newtork. -> created a training-vpc
- Subnets: a smaller network inside the VPC in which you can organize resources based on purpose
    - Public: hosts resources that need a route to the internet
    - Private: hosts resources that shouldn't be directly accessed from the internet
- Bastion host: a server that acts as a controlled entry point into a private network

### Traffic Flow:
1. My laptop connects to bastion host in a public subnet through SSH using a security group that restricts access to my IP address.

2. The bastion host connects to the private EC2 instance using its private IP address. Then, the private instance's security group allows SSH only from the bastion host's security group.

3. The Internet Gateway enables internet connectivity for resources in public subnets, while the NAT Gateway allows private instances to initiate outbound internet connections without being directly accessible from the internet.

4. Private subnet route tables must point to the NAT Gateway for outbound internet access.

## Week 06: Elastic Load Balancing & Auto Scaling:

### Setup
- ALB: property-api-alb (HTTP 80) → target group property-api-tg (port 8080, health check /health)
- ASG: property-api-asg, min 1 / desired 2 / max 4, launch template property-api-template (v2)
- Scaling policy: target tracking, average CPU 50%
- Instances: t3.micro, Amazon Linux 2023, default VPC (public subnets, no NAT gateway)

### Self-healing test
Manually terminated i-0ec204f2e1131b0d8 in the EC2 console. The ASG detected it at
20:45:28 and launched replacement i-0e388985628db2c75 at 20:45:30
(detection-to-launch: ~2 seconds).

### Scale-out test
- Stress started (`stress-ng --cpu 2 --timeout 600s`): ~20:18:30 on the instance at 184.72.26.38
- CPU crossed 50%: 20:20 datapoint (~100%)
- AlarmHigh #1: 20:24:55, desired 1 → 2, instance launched 20:25:02
- AlarmHigh #2: 20:30:55, desired 2 → 4 (max reached), instances launched 20:31:01
- **Gap between CPU spike and first scale-out: ~5 minutes** (CloudWatch data is 5-minute granularity)

The group started the test at 1 instance rather than 2 because the AlarmLow policy had
scaled in the idle group at 20:13. At 20:39 I manually lowered desired capacity from 4
to 2 to end the test.

### Observations
- **Why the delay:** target tracking only fires after several consecutive datapoints
  above target, so scale-out lags the CPU spike by a few minutes.
- **502 debugging (Lab 6.3):** targets were unhealthy and the ALB returned 502. The
  security group rule and health check were fine. The system log showed cloud-init
  ignoring my user data ("Unhandled non-multipart userdata") because it began with raw
  Python instead of a shebang, so Flask never started. Fix: a `#!/bin/bash` script that
  installs pip and Flask, writes app.py and the CSV, and runs the app as a systemd
  service.
- **Side effect:** with ELB health checks on, the ASG kept replacing the broken
  instances until the user data was fixed.
- **Scale-in:** target tracking also removes instances when CPU is low (20:13 and 19:49).
- **What I'd tune:** a longer health check grace period, a lower max or cooldown to
  avoid jumping 2 → 4, and 1-minute group metrics for tighter timing.


## Week 07: Serverless & Event-Driven Architecture

## Request path

```mermaid
flowchart LR
  C[Client / curl] -->|GET /properties/R100234| A["API Gateway<br/>HTTP API"]
  A -->|"Lambda proxy, payload v2.0"| L["Lambda: get-property<br/>Python 3.12"]
  L -->|GetItem| D[("DynamoDB: Properties")]
  D --> L --> A --> C
```

- **API Gateway:** HTTP API `propertylite-api`, route `GET /properties/{id}` (us-east-1)
- **Lambda:** `get-property` reads `event['pathParameters']['id']` and calls `GetItem` on `L_ListingID` (us-west-1)
- **DynamoDB:** `Properties` table, partition key `L_ListingID` (us-west-1)

This is the same lookup the Flask route in `propertylite/app.py` does against a CSV, now backed by DynamoDB.

I took PropertyLite's "get one listing" feature and ran it without a server. Instead of an always-on EC2 instance, a request now flows through three AWS services that only run when someone calls them.

## Lab 7.1: Serverless listing lookup

**How a request flows:**

```
curl → API Gateway → Lambda → DynamoDB → back to curl
```

1. **API Gateway** receives the web request (`GET /properties/R100234`).
2. **Lambda** runs my Python function, which reads the listing ID from the URL.
3. **DynamoDB** stores the listings; Lambda looks up that ID and returns the result.

This is the same lookup as the Flask `get_property` route. The only difference is that it reads DynamoDB instead of a CSV file. Week 4's database had been torn down, so I loaded the two sample rows from the Week 0 CSV.

Code: [`lambda/lambda_function.py`](lambda/lambda_function.py)

**Results:** a real ID returns the listing (200), and a fake ID returns an error (404).

```
$ curl -i https://22iwxymh69.execute-api.us-east-1.amazonaws.com/properties/R100234
HTTP/2 200
{"L_SystemPrice": "450000", "L_ListingID": "R100234", "L_Status": "Active", "L_Keyword2": "3", "L_City": "Sacramento", "LM_Dec_3": "2.0", "LM_Int2_3": "1450"}

$ curl -i https://22iwxymh69.execute-api.us-east-1.amazonaws.com/properties/NOPE
HTTP/2 404
{"error": "not found"}
```

![curl success](week_07/7.1_curl_response.png)

**Permissions (least privilege):** the Lambda is only allowed to read from the `Properties` table:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": "dynamodb:GetItem",
    "Resource": "arn:aws:dynamodb:us-west-1:661255175149:table/Properties"
  }]
}
```

It can do one thing (read one item) on one table. If the function had a bug or was compromised, it still couldn't touch anything else in the account.

**Problem I hit:** the API returned `"Hello from Lambda!"` instead of a listing. The API setup was correct, but the Lambda was still running AWS's default starter code. Testing the Lambda directly with `aws lambda invoke` showed this, and deploying my real code fixed it.

## Lab 7.2: SQS dead-letter queue

I created two queues. `property-queue` is the main one, and `property-dlq` is where messages go if they fail 3 times (`maxReceiveCount: 3`), so one bad message doesn't retry forever.

```bash
aws sqs create-queue --queue-name property-dlq
aws sqs create-queue --queue-name property-queue --attributes \
'{"RedrivePolicy":"{\"deadLetterTargetArn\":\"arn:aws:sqs:us-west-1:661255175149:property-dlq\",\"maxReceiveCount\":\"3\"}"}'
aws sqs send-message --queue-url https://sqs.us-west-1.amazonaws.com/661255175149/property-queue --message-body '{"PropertyId":"P1002"}'
aws sqs receive-message --queue-url https://sqs.us-west-1.amazonaws.com/661255175149/property-queue
```

`receive-message` returned the message I sent (`{"PropertyId":"P1002"}`), so it worked.

![SQS receive-message](week_07/7.2_SQS.png)

## Key terms

- **Lambda:** runs code on demand with no server to manage; you pay only when it runs.
- **Cold start:** the first call after idle time is slower because AWS has to start the environment.
- **API Gateway:** the public URL that triggers the Lambda.
- **SQS:** a message queue. The **DLQ** collects messages that keep failing.
- **SNS:** sends one message to many subscribers (email, queues, etc.).
- **Debugging rule:** for a Lambda error, check CloudWatch Logs first.

## Week 08: Infrastructure as Code

This lab recreates my Week 5 VPC networking design as code. The VPC is called `training-vpc-tf` (CIDR `10.1.0.0/16`, 2 public + 2 private subnets, one NAT gateway) in `us-east-1`.

### `terraform init`
Downloads the AWS provider and the VPC module into `.terraform/` and prepares the working directory. No AWS resources are touched.

### `terraform plan`
Compares three things: my code (desired state), the state file (what Terraform thinks exists) and the real AWS resources. It prints what it would create (+), change (~) or destroy (-). It changes nothing, so it is my safety check. My plan showed 19 to add, 0 to change, 0 to destroy.

### `terraform apply`
Runs the plan, asks for confirmation, then makes the API calls to AWS in dependency order (VPC, subnets, internet gateway, Elastic IP, NAT gateway, route tables, associations). When it finishes it writes everything it created into the state file. Success looks like `Apply complete!` and `training-vpc-tf` showing in the VPC console.

### `terraform destroy` 
Plans the removal of everything in state and, after confirmation, deletes it in reverse dependency order. It is the cleanup step and it matters for cost: a NAT gateway bills hourly even when idle. Success looks like `Destroy complete!` and the VPC being gone from the console.

### Why state matters
`terraform.tfstate` is Terraform's map from the resources in my code (like `module.vpc.aws_vpc.this[0]`) to real AWS IDs (like `vpc-0abc...`). Without it Terraform cannot tell whether a resource already exists, so it would try to
create duplicates and could never safely update or destroy anything. State also caches resource attributes so plans are fast.

## Week 09: Containers & Orchestration

### Summary
Containerized the PropertyLite app and deployed it to AWS ECS Fargate using Terraform.

- Built a Docker image from `app.py` and pushed it to Amazon ECR
- Provisioned an ECS cluster, task execution role, Fargate task definition, and service with Terraform
- Verified the deployment with a `/health` check on the task's public IP

### Key Takeaways
- Docker packages the app and its dependencies into one portable image
- ECR stores the image; ECS Fargate runs it with no servers to manage
- The task execution role lets ECS pull the image from ECR
- Without a load balancer, the task needs `assign_public_ip = true` to be reachable

### Files
- `Dockerfile`
- `main.tf`
- `task-definition.json`
- `running-task.png`
- `curl-response.png`

## Week 10: CI/CD & DevOps Practices
Built a GitHub Actions workflow to automate the PropertyLite container deployment to AWS.

### Pipeline
The workflow in .github/workflows/deploy.yml:
1. Runs when changes are pushed to main with the configured path filters.
2. Authenticates to AWS using GitHub Actions OIDC.
3. Builds the PropertyLite Docker image.
4. Pushes the image to Amazon ECR.
5. Triggers a new ECS deployment.

### AWS authentication
- Configured an AWS OIDC identity provider for GitHub Actions.
- Created the IAM role github-actions-deploy-role.
- Configured the role's trust policy and permissions for the workflow.
- Used CloudTrail to troubleshoot the trust-policy subject condition. The GitHub repository identity used numeric owner/repository IDs, so I updated the condition to match the actual OIDC claim.

### Verification
Updated the application's /health endpoint to return version 1.1 and verified that the deployed service returned the new version after the workflow ran.

### Key takeaway
GitHub Actions can automate the build-and-deploy process, while OIDC allows the workflow to assume an IAM role without storing long-lived AWS access keys as GitHub secrets.

The Week 10 lab resources were cleaned up after verification, including the Terraform stack, ECR repository, IAM role, and OIDC provider. The workflow was disabled after the lab.

## Week 11: Observability, Well-Architected & Cost Optimization 
Used CloudWatch, SNS, and Cost Explorer to monitor an ECS Fargate workload and investigate AWS costs.

The lab was run in us-west-1. Since earlier lab resources had been removed, I created a small ECS Fargate service using an nginx image for monitoring exercises.

### Lab 11.1: Dashboard and alarm (CLI)
 
- Pushed `dashboard.json` with `aws cloudwatch put-dashboard`, created the SNS topic `training-alerts`, and confirmed my email subscription.
- Created the alarm `high-cpu-property-api` (CPU > 70% for 2 minutes).
- Fixed the handbook typo `training cluster` to `training-cluster`.
- Fargate has no shell, so instead of the Week 6 stress command I deployed a task that runs a busy loop.
- Result: the alarm was `OK` when idle, CPU reached about 99.8%, the alarm went to `ALARM`, and I received the email. The dashboard showed the spike.
 
### Lab 11.2: Cost Explorer
 
Last 7 days, grouped by service, credits excluded:
 
| Service | Cost | Why |
|---|---|---|
| VPC | $0.78 | Public IPv4 charges from an unused Elastic IP ($0.005/hour) |
| ECS | $0.01 | Fargate vCPU and memory hours |
| S3 | $0.0003 | Storage and requests |
 
I found the unused Elastic IP with `aws ec2 describe-addresses` and released it. The Trusted Advisor "Low Utilization EC2 Instances" check is locked on the free tier, and I had no EC2 instances anyway.
 
### Debug Lab 11.3: "No data available"
 
Container Insights was disabled (the default). I enabled it with `aws ecs update-cluster-settings` and redeployed, and the `ECS/ContainerInsights` metrics appeared. The lesson: "no data" usually means the metric was never emitted where you are looking, so check with `list-metrics` before changing the widget.
 
### Deliverable
 
`well-architected-review.md`
 
### Cleanup
 
Deleted the alarm, dashboard, SNS topic, ECS service and cluster, task definitions, security group, and the Elastic IP.


## Week 12: PropertyLite AWS Capstone
Brought the previous weeks' concepts together in a Terraform-managed, production-style AWS architecture for PropertyLite.

The capstone moves beyond a single EC2 instance or standalone Fargate task. It combines networking, container hosting, a relational database, load balancing, secrets management, monitoring, and automated deployment.

Architecture
The application request path is:
Internet
   |
   v
Application Load Balancer
   |
   v
ECS Fargate Service
   |
   v
PropertyLite Flask API
   |
   v
Amazon RDS (MySQL)

The supporting AWS infrastructure includes:
- VPC and subnets: A dedicated VPC with public and private subnets, internet routing, and NAT connectivity.
- Application Load Balancer: Provides the public entry point and distributes requests to the application service.
- ECS Fargate: Runs the containerized PropertyLite API without requiring EC2 container hosts.
- Amazon ECR: Stores the PropertyLite container image.
- Amazon RDS: Hosts the MySQL database used by the API for property listing data.
- AWS Secrets Manager: Stores database credentials for the application.
- IAM and security groups: Control service permissions and network access between components.
- CloudWatch and SNS: Provide monitoring and alerting resources.
- GitHub Actions and OIDC: Automate image publishing and ECS deployments without storing long-lived AWS access keys.
The capstone infrastructure is deployed in us-west-1 and is defined with Terraform.

### Application and database integration
Updated PropertyLite so the API reads property records from the RDS MySQL database when the database configuration is supplied through environment variables. The database contains the rets_property table, which is populated with three seeded sample listings.

The API exposes the following endpoints:
- /health — reports the application health and version.
- /properties — returns the available property records.
- /properties/<id> — returns an individual property record.

### CI/CD workflow
The capstone GitHub Actions workflow is defined in .github/workflows/deploy.yml.
- Supports manual workflow dispatch and pushes to main with configured path filters.
- Uses GitHub OIDC to assume the propertylite-github-deploy-role IAM role.
- Builds the Docker image and pushes SHA-tagged and latest images to the propertylite ECR repository.
- Updates the ECS service to use the new image and forces a new deployment.
- Waits for the ECS service to reach a stable state.

### Deployment verification
Verified the deployed application and infrastructure:
- ECS service reached ACTIVE status with 2 desired tasks and 2 running tasks.
- The deployment reached steady state.
- Both Application Load Balancer targets were healthy.
- /health returned:
{
  "status": "ok",
  "version": "1.2"
}
- /properties returned the three seeded RDS records.
- /properties/R100234 returned the matching individual property record.
- terraform plan reported no changes, confirming that the deployed infrastructure matched the Terraform configuration.

### Key takeaway
The capstone demonstrates how the individual AWS services and practices from Weeks 1–11 fit together into a complete application deployment. Terraform defines the infrastructure, ECS Fargate runs the container, the load balancer handles incoming traffic, RDS stores application data, Secrets Manager protects database credentials, CloudWatch and SNS support monitoring, and GitHub Actions with OIDC automates deployments.

### Walkthrough Link:
[Week 12 Walkthrough](https://drive.google.com/file/d/102gm9hjxL1NZgsimB1ruPoqKNS4LlO9D/view?usp=sharing)
