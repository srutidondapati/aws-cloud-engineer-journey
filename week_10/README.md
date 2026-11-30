## Week 10: CI/CD with GitHub Actions + AWS OIDC
 
### Implementation
 
- GitHub Actions workflow: Created an automated pipeline triggered by pushes to main.
- AWS authentication with OIDC: Configured GitHub Actions to assume the github-actions-deploy-role IAM role using temporary credentials.
- Docker image build: Built the PropertyLite application image from the propertylite/ directory.
- Amazon ECR: Tagged and pushed the updated image to the property-api repository.
- Amazon ECS deployment: Triggered a new deployment of the week9-property-api-service service in the week9-propertylite-cluster cluster.
- Deployment verification: Updated the /health endpoint to return a version number and verified that version 1.1 was running after deployment.
 
### Why OIDC is safer than stored keys
 
- Temporary credentials: AWS credentials are generated for the workflow session rather than stored as long-lived access keys.
- Restricted access: Trust is limited to this repo and the `main` branch.
- Improved visibility: CloudTrail records which repo and ref assumed the role.

### Issues
 
- **`Not authorized to perform sts:AssumeRoleWithWebIdentity`:** GitHub's `sub` claim now includes numeric owner and repo IDs, so my trust policy's exact match failed. Found it in CloudTrail and updated the trust policy.
- **`failed to read dockerfile`:** the Dockerfile was never committed. Committed and pushed it.
- **Handbook names differed from my setup:** used `us-west-1`, `week9-propertylite-cluster` and `week9-property-api-service`.
- **`/health` curl hung:** the app uses port 8080, and the task IP changes on each deploy.

### Cleanup
 
Destroyed the Terraform stack, ECR repo, IAM role and OIDC provider, and disabled the workflow.
