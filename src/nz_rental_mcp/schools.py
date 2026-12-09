from functools import cache


def find_schools_csv_link(catalogue):
    raise NotImplementedError


def load_schools_csv(source):
    raise NotImplementedError


def download():
    raise NotImplementedError


@cache
def get_data():
    raise NotImplementedError


def find_schools(data, place, level=None):
    raise NotImplementedError
