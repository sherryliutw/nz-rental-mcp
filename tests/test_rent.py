from nz_rental_mcp import rent

from nz_rental_mcp.rent import read_latest_file


def test_reads_newest_rent_file_in_data_folder(tmp_path):
    header = '"Time Frame","Location Id","Location","Lodged Bonds","Median Rent"\n'
    (tmp_path / "detailed-monthly-tla-tenancy-september-2026.csv").write_text(
        header + '"2026-07-01","47","Wellington City","700","111"\n'
    )
    (tmp_path / "detailed-monthly-tla-tenancy-december-2026.csv").write_text(
        header + '"2026-10-01","47","Wellington City","700","333"\n'
    )
    (tmp_path / "detailed-monthly-tla-tenancy-october-2026.csv").write_text(
        header + '"2026-08-01","47","Wellington City","700","222"\n'
    )
    (tmp_path / "notes.txt").write_text("not a data file")
    data = read_latest_file(tmp_path)
    assert data["Median Rent"].tolist() == [333]


def test_rent_trend_shows_which_file_month_it_uses():
    text = rent.rent_trend(rent.get_data(), "Wellington City")
    assert "November 2026 file" in text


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


def test_trend_shows_month_and_number_of_leases(rent_data):
    text = rent.rent_trend(rent_data, "Wellington City")
    assert "September 2026: $550 (based on 663 leases signed that month)" in text


def test_trend_title_says_agreed_rent(rent_data):
    text = rent.rent_trend(rent_data, "Wellington City")
    assert text.startswith("Median agreed weekly rent in Wellington City")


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


def test_data_is_read_only_on_first_call(rent_reads):
    assert rent_reads == []  # nothing is read at start-up
    rent.get_data()
    rent.get_data()
    assert len(rent_reads) == 1
