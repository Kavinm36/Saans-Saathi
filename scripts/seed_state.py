"""Write data/grap_state.json into the grap_state table as item id="current", then print it.

Env: STATE_TABLE (optional; default: the saans-saathi stack's GrapStateTable), AWS_REGION.
"""
import json
import os
import sys
from pathlib import Path

import boto3

REGION = os.environ.get("AWS_REGION", "ap-southeast-2")
SEED = Path(__file__).resolve().parents[1] / "data" / "grap_state.json"


def table_name() -> str:
    if os.environ.get("STATE_TABLE"):
        return os.environ["STATE_TABLE"]
    cfn = boto3.client("cloudformation", region_name=REGION)
    res = cfn.describe_stack_resource(StackName="saans-saathi", LogicalResourceId="GrapStateTable")
    return res["StackResourceDetail"]["PhysicalResourceId"]


def main() -> int:
    item = {"id": "current", **json.loads(SEED.read_text(encoding="utf-8"))}
    table = boto3.resource("dynamodb", region_name=REGION).Table(table_name())
    table.put_item(Item=item)
    stored = table.get_item(Key={"id": "current"}, ConsistentRead=True)["Item"]
    print(json.dumps(stored, default=int, ensure_ascii=False, indent=1))
    return 0 if {k: stored.get(k) for k in item} == item else 1


if __name__ == "__main__":
    sys.exit(main())
