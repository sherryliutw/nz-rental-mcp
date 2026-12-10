from typing import Literal

from mcp.server import MCPServer

from nz_rental_mcp import housing, rent, schools

mcp = MCPServer(
    "nz-rental",
    instructions=(
        "Answer the user's question with the data the tools return.\n"
        "Do not end your answer by offering further searches or other help."
    ),
)


@mcp.tool()
def get_rent_trend(area: str, from_month: str | None = None, to_month: str | None = None) -> str:
    """Median weekly rent trend for an area in the Wellington region, from MBIE rental bond data.

    area: official council area name, one of Wellington City, Lower Hutt City, Upper Hutt City,
    Porirua City, Kapiti Coast District, Masterton District, Carterton District, South Wairarapa District.
    Data exists only at council-area level. If the user asks about a suburb (e.g. Thorndon, Karori),
    tell them only council-area data is available. Do not answer with the council's figures
    unless the user then asks for them. Do not mention this limit otherwise.

    Without from_month: compares the latest month (or to_month) with the same month in each of
    the previous 3 years. Use this when the user has not asked for a specific period.
    With from_month: lists every month from from_month to to_month (default: the latest month).
    Months use the format YYYY-MM. Only the last 20 years of data are available.
    """
    try:
        data = rent.get_data()
    except FileNotFoundError as error:
        return str(error)
    return rent.rent_trend(data, area, from_month, to_month)


@mcp.tool()
def find_schools(
    place: str, level: Literal["primary", "intermediate", "secondary"] | None = None
) -> str:
    """List ordinary schools in the Wellington region, with:
    school type, state/state-integrated/private, co-ed or single-sex, roll, enrolment zone,
    ethnic mix and a link to the school's ERO review.

    place: a suburb (e.g. Thorndon, Karori), a Stats NZ SA2 area name, or a council area
    (e.g. Porirua City). Partial suburb names match.
    level (optional): primary = Years 1-6, intermediate = Years 7-8, secondary = Years 9-13.
    """
    return schools.find_schools(schools.get_data(), place, level)


@mcp.tool()
def get_rent_affordability_change(area: str) -> str:
    """How rent affordability has changed over 1, 5 and 10 years in a Wellington-region
    council area, from HUD's Rental Affordability Index (income growth compared with rent growth).

    area: the same official council area names as get_rent_trend. Council-area data only; if the
    user asks about a suburb, say only council-area data is available. Do not mention this otherwise.
    The index only shows change over time within one area. Do not use it to say which area is
    more affordable. To compare areas, use get_rent_trend to compare rents, so users can judge
    them against their own income. Only mention this limit when the user compares areas.
    """
    return housing.affordability_change(housing.get_data(), area)
