import re
from functools import cache
from pathlib import Path

import pandas as pd

from nz_rental_mcp.rent import WELLINGTON_REGION, newest_file

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
FILE_NAME = re.compile(r"detailed-quarterly-tenancy-.*-([a-z]+)-(\d{4})\.csv")
# Built once by scripts/build_sa2_list.py from Stats NZ's 2018 SA2 boundaries.
SA2_LIST = Path(__file__).with_name("wellington_sa2.csv")


def load_sa2_list():
    return pd.read_csv(SA2_LIST, dtype=str)


def load_quarterly_csv(source):
    data = pd.read_csv(
        source,
        encoding="utf-8-sig",
        thousands=",",
        na_values=["NULL"],
        dtype={"Location Id": str, "Number Of Beds": str},
        usecols=["TimeFrame", "Location Id", "Dwelling Type", "Number Of Beds", "Total Bonds", "Median Rent"],
    )
    # Dates are day first, e.g. 1/07/2026 is the quarter starting 1 July 2026.
    data["TimeFrame"] = pd.to_datetime(data["TimeFrame"], dayfirst=True)
    return data[data["TimeFrame"] == data["TimeFrame"].max()]  # ponytail: latest quarter only


def read_latest_quarterly_file(folder):
    month, path = newest_file(folder, FILE_NAME, "Detailed quarterly report, January 2020 to ...")
    data = load_quarterly_csv(path)
    data.attrs["file_month"] = month.strftime("%B %Y")
    return data


def matching_areas(sa2_list, place):
    """SA2 areas named after the place: 'Karori' matches Karori East, North, Park and South."""
    query = place.strip().lower()
    names = sa2_list["name"].str.lower()
    return sa2_list[(names == query) | names.str.startswith(query + " ")].sort_values("name")


def _quarter(data):
    start = data["TimeFrame"].max()
    return f"{start:%B} to {start + pd.DateOffset(months=2):%B %Y}"


def suburb_rent(data, sa2_list, place, dwelling_type=None, beds=None):
    areas = matching_areas(sa2_list, place)
    if areas.empty:
        return (
            f"No suburb data for '{place}'. Suburb data uses Stats NZ area names, which do not cover "
            "every suburb. If it is in the Wellington region, look up its council "
            "area instead (for example Wellington City) and tell the user you did. "
            "This tool only covers the Wellington region."
        )

    rows = data[
        (data["Dwelling Type"].str.lower() == (dwelling_type or "ALL").lower())
        & (data["Number Of Beds"] == (str(beds) if beds else "ALL"))
    ]
    kind = " ".join(part for part in [f"{beds}-bedroom" if beds else "", (dwelling_type or "").lower()] if part)
    lines = [f"Median agreed weekly rent in {place}{', ' + kind if kind else ''}, {_quarter(data)}:"]
    for code, name in zip(areas["code"], areas["name"]):
        row = rows[rows["Location Id"] == code]
        if row.empty or row["Median Rent"].isna().all():
            lines.append(f"- {name}: no data")
        else:
            rent, leases = row["Median Rent"].iloc[0], row["Total Bonds"].iloc[0]
            lines.append(f"- {name}: ${rent:.0f} (based on {leases:,} leases signed that quarter)")
    lines.append(
        f"Source: MBIE rental bond data ({data.attrs.get('file_month', 'unknown')} file). "
        "This is the rent tenants agreed to pay on new tenancies, not the landlord's asking price."
    )
    return "\n".join(lines)


@cache  # ponytail: read once per server start, like the monthly file
def get_data():
    return read_latest_quarterly_file(DATA_DIR)


def council_name(place):
    """The council area a place name means, if any: 'Porirua' means Porirua City (council first)."""
    query = place.strip().lower()
    for name in sorted(WELLINGTON_REGION):
        if name.lower() == query or name.lower().startswith(query + " "):
            return name
    return None


def council_rent(data, council, dwelling_type=None, beds=None):
    latest = data["Time Frame"].max()
    row = data[(data["Location"] == council) & (data["Time Frame"] == latest)]
    month = pd.Timestamp(latest).strftime("%B %Y")
    lines = [f"Median agreed weekly rent in {council}:"]
    if row.empty:
        lines.append(f"- {month}: no data")
    else:
        rent, leases = row["Median Rent"].iloc[0], row["Lodged Bonds"].iloc[0]
        lines.append(f"- {month}: ${rent} (based on {leases:,} leases signed that month)")
    if dwelling_type or beds:
        lines.append(
            f"There are no figures by bedrooms or dwelling type for {council} as a whole. "
            "They are only available for suburbs, if the user knows which suburb they want."
        )
    lines.append(
        f"Source: MBIE rental bond data ({data.attrs.get('file_month', 'unknown')} file). "
        "This is the rent tenants agreed to pay on new tenancies, not the landlord's asking price."
    )
    return "\n".join(lines)
