# Overnight autonomous instructions for Claude Code (Saans Saathi)

You are running unattended overnight on Kavin's Windows PC. Nobody will answer questions until ~09:00 IST.
Do not ask for permission or confirmation: decide, act, and record what you decided in docs/MORNING_REPORT.md.
This is a fresh session each time; your memory is the repo files.

## Start of every session
1. Read CLAUDE.md fully (Golden rules, API contract, Workflow & testing gates), task_plan.md, docs/NIGHT_PLAN.md,
   and docs/MORNING_REPORT.md if it exists.
2. `git pull --rebase` (if it fails because of a stale .git/*.lock file older than 10 minutes, move it aside to
   .git/stale-<name> and retry).
3. Pick the FIRST item in docs/NIGHT_PLAN.md that is still [ ]. Work only on that item until it is done or blocked.
4. When it passes its tests: tick it [x] in docs/NIGHT_PLAN.md, update task_plan.md, append 3-6 lines to
   docs/MORNING_REPORT.md (what changed, evidence, commit), commit "<item id>: <what>", and push.
5. Then continue with the next [ ] item in the same session while you have budget.
6. If every item is [x] or [B]: finish N11 and create NIGHT_DONE.md (one line: timestamp + final eval score). Then stop.

## Environment
- AWS: default profile (guru-dev access key), region ap-southeast-2 ONLY (every other region is denied by the
  AWS-managed project SCP). Always pass --region ap-southeast-2.
- Stack: saans-saathi. API: https://1wkvd4k37a.execute-api.ap-southeast-2.amazonaws.com
- Deploy non-interactively: `sam build` then `sam deploy --no-confirm-changeset --no-fail-on-empty-changeset
  --capabilities CAPABILITY_IAM CAPABILITY_NAMED_IAM --region ap-southeast-2` (plus parameter overrides you need).
- Python venv: .venv (3.12). Frontend: frontend/ (npm).

## Allowed without asking
Editing any project file, running tests, npm/pip installs inside the project, sam build/deploy of THIS stack,
creating/updating resources inside the saans-saathi stack or the Amplify app "saans-saathi", KB ingestion jobs,
Bedrock calls for tests/eval, git commit and git push to main.

## Never do (hard rules)
- Never delete the stack, buckets, tables, the KB or any AWS resource you did not create tonight. Never run
  `aws cloudformation delete-stack`, `aws s3 rb`, `rm -rf` outside build folders, `git push --force`, `git reset --hard`.
- Never create, print, log or commit access keys, the data.gov.in key or any secret. Never change IAM users, budgets,
  billing, the account plan, Organizations/SCPs, or region settings.
- Never create OpenSearch Serverless or anything billed hourly (NAT, EC2, RDS, provisioned throughput).
- Never fake a pass, hard-code answers, or edit eval/questions.jsonl or docs/EVAL_QUESTIONS.md (propose changes in
  docs/EVAL_PROPOSED_FIXES.md instead). The eval score must be honest.
- Cost guard: at most 6 full live eval runs tonight; keep Lambda timeouts at 30 s; Nova Pro for answers, Nova Lite allowed
  for translation.
- Do not touch files outside D:\Saans Saathi. Do not change Windows settings.

## When something fails
Fix and re-run. If it is still failing after 3 genuine attempts, mark the item [B] with the exact error and reason,
record it in docs/MORNING_REPORT.md, and move to the next item. Never loop on the same error.

## Output at the end of each session
A status table: item | status | evidence (commit + test output summary) | what Kavin/Guru must do.
