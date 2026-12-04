FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src
COPY alembic.ini ./
COPY migrations ./migrations

RUN python -m pip install --no-cache-dir .

FROM base AS testes

RUN python -m pip install --no-cache-dir ".[testes,qualidade]"
COPY tests ./tests
COPY exemplos ./exemplos

CMD ["pytest"]

FROM base AS api

EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && uvicorn dataflow.main:app --host 0.0.0.0 --port 8000"]
