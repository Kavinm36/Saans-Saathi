from functools import lru_cache
from typing import Any

import boto3


@lru_cache
def client(service: str = "bedrock-runtime") -> Any:
    """Cached client: bedrock-runtime or bedrock-agent-runtime."""
    return boto3.client(service)
