FROM node:24-bookworm-slim AS client
WORKDIR /src
COPY package*.json tsconfig.json ./
RUN npm ci --ignore-scripts --no-audit --no-fund
COPY web web
COPY scripts/ocr.mjs scripts/ocr.mjs
RUN npm run build

FROM python:3.12-slim-bookworm AS planner
WORKDIR /src
RUN apt-get update && apt-get install -y --no-install-recommends clang-16 libc6-dev
ENV BLOOD_CC=/usr/bin/clang-16
COPY scripts/build_agent.py scripts/
RUN python -c "from scripts.build_agent import fetch,Path; p=fetch(Path('/tmp')); Path('/usr/local/bin/blood').symlink_to(p)"
COPY try_labs/agents/team/ try_labs/agents/team/
COPY try_labs/agents/planner/ try_labs/agents/planner/
RUN python scripts/build_agent.py

FROM python:3.12-slim-bookworm AS runtime
COPY --from=ghcr.io/astral-sh/uv:0.7.19 /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project --no-cache && useradd --uid 10001 --create-home studio && mkdir data && chown studio data
COPY try_labs try_labs
COPY scripts/dev.py scripts/__init__.py scripts/
COPY --from=client /src/web web
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/app/.venv/bin:${PATH}"
USER studio
EXPOSE 8719
CMD ["python","-m","scripts.dev"]

FROM runtime AS connected
COPY --from=planner /src/try_labs/agents/bin/ /app/try_labs/agents/bin/
