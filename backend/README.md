# Backend

Run from `backend/`. Needs Python 3.12, AWS CLI v2, SAM CLI and AWS credentials.

```sh
sam validate --lint --region ap-southeast-2
sam build
sam deploy --guided --stack-name saans-saathi --region ap-southeast-2
```

After the first deploy: `sam build && sam deploy`.
To allow the Amplify site: `sam deploy --parameter-overrides AmplifyDomain=https://<branch>.<app>.amplifyapp.com`

Get the API URL:

```sh
aws cloudformation describe-stacks --stack-name saans-saathi --region ap-southeast-2 --query "Stacks[0].Outputs[?OutputKey=='ApiUrl'].OutputValue" --output text
```

Tests (from the repo root):

```sh
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r backend/requirements-dev.txt
.venv\Scripts\python -m pytest backend/tests -q
```
