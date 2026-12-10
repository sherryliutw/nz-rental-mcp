import pytest
from mcp import Client

from nz_rental_mcp import rent, suburbs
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


async def test_get_rent_trend_time_window_is_optional():
    tool = (await list_tools())["get_rent_trend"]
    assert tool.input_schema.get("required") == ["area"]
    assert {"from_month", "to_month"} <= tool.input_schema["properties"].keys()


async def test_get_rent_trend_returns_real_figures():
    async with Client(mcp) as client:
        result = await client.call_tool("get_rent_trend", {"area": "Wellington City"})
    assert not result.is_error
    text = result.content[0].text
    assert "September 2026: $550" in text
    assert "FAKE" not in text


async def test_rent_trend_description_says_to_use_council_for_suburbs():
    description = (await list_tools())["get_rent_trend"].description.lower()
    assert "suburb" in description
    assert "use its council area" in description


async def test_tools_list_includes_find_schools():
    assert "find_schools" in await list_tools()


async def test_find_schools_level_is_optional():
    tool = (await list_tools())["find_schools"]
    assert tool.input_schema.get("required") == ["place"]
    assert "level" in tool.input_schema["properties"]


async def test_missing_rent_file_explains_where_to_download_it(monkeypatch, tmp_path):
    monkeypatch.setattr(rent, "DATA_DIR", tmp_path / "empty")
    async with Client(mcp) as client:
        result = await client.call_tool("get_rent_trend", {"area": "Wellington City"})
    assert not result.is_error
    text = result.content[0].text
    assert "tenancy.govt.nz" in text
    assert "By territorial authority" in text
    assert str(tmp_path / "empty") in text


async def test_server_instructions_say_not_to_offer_further_help():
    async with Client(mcp) as client:
        instructions = client.instructions or ""
    assert "do not end your answer by offering" in instructions.lower()


async def test_tools_list_includes_get_rent_affordability_change():
    assert "get_rent_affordability_change" in await list_tools()


async def test_affordability_description_says_compare_areas_by_rent():
    description = (await list_tools())["get_rent_affordability_change"].description
    assert "get_rent_trend" in description


async def test_tools_list_includes_get_rent():
    assert "get_rent" in await list_tools()


async def test_get_rent_only_place_is_required():
    tool = (await list_tools())["get_rent"]
    assert tool.input_schema.get("required") == ["place"]
    assert {"dwelling_type", "beds"} <= tool.input_schema["properties"].keys()


async def test_missing_quarterly_file_explains_where_to_download_it(monkeypatch, tmp_path):
    monkeypatch.setattr(suburbs, "DATA_DIR", tmp_path / "empty")
    async with Client(mcp) as client:
        result = await client.call_tool("get_rent", {"place": "Thorndon"})
    assert not result.is_error
    text = result.content[0].text
    assert "Detailed quarterly report" in text
    assert str(tmp_path / "empty") in text
