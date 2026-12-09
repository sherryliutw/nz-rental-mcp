from nz_rental_mcp import schools

CATALOGUE = {
    "result": {
        "resources": [
            {
                "name": "Schools Directory [.csv]",
                "url": "https://catalogue.data.govt.nz/download/schooldirectory-07-12-2026-074523.csv",
            },
            {
                "name": "Early Childhood Services (ECEs) Directory [.csv]",
                "url": "https://catalogue.data.govt.nz/download/ecedirectory-07-12-2026-074524.csv",
            },
        ]
    }
}


def test_find_schools_csv_link_in_catalogue():
    assert schools.find_schools_csv_link(CATALOGUE) == (
        "https://catalogue.data.govt.nz/download/schooldirectory-07-12-2026-074523.csv"
    )


def test_find_schools_by_suburb(school_data):
    text = schools.find_schools(school_data, "Thorndon")
    assert "Thorndon School" in text
    assert "Wellington Girls' College" in text
    assert "Karori Normal School" not in text


def test_find_schools_by_part_of_sa2_name(school_data):
    text = schools.find_schools(school_data, "karori")
    assert "Karori Normal School" in text
    assert "St Teresa's School (Karori)" in text  # found by SA2 "Karori South", no suburb


def test_find_schools_by_council_area(school_data):
    text = schools.find_schools(school_data, "Porirua City")
    assert "Porirua East School" in text
    assert "Thorndon School" not in text


def test_find_schools_excludes_special_and_proposed_schools(school_data):
    assert "Te Aho o Te Kura Pounamu" not in schools.find_schools(school_data, "Thorndon")
    assert "New Porirua School" not in schools.find_schools(school_data, "Porirua City")


def test_find_schools_filters_by_level(school_data):
    secondary = schools.find_schools(school_data, "Thorndon", "secondary")
    assert "Wellington Girls' College" in secondary
    assert "Thorndon School" not in secondary

    primary = schools.find_schools(school_data, "Thorndon", "primary")
    assert "Thorndon School" in primary
    assert "Wellington Girls' College" not in primary


def test_school_shows_type_authority_coed_roll_zone_and_ethnic_mix(school_data):
    text = schools.find_schools(school_data, "Thorndon", "primary")
    for fact in [
        "Full Primary",
        "State",
        "Co-Educational",
        "Roll: 200",
        "Enrolment zone: yes",
        "European 60%",
        "Asian 20%",
    ]:
        assert fact in text


def test_school_has_ero_report_link(school_data):
    text = schools.find_schools(school_data, "Thorndon", "primary")
    assert "https://ero.govt.nz/institution/3040/school" in text


def test_school_missing_roll_says_no_data(school_data):
    text = schools.find_schools(school_data, "Karori South")
    assert "Roll: no data" in text


def test_no_schools_found_says_only_wellington_region_is_covered(school_data):
    for place in ["Mangere", "Atlantis"]:
        text = schools.find_schools(school_data, place)
        assert "only covers the Wellington region" in text
        assert "Al-Madinah School" not in text


def test_schools_data_is_downloaded_only_on_first_call(school_downloads):
    assert school_downloads == []
    schools.get_data()
    schools.get_data()
    assert len(school_downloads) == 1


def test_no_schools_at_level_says_none_at_that_level(school_data):
    text = schools.find_schools(school_data, "Karori", "secondary")
    assert "no secondary schools" in text
    assert "only covers the Wellington region" not in text
