from mcp.server import MCPServer

mcp = MCPServer("nz-rental")


@mcp.tool()
def get_rent_trend(area: str) -> str:
    """Get the recent median weekly rent trend for a Wellington-region area,
    e.g. "Wellington City", "Lower Hutt" or "Porirua"."""
    # ponytail: hard-coded placeholder; step 2 replaces it with MBIE rental bond data
    return (
        f"FAKE DATA (placeholder, not real figures) for {area}: "
        "median weekly rent $600, up 2% on last year."
    )
