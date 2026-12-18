"""Build the frontend, zip it, deploy it to Amplify (manual deploy), and check it is live.

Usage: python scripts/deploy_frontend.py
Env: AWS_REGION (default ap-southeast-2). Uses the default AWS profile.
Never zip with PowerShell Compress-Archive: it writes backslash paths and Amplify serves 404 for the assets.
"""
import re
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

import boto3

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "frontend" / "dist"
ZIP = ROOT / "site.zip"
APP_ID, BRANCH = "d2oi249xkrdm8y", "main"
SITE = f"https://{BRANCH}.{APP_ID}.amplifyapp.com"
REGION = "ap-southeast-2"


def build() -> None:
    subprocess.run("npm run build", cwd=ROOT / "frontend", shell=True, check=True)


def make_zip() -> None:
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(p for p in DIST.rglob("*") if p.is_file()):
            z.write(f, f.relative_to(DIST).as_posix())  # forward slashes, index.html at the root
    names = zipfile.ZipFile(ZIP).namelist()
    print("zip entries:", *names, sep="\n  ")
    assert "index.html" in names and not any("\\" in n for n in names)


def deploy() -> None:
    amplify = boto3.client("amplify", region_name=REGION)
    job = amplify.create_deployment(appId=APP_ID, branchName=BRANCH)
    put = urllib.request.Request(job["zipUploadUrl"], data=ZIP.read_bytes(), method="PUT",
                                 headers={"Content-Type": "application/zip"})
    with urllib.request.urlopen(put, timeout=120) as r:
        print("upload PUT", r.status)
    job_id = job["jobId"]
    amplify.start_deployment(appId=APP_ID, branchName=BRANCH, jobId=job_id)
    for _ in range(60):
        status = amplify.get_job(appId=APP_ID, branchName=BRANCH, jobId=job_id)["job"]["summary"]["status"]
        print("job", job_id, status)
        if status in ("SUCCEED", "FAILED", "CANCELLED"):
            break
        time.sleep(5)
    assert status == "SUCCEED", status


def fetch(url: str) -> tuple[int, str, str]:
    with urllib.request.urlopen(url, timeout=30) as r:
        return r.status, r.headers.get("content-type", ""), r.read().decode("utf-8", "replace")


def check_live() -> None:
    code, ctype, html = fetch(SITE)
    print("GET /", code, ctype)
    js = re.search(r'src="(/assets/[^"]+\.js)"', html).group(1)
    code, ctype, _ = fetch(SITE + js)
    print("GET", js, code, ctype)
    assert code == 200 and "javascript" in ctype, (code, ctype)


if __name__ == "__main__":
    build()
    make_zip()
    deploy()
    check_live()
    print("live:", SITE)
    sys.exit(0)
