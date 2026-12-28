# MCP service «geo-kurs». Build context is the repository root, so the SPARQL guard
# can be taken from the API's source instead of a copy that could drift:
#   docker build -f mcp-geo-kurs/Dockerfile .
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/srv

WORKDIR /srv

COPY mcp-geo-kurs/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/app/sparql_guard.py ./sparql_guard.py
COPY mcp-geo-kurs/geo_kurs ./geo_kurs

# Own uid, like the API (10001) and Fuseki (10002); the root filesystem is mounted
# read-only in compose.
RUN useradd --create-home --uid 10003 geokurs
USER geokurs

EXPOSE 8000
CMD ["python", "-m", "geo_kurs"]
