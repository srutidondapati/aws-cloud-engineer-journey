# Depth Item 73: Secrets Manager

## Overview
This depth item demonstrates how PropertyLite securely manages its RDS database credentials using AWS Secrets Manager.

Instead of storing a manually managed database password in the application configuration, RDS generates and manages the master user password in Secrets Manager. The ECS task definition references the secret through its ARN, allowing ECS to retrieve the credentials when a task starts.

The application receives the database credentials as environment variables without requiring the password to be hardcoded in the source code or Docker image.

## Implementation
RDS manages the master password through:
``manage_master_user_password = true``

The ECS task definition references the secret using its ARN:
- DB_HOST and DB_NAME are regular environment variables.
- DB_USER and DB_PASSWORD are retrieved from Secrets Manager.
- The ECS task execution role has permission to retrieve the secret.

## Verification
The following checks verify that credentials are referenced securely and are not unnecessarily exposed.

| Check | Command / Purpose | Expected Result |
|---------|---------|----------------|
| ECS Task Definition | `aws ecs describe-task-definition` - Verify that the database password is sourced from AWS Secrets Manager rather than stored directly in the task definition. | Password uses a Secrets Manager ARN, not a plaintext value. |
| Terraform State | Inspect password-related attributes in Terraform state without printing values. | No populated plaintext password. |
| Docker Image | `docker image inspect propertylite` - Check that database credentials are not embedded in the container image. | No database credentials baked into the image. |
| Repository | `git grep -n -i -E 'password|DB_PASSWORD' -- week_12 propertylite` - Search source code and configuration files for hardcoded passwords. | References only; no hardcoded password. |
| RDS Secret | `aws rds describe-db-instances` - Verify that the RDS instance is configured with a managed secret. | Secret ARN and status are present and active. |
| IAM Permissions | `aws iam get-role-policy` - Ensure the ECS task role can retrieve the secret and that access is properly scoped. | `secretsmanager:GetSecretValue` restricted to the database secret. |
| CloudWatch Logs | Search `/ecs/propertylite` for password-related log entries. | No password-related log entries. |

## Important Commands

Check the ECS task definition:

``aws ecs describe-task-definition --region us-west-1 \
  --task-definition propertylite \
  --query "taskDefinition.containerDefinitions[0].[environment,secrets]" \
  --output json``

Check RDS secret status:

``aws rds describe-db-instances --region us-west-1 \
  --db-instance-identifier propertylite-db \
  --query 'DBInstances[0].MasterUserSecret.[SecretArn,SecretStatus]' \
  --output table``

Check IAM permissions:

``aws iam get-role-policy \
  --role-name propertylite-ecs-execution-role \
  --policy-name read-db-secret \
  --query 'PolicyDocument.Statement[*].[Effect,Action,Resource]' \
  --output json``

Check application logs:

``aws logs tail /ecs/propertylite --since 1h \
  | grep -i password \
  || echo "no password in logs"``

## Runtime Verification

The deployed application successfully returned three property records through:

``curl http://$ALB/properties``

This demonstrates that the application can connect to RDS and retrieve data. Combined with the ECS secret reference and IAM permissions, this supports the Secrets Manager integration.

## Remaining Security Considerations
- DB_HOST and DB_NAME remain regular environment variables because they are not credentials.
- alert_email is stored in the uncommitted terraform.tfvars file.
- AWS administrators or principals with sufficient IAM permissions can still retrieve the secret.
- Application logs and environment variables must be handled carefully to avoid accidental exposure.
- A dedicated, least-privilege database user would be preferable to using the RDS master account.

## Conclusion

This implementation uses RDS-managed credentials and AWS Secrets Manager instead of hardcoding the database password. ECS retrieves the secret through its task execution role at startup, allowing the Flask application to connect to RDS securely.
