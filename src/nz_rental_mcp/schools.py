import json
import urllib.request
from functools import cache

import pandas as pd

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; nz-rental-mcp)"}
CATALOGUE_URL = (
    "https://catalogue.data.govt.nz/api/3/action/package_show?id=directory-of-educational-institutions"
)
ETHNIC_GROUPS = ["European", "Māori", "Pacific", "Asian", "MELAA", "Other", "International"]
COLUMNS = [
    "School_Id", "Org_Name", "Add1_Suburb", "Territorial_Authority", "Regional_Council",
    "Statistical_Area_2_Description", "Org_Type", "Authority", "CoEd_Status",
    "Enrolment_Scheme", "Total", "Status", *ETHNIC_GROUPS,
]
# Not ordinary local schools, so not useful when choosing where to live.
EXCLUDED_TYPES = {"Correspondence School", "Teen Parent Unit", "Activity Centre", "Specialist School"}
# By year levels: primary = Years 1-6, intermediate = Years 7-8, secondary = Years 9-13.
LEVELS = {
    "primary": {"Contributing", "Full Primary", "Composite"},
    "intermediate": {"Intermediate", "Full Primary", "Composite", "Secondary (Year 7-15)"},
    "secondary": {"Secondary (Year 9-15)", "Secondary (Year 7-15)", "Composite"},
}


def find_schools_csv_link(catalogue):
    # The file name changes every day, so read the link from the data.govt.nz catalogue.
    return next(
        resource["url"]
        for resource in catalogue["result"]["resources"]
        if resource["name"].startswith("Schools Directory")
    )


def load_schools_csv(source):
    return pd.read_csv(source, dtype=str, encoding="utf-8-sig", keep_default_na=False, usecols=COLUMNS)


def _open(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=60)


def download():
    catalogue = json.load(_open(CATALOGUE_URL))
    return load_schools_csv(_open(find_schools_csv_link(catalogue)))


@cache  # ponytail: in memory only, like the rent data
def get_data():
    return download()


def _ethnic_mix(school):
    if not school["Total"]:
        return "no data"
    total = int(school["Total"])
    return ", ".join(
        f"{group} {round(int(school[group]) / total * 100)}%" for group in ETHNIC_GROUPS if school[group]
    )


def _describe(school):
    location = school["Add1_Suburb"] or school["Statistical_Area_2_Description"]
    return "\n".join([
        f"- {school['Org_Name']} ({school['Org_Type']}, {school['Authority']}, {school['CoEd_Status']})",
        f"  Location: {location}, {school['Territorial_Authority']}"
        f" | Roll: {school['Total'] or 'no data'}"
        f" | Enrolment zone: {school['Enrolment_Scheme'].lower() or 'no data'}",
        f"  Ethnic groups: {_ethnic_mix(school)}",
        f"  ERO report: https://ero.govt.nz/institution/{school['School_Id']}/school",
    ])


def find_schools(data, place, level=None):
    query = place.strip().lower()
    region = data[
        (data["Regional_Council"] == "Wellington Region")
        & (data["Status"] == "Open")
        & ~data["Org_Type"].isin(EXCLUDED_TYPES)
    ]
    found = region[
        region["Add1_Suburb"].str.lower().str.contains(query, regex=False)
        | region["Statistical_Area_2_Description"].str.lower().str.contains(query, regex=False)
        | (region["Territorial_Authority"].str.lower() == query)
    ]
    if found.empty:
        return f"No schools found for '{place}'. This tool only covers the Wellington region."
    if level:
        found = found[found["Org_Type"].isin(LEVELS[level])]
        if found.empty:
            return f"There are schools in {place}, but no {level} schools."

    lines = [f"Schools matching '{place}' in the Wellington region ({len(found)} found):"]
    lines += [_describe(school) for _, school in found.sort_values("Org_Name").iterrows()]
    lines.append(
        "Source: Ministry of Education school directory. Each school's ERO report has its review. "
        "Ethnic group percentages can add up to more "
        "than 100% because a student can identify with more than one group."
    )
    return "\n".join(lines)
