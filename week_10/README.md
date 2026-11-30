## Week 10: CI/CD with GitHub Actions + AWS OIDC
 
### What I did
 
- Built a GitHub Actions pipeline: on push to `main`, build the PropertyLite image, push to ECR, and force a new ECS deployment.
- Authenticated to AWS with OIDC (`github-actions-deploy-role`), so no access keys are stored in GitHub.
- Changed `/health` to return `"version": "1.1"` and confirmed it live after the deploy.
Workflow: `.github/workflows/deploy.yml`
 
### Why OIDC is safer than stored keys
 
- No long-lived secret to leak or rotate; credentials are temporary (about 1 hour).
- Trust is limited to this repo and the `main` branch.
- CloudTrail records which repo and ref assumed the role.

### Issues
 
- **`Not authorized to perform sts:AssumeRoleWithWebIdentity`:** GitHub's `sub` claim now includes numeric owner and repo IDs, so my trust policy's exact match failed. Found it in CloudTrail and updated the trust policy.
- **`failed to read dockerfile`:** the Dockerfile was never committed. Committed and pushed it.
- **Handbook names differed from my setup:** used `us-west-1`, `week9-propertylite-cluster` and `week9-property-api-service`.
- **`/health` curl hung:** the app uses port 8080, and the task IP changes on each deploy.

### Cleanup
 
Destroyed the Terraform stack, ECR repo, IAM role and OIDC provider, and disabled the workflow.
