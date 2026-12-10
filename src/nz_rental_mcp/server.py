from typing import Literal

from mcp.server import MCPServer

from nz_rental_mcp import housing, rent, schools, suburbs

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
    use its council area instead and tell the user you did. For current suburb rents, use get_rent.
    Do not mention this limit otherwise.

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


@mcp.tool()
def get_rent(
    place: str,
    dwelling_type: Literal["House", "Apartment", "Flat", "Room", "Boarding House"] | None = None,
    beds: Literal["1", "2", "3", "4", "5+"] | None = None,
) -> str:
    """Current median agreed weekly rent for a place in the Wellington region: a council area
    (e.g. Porirua City, Wellington City) or a suburb (e.g. Thorndon, Karori).

    For a suburb: the latest quarter, optionally by dwelling type and number of bedrooms. A suburb
    name can match several statistical areas (e.g. Karori East, Karori North); each is listed.
    For a council area: the latest month, with no bedroom or dwelling type figures.
    If a suburb is not found, look up its council area instead and tell the user you did.
    For changes over time, use get_rent_trend.
    """
    try:
        council = suburbs.council_name(place)
        if council:
            return suburbs.council_rent(rent.get_data(), council, dwelling_type, beds)
        return suburbs.suburb_rent(suburbs.get_data(), suburbs.load_sa2_list(), place, dwelling_type, beds)
    except FileNotFoundError as error:
        return str(error)
