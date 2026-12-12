import os

from nz_rental_mcp.server import mcp


def main() -> None:
    transport = os.environ.get("NZ_RENTAL_TRANSPORT", "stdio")
    if transport == "stdio":
        mcp.run()
    elif transport == "http":
        # Stateless: every request stands alone, so replicas can scale to zero and back safely.
        port = int(os.environ.get("PORT", "8000"))
        mcp.run("streamable-http", host="0.0.0.0", port=port, stateless_http=True)
    else:
        raise SystemExit(f"Unknown NZ_RENTAL_TRANSPORT '{transport}'. Use 'stdio' or 'http'.")
