# Saans Saathi: show the live AWS backend for the demo video (no secrets, no account IDs).
$R = "ap-southeast-2"
function H($t) { Write-Host ""; Write-Host "=== $t ===" -ForegroundColor Yellow }

H "1. Everything is one AWS SAM / CloudFormation stack (Sydney)"
aws cloudformation describe-stack-resources --stack-name saans-saathi --region $R --query "StackResources[].[ResourceType,LogicalResourceId]" --output table
Read-Host "Enter for next"

H "2. Amazon Bedrock Knowledge Base on S3 Vectors (official CAQM orders)"
aws bedrock-agent list-knowledge-bases --region $R --query "knowledgeBaseSummaries[].[name,status]" --output table
Read-Host "Enter for next"

H "3. AWS Lambda functions"
aws lambda list-functions --region $R --query "Functions[?contains(FunctionName,'saans')].[FunctionName,Runtime]" --output table
Read-Host "Enter for next"

H "4. Live request logs from the question you just asked (CloudWatch)"
$fn = aws lambda list-functions --region $R --query "Functions[?contains(FunctionName,'Ask')].FunctionName | [0]" --output text
aws logs tail "/aws/lambda/$fn" --since 10m --region $R --format short | Select-Object -Last 8
Read-Host "Enter for next"

H "5. Amazon DynamoDB tables + EventBridge AQI schedule + Amplify hosting"
aws dynamodb list-tables --region $R --output table
aws scheduler list-schedules --region $R --query "Schedules[].[Name,State]" --output table
aws amplify list-apps --region $R --query "apps[].[name,defaultDomain]" --output table
