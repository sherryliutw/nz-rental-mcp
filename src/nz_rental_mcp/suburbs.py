from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def load_sa2_list():
    raise NotImplementedError


def load_quarterly_csv(source):
    raise NotImplementedError


def read_latest_quarterly_file(folder):
    raise NotImplementedError


def suburb_rent(data, sa2_list, place, dwelling_type=None, beds=None):
    raise NotImplementedError
