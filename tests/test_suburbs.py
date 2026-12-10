import pandas as pd

from nz_rental_mcp import suburbs


def test_sa2_list_has_only_wellington_region_areas():
    names = set(suburbs.load_sa2_list()["name"])
    assert {"Karori East", "Thorndon", "Porirua East", "Petone Central"} <= names
    assert "Riccarton" not in names  # Christchurch
    assert 150 < len(names) < 260


def test_reads_newest_quarterly_file_in_data_folder(tmp_path):
    header = "TimeFrame,Location Id,Dwelling Type,Number Of Beds,Total Bonds,Median Rent\n"
    (tmp_path / "detailed-quarterly-tenancy-q1-2020q3-november-2026.csv").write_text(
        header + "1/07/2026,250400,ALL,ALL,120,333\n"
    )
    (tmp_path / "detailed-quarterly-tenancy-q1-2020q2-august-2026.csv").write_text(
        header + "1/04/2026,250400,ALL,ALL,110,111\n"
    )
    data = suburbs.read_latest_quarterly_file(tmp_path)
    assert data["Median Rent"].tolist() == [333]


def test_parse_quarter_date_day_first(quarterly_data):
    assert quarterly_data["TimeFrame"].max() == pd.Timestamp("2026-07-01")


def test_suburb_with_one_area_shows_its_rent(quarterly_data, sa2_list):
    text = suburbs.suburb_rent(quarterly_data, sa2_list, "Thorndon")
    assert "Thorndon: $620" in text
    assert "$600" not in text  # an older quarter


def test_suburb_with_several_areas_lists_each(quarterly_data, sa2_list):
    text = suburbs.suburb_rent(quarterly_data, sa2_list, "karori")
    for line in ["Karori East: $650", "Karori North: $680", "Karori Park: $700", "Karori South: no data"]:
        assert line in text


def test_filters_by_dwelling_type_and_bedrooms(quarterly_data, sa2_list):
    text = suburbs.suburb_rent(quarterly_data, sa2_list, "Thorndon", "Apartment", "2")
    assert "Thorndon: $700" in text
    assert "$620" not in text and "$900" not in text


def test_missing_combination_says_no_data(quarterly_data, sa2_list):
    text = suburbs.suburb_rent(quarterly_data, sa2_list, "Karori", "House", "2")
    assert "Karori East: $640" in text
    assert "Karori Park: no data" in text  # median is NULL
    assert "Karori South: no data" in text  # no rows at all


def test_shows_quarter_and_number_of_leases(quarterly_data, sa2_list):
    text = suburbs.suburb_rent(quarterly_data, sa2_list, "Thorndon")
    assert "July to September 2026" in text
    assert "Thorndon: $620 (based on 120 leases signed that quarter)" in text


def test_council_name_uses_council_data(rent_data):
    assert suburbs.council_name("Porirua") == "Porirua City"  # council first
    assert suburbs.council_name("porirua city") == "Porirua City"
    assert suburbs.council_name("Karori") is None
    text = suburbs.council_rent(rent_data, "Porirua City")
    assert "Porirua City" in text
    assert "September 2026: $500 (based on 63 leases signed that month)" in text


def test_council_with_bedrooms_gives_general_figure_and_says_suburbs_have_bedroom_data(rent_data):
    text = suburbs.council_rent(rent_data, "Wellington City", beds="2")
    assert "September 2026: $550" in text
    assert "only available for suburbs" in text


def test_unknown_place_says_no_suburb_data_and_to_use_its_council(quarterly_data, sa2_list):
    text = suburbs.suburb_rent(quarterly_data, sa2_list, "Te Aro")
    assert "No suburb data for 'Te Aro'" in text
    assert "its council area" in text
    assert "$" not in text
