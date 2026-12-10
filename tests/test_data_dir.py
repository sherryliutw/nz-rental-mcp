from pathlib import Path

from nz_rental_mcp import rent, suburbs

PROJECT_DATA = Path(__file__).resolve().parents[1] / "data"


def test_data_dir_defaults_to_project_data_folder(monkeypatch):
    monkeypatch.delenv("NZ_RENTAL_DATA_DIR", raising=False)
    assert rent.data_dir() == PROJECT_DATA


def test_data_dir_can_be_set_by_environment_variable(monkeypatch):
    monkeypatch.setenv("NZ_RENTAL_DATA_DIR", "/mnt/data")
    assert rent.data_dir() == Path("/mnt/data")


def test_monthly_and_quarterly_files_share_the_same_folder(monkeypatch, tmp_path):
    # One folder holds both files; each module reads its own file from it.
    (tmp_path / "detailed-monthly-tla-tenancy-november-2026.csv").write_text(
        '"Time Frame","Location","Lodged Bonds","Median Rent"\n2026-10-01,"Porirua City",10,777\n'
    )
    (tmp_path / "detailed-quarterly-tenancy-q1-2020q3-november-2026.csv").write_text(
        "TimeFrame,Location Id,Dwelling Type,Number Of Beds,Total Bonds,Median Rent\n"
        "1/07/2026,250400,ALL,ALL,5,999\n"
    )
    monkeypatch.setenv("NZ_RENTAL_DATA_DIR", str(tmp_path))
    rent.get_data.cache_clear()
    suburbs.get_data.cache_clear()
    assert rent.get_data()["Median Rent"].tolist() == [777]
    assert suburbs.get_data()["Median Rent"].tolist() == [999]
