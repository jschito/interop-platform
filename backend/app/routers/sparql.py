"""Linked-data page: SPARQL over Wikidata, over the student's own triples, and over
the platform's own knowledge graph.

The first two are for the "Ontologies in practice" exercise (Exercise Series O):

  - ``/sparql/wikidata`` proxies a query to the public Wikidata Query Service.
    The proxy exists for one reason: the platform makes **no third-party request
    from the browser** — that is what keeps the strict CSP (``connect-src 'self'``)
    and the "reject all cookies and lose nothing" promise true. Letting the browser
    call query.wikidata.org would break both. Going through the API keeps the page
    same-origin and means the student's address never reaches Wikidata. The target
    is hard-coded, so this is not a general outbound proxy (no SSRF surface): the
    caller supplies only the SPARQL text.

  - ``/sparql/local`` parses Turtle the student pastes and runs SPARQL over it
    with rdflib, in-process. This is the O.2 / O.4 half — turning an INTERLIS
    model into RDF and querying it, aligning vocabularies with SKOS — without any
    external service. Federated ``SERVICE`` queries are rejected here so this
    endpoint cannot be turned into an outbound request of its own; Wikidata is the
    one sanctioned outbound path.

The knowledge graph (ARCHITECTURE.md §5.5) — the federal KGS and ISOS inventories
from the course database, described with GeoSPARQL and SKOS — is served twice:

  - ``/sparql/kg`` asks Ontop, which rewrites SPARQL into SQL on PostGIS: a
    *virtual* graph, the data stay in the database.
  - ``/sparql/triplestore`` asks Apache Jena Fuseki, which holds the same graph
    *materialised* as triples.

Both services sit on the private network only; this router is their one client.
The guard is the same for both: SELECT and ASK only (so no update, no CONSTRUCT
that could stream the whole graph), no ``SERVICE``, size and row caps, a
per-user rate limit, and login required.
"""

import json
import re

import asyncpg
import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.concurrency import run_in_threadpool

from app import sparql_guard
from app.config import Settings, get_settings
from app.ratelimit import SlidingWindowLimiter
from app.schemas import SparqlLocalRequest, SparqlQueryRequest, SparqlWikidataRequest
from app.security import current_user

router = APIRouter(prefix='/api/v1/sparql', tags=['sparql'])

WIKIDATA_ENDPOINT = 'https://query.wikidata.org/sparql'
# Wikidata's usage policy asks for a descriptive User-Agent with a contact: that is
# Settings.outbound_user_agent, the operator's.
_MAX_RESULT_BYTES = 5 * 1024 * 1024
_MAX_LOCAL_ROWS = 1000

# Per-user, so a whole class behind one NAT address is not throttled as one.
_wikidata_limiter = SlidingWindowLimiter(max_events=40, window_seconds=3600)
_local_limiter = SlidingWindowLimiter(max_events=200, window_seconds=3600)
_graph_limiter = SlidingWindowLimiter(max_events=300, window_seconds=3600)
_SERVICE_RE = re.compile(r'\bSERVICE\b', re.IGNORECASE)
_MAX_GRAPH_ROWS = 2000

# The guard itself lives in app/sparql_guard.py, shared with the MCP service
# «geo-kurs»; these wrappers turn its refusals into HTTP answers.
GRAPH_PREFIXES = sparql_guard.GRAPH_PREFIXES
with_default_prefixes = sparql_guard.with_default_prefixes


def guard_graph_query(query: str) -> str:
    """Return the query (with default prefixes) if it may be sent to Ontop or Fuseki.

    Raises HTTPException 400 with a teaching message otherwise.
    """
    try:
        return sparql_guard.check_graph_query(query)
    except sparql_guard.GraphQueryError as exc:
        detail = str(exc)
        if 'SERVICE' in detail:
            detail += ' Für Wikidata nutzen Sie den Reiter „Wikidata“.'
        raise HTTPException(exc.status, detail)


async def _ask_graph_endpoint(url: str, label: str, query: str) -> dict:
    """POST the query to a private SPARQL endpoint and return SPARQL-JSON, capped."""
    try:
        return await sparql_guard.ask_graph_endpoint(url, label, query, _MAX_GRAPH_ROWS)
    except sparql_guard.GraphQueryError as exc:
        raise HTTPException(exc.status, str(exc))


@router.post('/kg')
async def query_knowledge_graph(
    body: SparqlQueryRequest,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> dict:
    """SPARQL on the virtual knowledge graph (Ontop over PostGIS)."""
    _graph_limiter.check(f'graph:{user["id"]}')
    query = guard_graph_query(body.query)
    return await _ask_graph_endpoint(settings.kg_sparql_url, 'Der Wissensgraph (Ontop)', query)


@router.post('/triplestore')
async def query_triplestore(
    body: SparqlQueryRequest,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> dict:
    """SPARQL on the materialised copy of the graph (Fuseki with GeoSPARQL)."""
    _graph_limiter.check(f'graph:{user["id"]}')
    query = guard_graph_query(body.query)
    return await _ask_graph_endpoint(
        settings.triplestore_sparql_url, 'Der Triplestore (Fuseki)', query
    )


@router.post('/wikidata')
async def query_wikidata(
    body: SparqlWikidataRequest,
    user: asyncpg.Record = Depends(current_user),
    settings: Settings = Depends(get_settings),
) -> dict:
    """Run a SPARQL query against Wikidata and return the SPARQL-JSON results."""
    _wikidata_limiter.check(f'wikidata:{user["id"]}')
    try:
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            resp = await client.get(
                WIKIDATA_ENDPOINT,
                params={'query': body.query, 'format': 'json'},
                headers={
                    'User-Agent': settings.outbound_user_agent,
                    'Accept': 'application/sparql-results+json',
                },
            )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            f'Wikidata ist gerade nicht erreichbar ({exc}). Bitte später erneut versuchen.',
        )

    if resp.status_code != 200:
        # Wikidata returns 400 with a helpful message on a malformed query — pass
        # its text through (trimmed), because that is the teaching feedback.
        detail = resp.text.strip()[:800] or f'HTTP {resp.status_code}'
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f'Wikidata: {detail}')

    if len(resp.content) > _MAX_RESULT_BYTES:
        raise HTTPException(
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            'Das Ergebnis ist zu gross. Grenzen Sie die Abfrage mit einem FILTER '
            'oder LIMIT ein.',
        )
    try:
        return resp.json()
    except ValueError:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, 'Unerwartete Antwort von Wikidata.')


@router.post('/local')
async def query_local(
    body: SparqlLocalRequest,
    user: asyncpg.Record = Depends(current_user),
) -> dict:
    """Parse the pasted Turtle and run the query over it, entirely in-process."""
    _local_limiter.check(f'local:{user["id"]}')
    if _SERVICE_RE.search(body.query):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            'Föderierte Abfragen (SERVICE) sind hier nicht möglich. Für Wikidata '
            'nutzen Sie den Reiter „Wikidata“.',
        )
    # rdflib parsing and querying are synchronous and CPU-bound; keep them off the
    # event loop. Input is already size-capped by the schema.
    return await run_in_threadpool(_run_local, body.turtle, body.query)


def _run_local(turtle: str, query: str) -> dict:
    from rdflib import Graph
    from rdflib.plugins.sparql import prepareQuery

    graph = Graph()
    try:
        graph.parse(data=turtle, format='turtle')
    except Exception as exc:  # rdflib raises a variety of parser errors
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f'Turtle konnte nicht gelesen werden: {exc}')

    try:
        prepared = prepareQuery(query)
        result = graph.query(prepared)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f'SPARQL-Fehler: {exc}')

    # rdflib serialises SELECT/ASK results directly to the SPARQL-JSON format the
    # frontend already renders for Wikidata, so both tabs share one result shape.
    if result.type not in ('SELECT', 'ASK'):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            'Es werden SELECT- und ASK-Abfragen unterstützt (kein CONSTRUCT/DESCRIBE).',
        )
    try:
        payload = json.loads(result.serialize(format='json').decode('utf-8'))
    except Exception as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f'Ergebnis nicht darstellbar: {exc}')

    # Cap the rows sent back; the counts a teaching dataset produces are tiny, but
    # a cross-join should not be able to stream an unbounded result to the browser.
    bindings = payload.get('results', {}).get('bindings')
    if isinstance(bindings, list) and len(bindings) > _MAX_LOCAL_ROWS:
        payload['results']['bindings'] = bindings[:_MAX_LOCAL_ROWS]
        payload['truncated'] = True
    return payload
