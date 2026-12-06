from mcp.server import MCPServer

from nz_rental_mcp import rent

mcp = MCPServer("nz-rental")


@mcp.tool()
def get_rent_trend(area: str, from_month: str | None = None, to_month: str | None = None) -> str:
    """Median weekly rent trend for an area in the Wellington region, from MBIE rental bond data.

    area: official council area name, one of Wellington City, Lower Hutt City, Upper Hutt City,
    Porirua City, Kapiti Coast District, Masterton District, Carterton District, South Wairarapa District.

    Without from_month: compares the latest month (or to_month) with the same month in each of
    the previous 3 years. Use this when the user has not asked for a specific period.
    With from_month: lists every month from from_month to to_month (default: the latest month).
    Months use the format YYYY-MM. Only the last 20 years of data are available.
    """
    return rent.rent_trend(rent.get_data(), area, from_month, to_month)
