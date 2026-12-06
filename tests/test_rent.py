from nz_rental_mcp import rent

DOWNLOAD_PAGE = """
<a href="https://www.tenancy.govt.nz/assets/Uploads/Tenancy/Rental-bond-data/detailed-monthly-region-tenancy-november-2026.csv?m=111">Region</a>
<a href="https://www.tenancy.govt.nz/assets/Uploads/Tenancy/Rental-bond-data/detailed-monthly-tla-tenancy-november-2026.csv?m=222">TLA</a>
<a href="https://www.tenancy.govt.nz/assets/Uploads/Tenancy/Rental-bond-data/detailed-quarterly-tenancy-q1-2020q3-november-2026.csv?m=333">Quarterly</a>
"""


def test_find_latest_csv_link_in_download_page():
    assert rent.find_latest_csv_link(DOWNLOAD_PAGE) == (
        "https://www.tenancy.govt.nz/assets/Uploads/Tenancy/Rental-bond-data/"
        "detailed-monthly-tla-tenancy-november-2026.csv?m=222"
    )


def test_parse_number_removes_thousand_separator(rent_data):
    row = rent_data[
        (rent_data["Location"] == "Wellington City") & (rent_data["Time Frame"] == "2006-09-01")
    ]
    assert row["Lodged Bonds"].item() == 1203


def test_default_trend_compares_latest_month_with_same_month_in_previous_3_years(rent_data):
    text = rent.rent_trend(rent_data, "Wellington City")
    for line in [
        "September 2023: $500",
        "September 2024: $520",
        "September 2025: $550",
        "September 2026: $550",
    ]:
        assert line in text
    assert "August 2026" not in text


def test_custom_window_lists_each_month_from_start_to_end(rent_data):
    text = rent.rent_trend(rent_data, "Wellington City", "2026-04", "2026-09")
    listed = [line.split(":")[0] for line in text.splitlines() if line.startswith("- ")]
    assert listed == [
        "- April 2026", "- May 2026", "- June 2026", "- July 2026", "- August 2026", "- September 2026",
    ]
    assert "September 2025" not in text


def test_trend_reports_change_from_first_to_last_month(rent_data):
    text = rent.rent_trend(rent_data, "Wellington City", "2026-04", "2026-09")
    assert "-6.8%" in text  # $590 -> $550


def test_trend_shows_month_and_number_of_bonds(rent_data):
    text = rent.rent_trend(rent_data, "Wellington City")
    assert "September 2026: $550 (663 new bonds)" in text


def test_missing_month_says_no_data_without_error(rent_data):
    text = rent.rent_trend(rent_data, "Porirua City")
    assert "September 2024: no data" in text
    assert "September 2026: $500" in text


def test_invalid_month_format_explains_expected_format(rent_data):
    text = rent.rent_trend(rent_data, "Wellington City", "Sept 2025")
    assert "YYYY-MM" in text


def test_window_older_than_20_years_says_only_last_20_years_available(rent_data):
    too_old = rent.rent_trend(rent_data, "Wellington City", "2006-08", "2006-10")
    assert "last 20 years" in too_old
    assert "$300" not in too_old

    oldest_allowed = rent.rent_trend(rent_data, "Wellington City", "2006-09", "2006-10")
    assert "September 2006: $300" in oldest_allowed


def test_unknown_area_says_only_wellington_region_is_covered(rent_data):
    text = rent.rent_trend(rent_data, "Narnia")
    assert "only has council-area data for the Wellington region" in text


def test_area_outside_wellington_region_says_only_wellington_region_is_covered(rent_data):
    text = rent.rent_trend(rent_data, "Auckland")
    assert "only has council-area data for the Wellington region" in text
    assert "$640" not in text


def test_suburb_says_only_council_area_data_is_available(rent_data):
    text = rent.rent_trend(rent_data, "Thorndon")
    assert "only has council-area data for the Wellington region" in text
    assert "$" not in text


def test_data_is_downloaded_only_on_first_call(downloads):
    assert downloads == []  # nothing is downloaded at start-up
    rent.get_data()
    rent.get_data()
    assert len(downloads) == 1
