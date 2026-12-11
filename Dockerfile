# The server image. Rent files are not inside it: they are read from NZ_RENTAL_DATA_DIR,
# which on Azure is an Azure Files share mounted at /mnt/data.
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.11.1 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_NO_CACHE=1

WORKDIR /app
# Dependencies first, so they are only reinstalled when the lock file changes.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-dev --no-install-project
COPY src ./src
RUN uv sync --locked --no-dev

ENV PATH="/app/.venv/bin:$PATH" \
    NZ_RENTAL_TRANSPORT=http \
    PORT=8000 \
    NZ_RENTAL_DATA_DIR=/mnt/data
EXPOSE 8000
USER nobody
CMD ["nz-rental-mcp"]
