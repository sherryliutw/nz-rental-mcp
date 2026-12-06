import io

import pytest

from nz_rental_mcp import rent

# A tiny slice of the real monthly TLA file, so tests never touch the network.
# Porirua has no row for September 2024 on purpose (a missing month).
SAMPLE_CSV = """"Time Frame","Location Id","Location","Lodged Bonds","Median Rent"
"2006-09-01","47","Wellington City","1,203","300"
"2006-10-01","47","Wellington City","1,150","305"
"2023-09-01","47","Wellington City","700","500"
"2024-09-01","47","Wellington City","720","520"
"2025-09-01","47","Wellington City","813","550"
"2026-04-01","47","Wellington City","738","590"
"2026-05-01","47","Wellington City","804","590"
"2026-06-01","47","Wellington City","801","560"
"2026-07-01","47","Wellington City","831","560"
"2026-08-01","47","Wellington City","669","590"
"2026-09-01","47","Wellington City","663","550"
"2023-09-01","44","Porirua City","60","450"
"2025-09-01","44","Porirua City","66","480"
"2026-09-01","44","Porirua City","63","500"
"2026-09-01","76","Auckland","4,653","640"
"""


@pytest.fixture
def rent_data():
    return rent.load_rent_csv(io.StringIO(SAMPLE_CSV))


@pytest.fixture(autouse=True)
def downloads(monkeypatch):
    """Replace the real download with the sample data and record each call."""
    calls = []

    def fake_download():
        calls.append(1)
        return rent.load_rent_csv(io.StringIO(SAMPLE_CSV))

    monkeypatch.setattr(rent, "download", fake_download)
    rent.get_data.cache_clear()
    return calls
