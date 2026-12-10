import io

import pandas as pd

import pytest

from nz_rental_mcp import housing, rent, schools, suburbs

# A tiny slice of the real monthly TLA file, so tests never touch the network.
# Porirua has no row for September 2024 on purpose (a missing month).
SAMPLE_CSV = """"Time Frame","Location Id","Location","Lodged Bonds","Median Rent"
"2006-09-01","47","Wellington City","1,203","300"
"2006-10-01","47","Wellington City","1,150","305"
"2023-09-01","47","Wellington City","700","500"
"2024-09-01","47","Wellington City","720","520"
"2025-09-01","47","Wellington City","813","550"
"2026-04-01","47","Wellington City","738","590"
"2026-05-01","47","Wellington City","804","590"
"2026-06-01","47","Wellington City","801","560"
"2026-07-01","47","Wellington City","831","560"
"2026-08-01","47","Wellington City","669","590"
"2026-09-01","47","Wellington City","663","550"
"2023-09-01","44","Porirua City","60","450"
"2025-09-01","44","Porirua City","66","480"
"2026-09-01","44","Porirua City","63","500"
"2026-09-01","76","Auckland","4,653","640"
"""


@pytest.fixture
def rent_data():
    return rent.load_rent_csv(io.StringIO(SAMPLE_CSV))


@pytest.fixture(autouse=True)
def rent_reads(monkeypatch, tmp_path):
    """Point the rent data folder at a temporary folder holding the sample file,
    and record each time the file is read."""
    (tmp_path / "detailed-monthly-tla-tenancy-november-2026.csv").write_text(SAMPLE_CSV)
    monkeypatch.setattr(rent, "DATA_DIR", tmp_path)
    calls = []
    real_read = rent.read_latest_file

    def counting_read(folder):
        calls.append(1)
        return real_read(folder)

    monkeypatch.setattr(rent, "read_latest_file", counting_read)
    rent.get_data.cache_clear()
    return calls


# A tiny slice of the real schools directory.
# St Teresa's has no suburb and no roll on purpose; two rows must always be left out
# (a correspondence school and a proposed school), and one school is outside the region.
SAMPLE_SCHOOLS_CSV = """School_Id,Org_Name,Add1_Suburb,Territorial_Authority,Regional_Council,Statistical_Area_2_Description,Org_Type,Authority,CoEd_Status,Enrolment_Scheme,Total,European,Māori,Pacific,Asian,MELAA,Other,International,Status
3040,Thorndon School,Thorndon,Wellington City,Wellington Region,Thorndon South,Full Primary,State,Co-Educational,Yes,200,120,20,10,40,6,2,2,Open
272,Wellington Girls' College,Thorndon,Wellington City,Wellington Region,Thorndon South,Secondary (Year 9-15),State,Girls School,Yes,1416,800,150,100,300,40,10,16,Open
498,Te Aho o Te Kura Pounamu,Thorndon,Wellington City,Wellington Region,Thorndon South,Correspondence School,State,Co-Educational,No,9129,5000,2000,1000,800,100,100,129,Open
2874,Karori Normal School,Karori,Wellington City,Wellington Region,Karori East,Full Primary,State,Co-Educational,Yes,621,400,40,20,140,10,6,5,Open
3024,St Teresa's School (Karori),,Wellington City,Wellington Region,Karori South,Full Primary,State : Integrated,Co-Educational,No,,,,,,,,,Open
2700,Porirua East School,Cannons Creek,Porirua City,Wellington Region,Cannons Creek East,Contributing,State,Co-Educational,No,150,10,50,80,5,2,1,2,Open
9999,New Porirua School,Aotea,Porirua City,Wellington Region,Aotea,Full Primary,State,Co-Educational,No,,,,,,,,,Proposed
544,Al-Madinah School,Mangere,Auckland,Auckland Region,Mangere Central,Composite,State : Integrated,Co-Educational,No,500,0,0,100,300,90,10,0,Open
"""


@pytest.fixture
def school_data():
    return schools.load_schools_csv(io.StringIO(SAMPLE_SCHOOLS_CSV))


@pytest.fixture(autouse=True)
def school_downloads(monkeypatch):
    """Replace the real schools download with the sample data and record each call."""
    calls = []

    def fake_download():
        calls.append(1)
        return schools.load_schools_csv(io.StringIO(SAMPLE_SCHOOLS_CSV))

    monkeypatch.setattr(schools, "download", fake_download)
    schools.get_data.cache_clear()
    return calls


# A tiny slice of HUD Local Housing Statistics (long format: one value per row).
# Porirua has no June 2019 row on purpose (a missing quarter).
SAMPLE_HOUSING_CSV = """Group_ID,Group_Type,Group_Name,date,year,series,value,prefix,ethnicity,theme
47,TA,Wellington City,2014-06-30,2014,Rent affordability index,1.0574,index,,Affordability
47,TA,Wellington City,2019-06-30,2019,Rent affordability index,1.0143,index,,Affordability
47,TA,Wellington City,2023-06-30,2023,Rent affordability index,1.1352,index,,Affordability
47,TA,Wellington City,2024-06-30,2024,Rent affordability index,1.1655,index,,Affordability
47,TA,Wellington City,2024-06-30,2024,Rent affordability index annual change,0.0303,index,,Affordability
44,TA,Porirua City,2014-06-30,2014,Rent affordability index,1.0673,index,,Affordability
44,TA,Porirua City,2023-06-30,2023,Rent affordability index,0.9608,index,,Affordability
44,TA,Porirua City,2024-06-30,2024,Rent affordability index,0.9809,index,,Affordability
76,TA,Auckland,2024-06-30,2024,Rent affordability index,1.2000,index,,Affordability
"""


@pytest.fixture
def housing_data():
    return housing.load_housing_csv(io.StringIO(SAMPLE_HOUSING_CSV))


@pytest.fixture(autouse=True)
def housing_downloads(monkeypatch):
    """Replace the real HUD download with the sample data and record each call."""
    calls = []

    def fake_download():
        calls.append(1)
        return housing.load_housing_csv(io.StringIO(SAMPLE_HOUSING_CSV))

    monkeypatch.setattr(housing, "download", fake_download)
    housing.get_data.cache_clear()
    return calls


# A tiny slice of the quarterly SA2 rent file and of the Wellington SA2 list.
# Only the newest quarter (1/07/2026) should be used. Karori South has no rows and
# Karori Park's 2-bedroom house median is NULL on purpose (missing data).
SAMPLE_QUARTERLY_CSV = """TimeFrame,Location Id,Dwelling Type,Number Of Beds,Total Bonds,Median Rent
1/07/2026,250400,ALL,ALL,120,620
1/07/2026,250400,Apartment,2,15,700
1/07/2026,250400,House,3,9,900
1/04/2026,250400,ALL,ALL,110,600
1/07/2026,249400,ALL,ALL,60,650
1/07/2026,249400,House,2,12,640
1/07/2026,249500,ALL,ALL,45,680
1/07/2026,249600,ALL,ALL,30,700
1/07/2026,249600,House,2,3,NULL
"""
SAMPLE_SA2_CSV = """code,name
250400,Thorndon
249400,Karori East
249500,Karori North
249600,Karori Park
249700,Karori South
"""


@pytest.fixture
def quarterly_data():
    return suburbs.load_quarterly_csv(io.StringIO(SAMPLE_QUARTERLY_CSV))


@pytest.fixture
def sa2_list():
    return pd.read_csv(io.StringIO(SAMPLE_SA2_CSV), dtype=str)


@pytest.fixture(autouse=True)
def quarterly_folder(monkeypatch, tmp_path):
    """Point the quarterly data folder at a temporary folder holding the sample file."""
    folder = tmp_path / "quarterly"
    folder.mkdir()
    (folder / "detailed-quarterly-tenancy-q1-2020q3-november-2026.csv").write_text(SAMPLE_QUARTERLY_CSV)
    monkeypatch.setattr(suburbs, "DATA_DIR", folder)
    suburbs.get_data.cache_clear()
    return folder
