import pytest
from mcp import Client

from nz_rental_mcp.server import mcp

pytestmark = pytest.mark.anyio


async def list_tools():
    async with Client(mcp) as client:
        return {tool.name: tool for tool in (await client.list_tools()).tools}


async def test_tools_list_includes_get_rent_trend():
    assert "get_rent_trend" in await list_tools()


async def test_get_rent_trend_has_description():
    tool = (await list_tools())["get_rent_trend"]
    assert tool.description


async def test_get_rent_trend_requires_area():
    tool = (await list_tools())["get_rent_trend"]
    assert "area" in tool.input_schema.get("required", [])


async def test_get_rent_trend_returns_fake_data_marked_as_fake():
    async with Client(mcp) as client:
        result = await client.call_tool("get_rent_trend", {"area": "Wellington City"})
    assert not result.is_error
    text = result.content[0].text
    assert "Wellington City" in text
    assert "FAKE DATA" in text
