from functools import lru_cache
from typing import Any

import boto3


@lru_cache
def client(service: str = "bedrock-runtime") -> Any:
    """Cached client: bedrock-runtime or bedrock-agent-runtime."""
    return boto3.client(service)


# same question, same answer: greedy decoding for every Nova call
DETERMINISTIC = {"temperature": 0, "topP": 1}
NOVA_FIELDS = {"inferenceConfig": {"topK": 1}}
