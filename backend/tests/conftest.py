import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from unittest.mock import MagicMock  # noqa: E402

import boto3  # noqa: E402
import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def no_real_aws(monkeypatch):
    monkeypatch.setenv("CORPUS_BUCKET", "test-bucket")
    fake = MagicMock()
    fake.converse.side_effect = RuntimeError("no AWS in tests")
    fake.generate_presigned_url.return_value = "https://signed.example/raw.pdf"
    monkeypatch.setattr(boto3, "client", lambda *a, **k: fake)
    monkeypatch.setattr(boto3, "resource", MagicMock(side_effect=RuntimeError("no AWS in tests")))
