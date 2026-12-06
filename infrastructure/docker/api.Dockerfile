FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml README.md alembic.ini ./
COPY ai ./ai
COPY analyzers ./analyzers
COPY database ./database
COPY apps/api ./apps/api
RUN python -m pip install --no-cache-dir . && useradd --create-home --uid 10001 codementor
USER codementor
FROM runtime AS worker
CMD ["python", "-m", "apps.api.app.worker"]
FROM runtime AS api
EXPOSE 8000
CMD ["uvicorn", "apps.api.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
