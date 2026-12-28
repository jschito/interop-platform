"""The fence in front of the two private SPARQL servers (docs/ARCHITECTURE.md §5.5).

Ontop and Fuseki sit on the private network with no authentication of their own, so
whoever forwards a query to them decides what passes: read-only query forms, no
federated SERVICE calls, the default prefixes added without overriding a student's own.

Two clients forward queries: the API (routers/sparql.py, the Linked Data page) and the
MCP service «geo-kurs» (mcp-geo-kurs/, ARCHITECTURE.md §5.6). This module is pure —
standard library, rdflib and httpx only, nothing from the app — so the MCP image ships
this very file instead of a copy that could drift from the API's rules.
"""

from __future__ import annotations

import re

import httpx

# Prefixes a query on the knowledge graph may use without declaring them. Only the
# ones a query leaves out are added, so a student's own PREFIX line always wins.
GRAPH_PREFIXES: dict[str, str] = {
    'kg': 'https://interop.shackdata.com/kg/ontology#',
    'res': 'https://interop.shackdata.com/kg/',
    'voc': 'https://interop.shackdata.com/kg/vocab/',
    'geo': 'http://www.opengis.net/ont/geosparql#',
    'geof': 'http://www.opengis.net/def/function/geosparql/',
    'uom': 'http://www.opengis.net/def/uom/OGC/1.0/',
    'skos': 'http://www.w3.org/2004/02/skos/core#',
    'rdf': 'http://www.w3.org/1999/02/22-rdf-syntax-ns#',
    'rdfs': 'http://www.w3.org/2000/01/rdf-schema#',
    'owl': 'http://www.w3.org/2002/07/owl#',
    'xsd': 'http://www.w3.org/2001/XMLSchema#',
    'ch': 'https://ld.admin.ch/canton/',
}

MAX_RESULT_BYTES = 5 * 1024 * 1024
_SERVICE_RE = re.compile(r'\bSERVICE\b', re.IGNORECASE)


class GraphQueryError(ValueError):
    """A query the guard refuses, or an answer it will not pass on.

    ``status`` is the HTTP status the API answers with; the message is written for
    the person (or the language model) who wrote the query.
    """

    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.status = status


def with_default_prefixes(query: str) -> str:
    """Prepend the GRAPH_PREFIXES the query does not declare itself."""
    missing = [
        f'PREFIX {name}: <{iri}>'
        for name, iri in GRAPH_PREFIXES.items()
        if not re.search(rf'\bPREFIX\s+{re.escape(name)}\s*:', query, re.IGNORECASE)
    ]
    return '\n'.join([*missing, query]) if missing else query


def check_graph_query(query: str) -> str:
    """Return the query (with default prefixes) if it may be sent to Ontop or Fuseki.

    rdflib parses the text, so an update request (separate grammar) never gets this
    far, and the query form is read from the parse tree rather than guessed from the
    text. Raises GraphQueryError otherwise.
    """
    if _SERVICE_RE.search(query):
        raise GraphQueryError('Föderierte Abfragen (SERVICE) sind hier nicht möglich.')
    full = with_default_prefixes(query)
    from rdflib.plugins.sparql import prepareQuery

    try:
        prepared = prepareQuery(full)
    except Exception as exc:  # rdflib raises pyparsing and its own errors
        raise GraphQueryError(f'SPARQL-Fehler: {exc}')
    if prepared.algebra.name not in ('SelectQuery', 'AskQuery'):
        raise GraphQueryError(
            'Es werden SELECT- und ASK-Abfragen unterstützt (kein CONSTRUCT/DESCRIBE).'
        )
    return full


async def ask_graph_endpoint(url: str, label: str, query: str, max_rows: int) -> dict:
    """POST a checked query to a private SPARQL endpoint and return SPARQL-JSON, capped.

    More than ``max_rows`` bindings are cut, and the payload says so (``truncated``).
    """
    try:
        async with httpx.AsyncClient(timeout=45.0, follow_redirects=False) as client:
            resp = await client.post(
                url,
                data={'query': query},
                headers={'Accept': 'application/sparql-results+json'},
            )
    except httpx.TimeoutException:
        raise GraphQueryError(
            f'{label} hat nicht rechtzeitig geantwortet. Grenzen Sie die Abfrage ein '
            '(FILTER, LIMIT) oder vermeiden Sie räumliche Vergleiche ohne Einschränkung.',
            status=504,
        )
    except httpx.HTTPError:
        raise GraphQueryError(
            f'{label} ist gerade nicht erreichbar. Bitte später erneut versuchen.', status=503
        )
    if resp.status_code != 200:
        # Both servers explain a bad query in the body; that text is the feedback.
        detail = resp.text.strip()[:800] or f'HTTP {resp.status_code}'
        raise GraphQueryError(f'{label}: {detail}')
    if len(resp.content) > MAX_RESULT_BYTES:
        raise GraphQueryError(
            'Das Ergebnis ist zu gross. Grenzen Sie die Abfrage mit einem FILTER oder LIMIT ein.',
            status=413,
        )
    try:
        payload = resp.json()
    except ValueError:
        raise GraphQueryError(f'Unerwartete Antwort von {label}.', status=502)
    bindings = payload.get('results', {}).get('bindings')
    if isinstance(bindings, list) and len(bindings) > max_rows:
        payload['results']['bindings'] = bindings[:max_rows]
        payload['truncated'] = True
    return payload
