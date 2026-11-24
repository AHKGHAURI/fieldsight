# Fasal Nigehbaan: one container serving the app and the API on the same address.
#   docker build -t fasal-nigehbaan .
#   docker run -p 8000:8000 --env-file .env -v fasal-data:/app/backend/storage -v fasal-cache:/app/backend/cache fasal-nigehbaan
# Open http://localhost:8000. Keep the "storage" volume: it holds the accounts and saved fields.

# 1) Build the frontend
FROM node:26-slim AS frontend
WORKDIR /src
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# 2) Backend (rasterio wheels include GDAL, so no system packages are needed)
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8000
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY --from=frontend /src/dist /app/frontend/dist

# Accounts + fields (keep!) and the rebuildable cache live in /app/backend/storage and /app/backend/cache.
# Mount them with `docker run -v` (see the top). No VOLUME line: some hosts (e.g. Render) don't support it.
RUN useradd --create-home appuser && mkdir -p storage cache && chown -R appuser storage cache
USER appuser

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
  CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/api/live', timeout=4)"
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
