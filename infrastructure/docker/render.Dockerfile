FROM node:22-alpine AS frontend
WORKDIR /web
COPY apps/web/package*.json ./
RUN npm ci --no-audit --no-fund
COPY apps/web/ ./
ENV STATIC_EXPORT=1 NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY pyproject.toml README.md alembic.ini ./
COPY ai ./ai
COPY analyzers ./analyzers
COPY database ./database
COPY apps/api ./apps/api
RUN pip install --timeout 90 --no-cache-dir . && useradd --create-home --uid 10001 codementor
COPY --from=frontend /web/out ./public
USER codementor
EXPOSE 10000
CMD ["python", "-m", "apps.api.app.hosted"]
