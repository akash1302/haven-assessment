"""B3: the check_plan MCP tool, called through a real MCP client connected in-process."""
import asyncio
from pathlib import Path

from mcp import Client

from mcp_server.server import create_server

REPO_ROOT = Path(__file__).resolve().parent.parent


def call_check_plan(path: str):
    async def _call():
        async with Client(create_server(plan_root=REPO_ROOT)) as client:
            return await client.call_tool("check_plan", {"path": path})

    return asyncio.run(_call())


def test_check_plan_tool_returns_missing_addresses():
    result = call_check_plan("fixtures/plan.json")

    assert result.is_error is False
    assert result.structured_content["passed"] is False
    assert result.structured_content["missing"] == [
        "aws_lambda_function.mls_feed_sync",
        "aws_s3_bucket.listing_media",
        "aws_s3_bucket.scratch",
    ]
    assert result.structured_content["checked_count"] == 7
    assert result.structured_content["idempotency_key"].startswith("sha256:")


def test_check_plan_tool_refuses_paths_outside_plan_root():
    result = call_check_plan("../../../etc/passwd.json")

    assert result.is_error is True
    assert "outside the allowed plan directory" in result.content[0].text
