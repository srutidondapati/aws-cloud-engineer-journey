#!/bin/bash
# Run one SQL statement inside the VPC through a one-off ECS task.
# usage: source dbq.sh ; dbq "<SQL>" [db-host-override]
export AWS_DEFAULT_REGION=us-west-1
TF="$HOME/aws-cloud-engineer-journey/week_12/terraform"
CLUSTER=$(terraform -chdir="$TF" output -raw cluster_name)
SUBNET=$(terraform -chdir="$TF" output -json private_subnet_ids | python3 -c "import sys,json;print(json.load(sys.stdin)[0])")
ECS_SG=$(terraform -chdir="$TF" output -raw ecs_security_group_id)

dbq() {
  local OVR ARN
  OVR=$(SQL="$1" HOST="${2:-}" python3 - <<'PY'
import json, os
code = ("import os,pymysql;"
        "c=pymysql.connect(host=os.environ['DB_HOST'],user=os.environ['DB_USER'],password=os.environ['DB_PASSWORD'],database=os.environ.get('DB_NAME','training_data'));"
        "cur=c.cursor();cur.execute(os.environ['SQLQ']);"
        "print('RESULT',cur.fetchall() if cur.description else cur.rowcount);c.commit()")
env = [{"name": "SQLQ", "value": os.environ["SQL"]}]
if os.environ["HOST"]:
    env.append({"name": "DB_HOST", "value": os.environ["HOST"]})
print(json.dumps({"containerOverrides": [{"name": "propertylite", "command": ["python3", "-c", code], "environment": env}]}))
PY
)
  ARN=$(aws ecs run-task --cluster "$CLUSTER" --launch-type FARGATE --task-definition propertylite \
    --network-configuration "awsvpcConfiguration={subnets=[$SUBNET],securityGroups=[$ECS_SG],assignPublicIp=DISABLED}" \
    --overrides "$OVR" --query "tasks[0].taskArn" --output text)
  aws ecs wait tasks-stopped --cluster "$CLUSTER" --tasks "$ARN"
  sleep 5
  aws logs tail /ecs/propertylite --since 15m --log-stream-name-prefix "app/propertylite/${ARN##*/}" | tail -n 4
}
