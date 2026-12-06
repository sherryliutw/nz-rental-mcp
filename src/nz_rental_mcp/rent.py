from functools import cache


def find_latest_csv_link(html):
    raise NotImplementedError


def load_rent_csv(source):
    raise NotImplementedError


def download():
    raise NotImplementedError


@cache
def get_data():
    raise NotImplementedError


def rent_trend(data, area, from_month=None, to_month=None):
    raise NotImplementedError
