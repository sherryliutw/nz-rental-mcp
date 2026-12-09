import re
import urllib.request
from functools import cache
from pathlib import Path

import pandas as pd

DOWNLOAD_PAGE = "https://www.tenancy.govt.nz/about-tenancy-services/data-and-statistics/rental-bond-data/"
DATA_DIR = Path(__file__).resolve().parents[2] / "data"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; nz-rental-mcp)"}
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


def find_latest_csv_link(html):
    # The file name changes every month, so read the link from the download page.
    return re.search(r'href="([^"]*detailed-monthly-tla-tenancy[^"]*\.csv[^"]*)"', html).group(1)


def load_rent_csv(source):
    return pd.read_csv(
        source,
        thousands=",",
        usecols=["Time Frame", "Location", "Lodged Bonds", "Median Rent"],
    )


def _open(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=60)


def download():
    html = _open(DOWNLOAD_PAGE).read().decode()
    return load_rent_csv(_open(find_latest_csv_link(html)))


@cache  # ponytail: in memory only, re-downloaded after a restart; disk cache comes in step 6
def get_data():
    return download()


def read_latest_file(folder):
    raise NotImplementedError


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
        title = f"Median weekly rent in {area}, {_label(months[0]) if months else from_month} to {_label(end)}:"
    else:
        months = [end - 12 * years_ago for years_ago in (3, 2, 1, 0)]
        title = f"Median weekly rent in {area}, {end.strftime('%B')} each year:"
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
            lines.append(f"- {_label(month)}: ${rent} ({bonds:,} new bonds)")
        else:
            lines.append(f"- {_label(month)}: no data")

    first, last = by_month.get(str(months[0])), by_month.get(str(months[-1]))
    change = f"Change from {_label(months[0])} to {_label(months[-1])}"
    if first and last:
        lines.append(f"{change}: {(last[0] - first[0]) / first[0] * 100:+.1f}%")
    else:
        lines.append(f"{change}: not available (no data for one of these months)")
    lines.append("Source: MBIE rental bond data. These are statistics on new bonds lodged, not current listing prices.")
    return "\n".join(lines)
