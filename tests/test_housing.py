from nz_rental_mcp import housing

CATALOGUE = {
    "result": {
        "resources": [
            {
                "name": "Local_Housing_Stats.csv",
                "url": "https://catalogue.data.govt.nz/download/local_housing_stats.csv",
            },
        ]
    }
}


def test_find_housing_csv_link_in_catalogue():
    assert housing.find_housing_csv_link(CATALOGUE) == (
        "https://catalogue.data.govt.nz/download/local_housing_stats.csv"
    )


def test_affordability_shows_1_5_and_10_year_change(housing_data):
    text = housing.affordability_change(housing_data, "Wellington City")
    # HUD's change is the later index value minus the earlier one (1.1655 - 1.1352 = 0.0303).
    assert "1 year (June 2023 to June 2024): +3.0%" in text
    assert "5 years (June 2019 to June 2024): +15.1%" in text
    assert "10 years (June 2014 to June 2024): +10.8%" in text


def test_positive_change_says_more_affordable_negative_says_less(housing_data):
    assert "+3.0%, more affordable" in housing.affordability_change(housing_data, "Wellington City")
    assert "-8.6%, less affordable" in housing.affordability_change(housing_data, "Porirua City")


def test_affordability_shows_latest_quarter(housing_data):
    text = housing.affordability_change(housing_data, "Wellington City")
    assert "latest data: June 2024" in text


def test_affordability_says_it_cannot_compare_areas(housing_data):
    text = housing.affordability_change(housing_data, "Wellington City")
    assert "cannot compare affordability between areas" in text


def test_missing_comparison_quarter_says_no_data(housing_data):
    text = housing.affordability_change(housing_data, "Porirua City")
    assert "5 years (June 2019 to June 2024): no data" in text


def test_suburb_or_outside_region_says_only_council_area_data(housing_data):
    for place in ["Thorndon", "Auckland"]:
        text = housing.affordability_change(housing_data, place)
        assert "only has council-area data for the Wellington region" in text
        assert "%" not in text


def test_housing_data_is_downloaded_only_on_first_call(housing_downloads):
    assert housing_downloads == []
    housing.get_data()
    housing.get_data()
    assert len(housing_downloads) == 1
