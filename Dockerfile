FROM python:3.12-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:0.8.0 /uv /uvx /bin/
# The game simulator (src/op_tcg_evaluator/engine/sim.mjs) is a single JavaScript file with
# no dependencies, so the Node binary alone is enough. Both images are Debian bookworm.
COPY --from=node:22-bookworm-slim /usr/local/bin/node /usr/local/bin/node
RUN node --version

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

# Dependencies first so code changes don't invalidate this layer.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY README.md ./
COPY src/ src/
RUN uv sync --frozen --no-dev

ENTRYPOINT ["uv", "run", "--no-sync", "op-eval"]
CMD ["--help"]
