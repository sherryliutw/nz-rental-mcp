from functools import cache


def find_housing_csv_link(catalogue):
    raise NotImplementedError


def load_housing_csv(source):
    raise NotImplementedError


def download():
    raise NotImplementedError


@cache
def get_data():
    raise NotImplementedError


def affordability_change(data, area):
    raise NotImplementedError
