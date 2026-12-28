# Build context is the repository root, so that db/migrations/ can be copied in
# alongside the application code:
#   docker build -f backend/Dockerfile .
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/app ./app
# Applied at startup by app.db.run_migrations().
COPY db/migrations ./migrations

# The API never runs a conversion tool, so it needs no GDAL and no JRE — that is
# the worker's job (Dockerfile.worker). Keeping them apart keeps this image small
# and its attack surface minimal.
RUN useradd --create-home --uid 10001 appuser
USER appuser

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
