import os
from typing import Any

import boto3


def table(env_name: str) -> Any:
    """DynamoDB table whose name is in the given environment variable."""
    return boto3.resource("dynamodb").Table(os.environ[env_name])
