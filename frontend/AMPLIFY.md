# Saans Saathi on Amplify Hosting

## Deploy the mock from GitHub

1. Open [Amplify in ap-southeast-2](https://ap-southeast-2.console.aws.amazon.com/amplify/home?region=ap-southeast-2). Choose **Create new app** and **GitHub**. Authorize the Amplify GitHub app for Kavinm36/Saans-Saathi.
2. Select **Kavinm36/Saans-Saathi** and branch **main**. Select **My app is a monorepo** and enter `frontend` as the app root. Choose **Next**.
3. Name the app **saans-saathi**. Under build settings choose **Edit YAML** and paste [amplify.yml](./amplify.yml). Save it in the console because the repository has no root-level build spec. The output folder is `dist` relative to the app root.
4. Under **Advanced settings** add `VITE_MOCK=true`. Confirm `AMPLIFY_MONOREPO_APP_ROOT=frontend`. Leave `VITE_API_URL` unset. Choose **Next**, review and choose **Save and deploy**.
5. When main shows **Deployed**, open the public HTTPS domain shown for the branch. Copy the branch URL, excluding the AWS console address.

[Amplify monorepo settings](https://docs.aws.amazon.com/amplify/latest/userguide/monorepo-configuration.html)

## Verify the hosted mock

From frontend/ with dependencies and Chrome installed, use PowerShell. Replace the example domain with the branch URL.

```powershell
$env:AMPLIFY_URL = 'https://main.example.amplifyapp.com'
npm test
Remove-Item Env:AMPLIFY_URL
```

The test submits mock questions and feedback, checks all three vehicle verdicts and saves 390×844 browser captures under .screenshots/. Only run this test against mock deployments.

## Connect the backend later

1. In CloudFormation, select the backend stack, choose **Update** and use the current template. Set **AmplifyDomain** to the public frontend origin, including https:// and excluding any path or trailing slash. Preserve other parameters, review and submit. Keep this value on future SAM deployments.
2. Copy **ApiUrl** from stack **Outputs**. In Amplify open **Hosting** → **Environment variables** → **Manage variables**. Set **VITE_API_URL** to that API base URL and **VITE_MOCK** to **false**. Save and redeploy main.
3. Open the site and verify GET /status and POST /ask succeed in browser Network tools without CORS errors. No backend changes are required in mock mode.
