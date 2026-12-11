import os
import socket
import subprocess
import sys
import time

import pytest
from mcp import Client

import nz_rental_mcp
from nz_rental_mcp.server import mcp


@pytest.fixture
def run_calls(monkeypatch):
    """Record how main() starts the server instead of starting it."""
    calls = []
    monkeypatch.setattr(mcp, "run", lambda *args, **kwargs: calls.append((args, kwargs)))
    return calls


def test_runs_over_stdio_by_default(monkeypatch, run_calls):
    monkeypatch.delenv("NZ_RENTAL_TRANSPORT", raising=False)
    nz_rental_mcp.main()
    assert run_calls == [((), {})]


def test_runs_over_http_when_transport_is_http(monkeypatch, run_calls):
    monkeypatch.setenv("NZ_RENTAL_TRANSPORT", "http")
    monkeypatch.delenv("PORT", raising=False)
    nz_rental_mcp.main()
    monkeypatch.setenv("PORT", "9123")
    nz_rental_mcp.main()
    (args, kwargs), (_, kwargs_with_port) = run_calls
    assert args == ("streamable-http",)
    assert kwargs["host"] == "0.0.0.0"
    assert kwargs["port"] == 8000
    assert kwargs["stateless_http"] is True
    assert kwargs_with_port["port"] == 9123


def test_unknown_transport_gives_clear_error(monkeypatch, run_calls):
    monkeypatch.setenv("NZ_RENTAL_TRANSPORT", "htp")
    with pytest.raises(SystemExit) as error:
        nz_rental_mcp.main()
    assert "htp" in str(error.value)
    assert "'stdio' or 'http'" in str(error.value)
    assert run_calls == []


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_for(port, server, seconds=20):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if server.poll() is not None:
            pytest.fail(f"Server stopped: {server.stdout.read().decode()}")
        try:
            socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
            return
        except OSError:
            time.sleep(0.1)
    pytest.fail("Server did not start listening in time")


@pytest.fixture
def http_server():
    """Start the real server over HTTP in its own process, reading the sample data folder."""
    port = _free_port()
    env = {**os.environ, "NZ_RENTAL_TRANSPORT": "http", "PORT": str(port)}
    server = subprocess.Popen(
        [sys.executable, "-c", "import nz_rental_mcp; nz_rental_mcp.main()"],
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    try:
        _wait_for(port, server)
        yield f"http://127.0.0.1:{port}/mcp"
    finally:
        server.terminate()
        server.wait(timeout=10)


@pytest.mark.anyio
async def test_tools_work_over_http(http_server):
    async with Client(mcp) as client:
        expected = (await client.call_tool("get_rent", {"place": "Karori"})).content[0].text
    async with Client(http_server) as client:
        names = {tool.name for tool in (await client.list_tools()).tools}
        result = await client.call_tool("get_rent", {"place": "Karori"})
    assert {"get_rent", "get_rent_trend", "find_schools", "get_rent_affordability_change"} <= names
    assert not result.is_error
    assert result.content[0].text == expected
