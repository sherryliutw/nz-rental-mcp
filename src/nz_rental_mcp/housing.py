import json
from functools import cache

import pandas as pd

from nz_rental_mcp.rent import WELLINGTON_REGION
from nz_rental_mcp.schools import _open

CATALOGUE_URL = (
    "https://catalogue.data.govt.nz/api/3/action/package_show?id=local-housing-statistics-dashboard"
)
SERIES = "Rent affordability index"
PERIODS = [(1, "1 year"), (5, "5 years"), (10, "10 years")]  # the periods HUD reports


def find_housing_csv_link(catalogue):
    return next(
        resource["url"]
        for resource in catalogue["result"]["resources"]
        if resource["name"].startswith("Local_Housing_Stats")
    )


def load_housing_csv(source):
    data = pd.read_csv(source, encoding="utf-8-sig", usecols=["Group_Name", "date", "series", "value"])
    return data[data["series"] == SERIES]


def download():
    catalogue = json.load(_open(CATALOGUE_URL))
    return load_housing_csv(_open(find_housing_csv_link(catalogue)))


@cache  # ponytail: in memory only, like the other data
def get_data():
    return download()


def _label(day):
    return day.strftime("%B %Y")


def _direction(change):
    if change > 0:
        return "more affordable (incomes grew faster than rents)"
    if change < 0:
        return "less affordable (rents grew faster than incomes)"
    return "no change"


def affordability_change(data, area):
    if area not in WELLINGTON_REGION:
        return "This tool only has council-area data for the Wellington region, not suburbs or other regions."

    latest = pd.Timestamp(data["date"].max())
    rows = data[data["Group_Name"] == area]
    index = dict(zip(rows["date"], rows["value"]))
    now = index.get(latest.strftime("%Y-%m-%d"))

    lines = [f"Rent affordability in {area} (HUD Rental Affordability Index), latest data: {_label(latest)}"]
    for years, name in PERIODS:
        start = latest - pd.DateOffset(years=years)
        then = index.get(start.strftime("%Y-%m-%d"))
        span = f"- {name} ({_label(start)} to {_label(latest)})"
        if now is None or then is None:
            lines.append(f"{span}: no data")
        else:
            # HUD's change is the later index value minus the earlier one.
            change = (now - then) * 100
            lines.append(f"{span}: {change:+.1f}%, {_direction(change)}")
    lines.append(
        "This index shows change over time within one area only. "
        "It cannot compare affordability between areas."
    )
    lines.append("Source: HUD Local Housing Statistics.")
    return "\n".join(lines)
