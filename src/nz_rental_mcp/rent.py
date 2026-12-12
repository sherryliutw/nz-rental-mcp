import os
import re
from datetime import datetime
from functools import cache
from pathlib import Path

import pandas as pd

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def data_dir():
    """The folder holding the rent files: NZ_RENTAL_DATA_DIR if set (e.g. in the
    container image), otherwise the project's data folder."""
    return Path(os.environ.get("NZ_RENTAL_DATA_DIR") or DEFAULT_DATA_DIR)


# The download page blocks programs, so a person downloads the file and puts it in data_dir().
DOWNLOAD_PAGE = "https://www.tenancy.govt.nz/about-tenancy-services/data-and-statistics/rental-bond-data/"
FILE_NAME = re.compile(r"detailed-monthly-tla-tenancy-([a-z]+)-(\d{4})\.csv")
WELLINGTON_REGION = {
    "Wellington City",
    "Lower Hutt City",
    "Upper Hutt City",
    "Porirua City",
    "Kapiti Coast District",
    "Masterton District",
    "Carterton District",
    "South Wairarapa District",
}
MAX_YEARS = 20
MONTH_FORMAT = re.compile(r"\d{4}-(0[1-9]|1[0-2])")


def load_rent_csv(source):
    return pd.read_csv(
        source,
        thousands=",",
        usecols=["Time Frame", "Location", "Lodged Bonds", "Median Rent"],
    )


def newest_file(folder, file_name, description):
    """The file whose name has the latest month, whatever its download time.

    file_name is a pattern whose last two groups are the month name and year."""
    dated = []
    for path in Path(folder).glob("*.csv"):
        match = file_name.fullmatch(path.name)
        try:
            if match:
                dated.append((datetime.strptime(f"{match[1]} {match[2]}", "%B %Y"), path))
        except ValueError:
            pass
    if not dated:
        raise FileNotFoundError(
            f"No rent data file found in {folder}. Download the '{description}' CSV "
            f"from {DOWNLOAD_PAGE} and save it in that folder without renaming it."
        )
    return max(dated)


def read_latest_file(folder):
    month, path = newest_file(folder, FILE_NAME, "By territorial authority")
    data = load_rent_csv(path)
    data.attrs["file_month"] = month.strftime("%B %Y")
    return data


@cache  # ponytail: read once per server start; a new file is picked up after a restart
def get_data():
    return read_latest_file(data_dir())


def _label(month):
    return month.strftime("%B %Y")


def rent_trend(data, area, from_month=None, to_month=None):
    if area not in WELLINGTON_REGION:
        return "This tool only has council-area data for the Wellington region, not suburbs or other regions."
    for month in (from_month, to_month):
        if month is not None and not MONTH_FORMAT.fullmatch(month):
            return f"Invalid month '{month}'. Please use the format YYYY-MM, for example 2026-09."

    latest = pd.Period(data["Time Frame"].max(), "M")
    earliest = latest - 12 * MAX_YEARS
    end = pd.Period(to_month, "M") if to_month else latest
    if from_month:
        months = list(pd.period_range(from_month, end, freq="M"))
        title = f"Median agreed weekly rent in {area}, {_label(months[0]) if months else from_month} to {_label(end)}:"
    else:
        months = [end - 12 * years_ago for years_ago in (3, 2, 1, 0)]
        title = f"Median agreed weekly rent in {area}, {end.strftime('%B')} each year:"
    if not months:
        return "from_month must not be later than to_month."
    if months[0] < earliest:
        return f"This tool can only check the last {MAX_YEARS} years of data (from {_label(earliest)})."

    rows = data[data["Location"] == area]
    by_month = {
        time_frame[:7]: (rent, bonds)
        for time_frame, rent, bonds in zip(rows["Time Frame"], rows["Median Rent"], rows["Lodged Bonds"])
    }

    lines = [title]
    for month in months:
        if str(month) in by_month:
            rent, bonds = by_month[str(month)]
            lines.append(f"- {_label(month)}: ${rent} (based on {bonds:,} leases signed that month)")
        else:
            lines.append(f"- {_label(month)}: no data")

    first, last = by_month.get(str(months[0])), by_month.get(str(months[-1]))
    change = f"Change from {_label(months[0])} to {_label(months[-1])}"
    if first and last:
        lines.append(f"{change}: {(last[0] - first[0]) / first[0] * 100:+.1f}%")
    else:
        lines.append(f"{change}: not available (no data for one of these months)")
    lines.append(
        f"Source: MBIE rental bond data ({data.attrs.get('file_month', 'unknown')} file). "
        "This is the rent tenants agreed to pay on new tenancies, not the landlord's asking price."
    )
    return "\n".join(lines)
