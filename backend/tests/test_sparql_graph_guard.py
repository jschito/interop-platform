"""What the knowledge-graph proxy will and will not pass on to Ontop and Fuseki.

Both SPARQL servers sit on the private network with no authentication of their own,
so the guard in routers/sparql.py is the fence: read-only query forms, no federated
SERVICE calls, and the default prefixes added without overriding the student's own.
"""

import pytest
from fastapi import HTTPException

from app.routers.sparql import GRAPH_PREFIXES, guard_graph_query, with_default_prefixes


def test_a_select_passes_and_gets_the_default_prefixes():
    query = guard_graph_query('SELECT ?o WHERE { ?o a kg:CulturalProperty } LIMIT 5')
    assert 'PREFIX kg: <https://interop.shackdata.com/kg/ontology#>' in query
    assert 'PREFIX geof: <http://www.opengis.net/def/function/geosparql/>' in query
    assert query.endswith('LIMIT 5')


def test_an_ask_passes():
    guard_graph_query('ASK { ?o a kg:SettlementSite }')


def test_a_geosparql_filter_parses():
    guard_graph_query(
        'SELECT ?o WHERE { ?o geo:hasDefaultGeometry/geo:asWKT ?w . '
        'FILTER(geof:distance(?w, "POINT(8.5 47.4)"^^geo:wktLiteral, uom:metre) < 500) }'
    )


def test_the_students_own_prefix_wins():
    own = 'PREFIX kg: <http://example.org/mine#>\nSELECT ?s WHERE { ?s a kg:Thing }'
    query = with_default_prefixes(own)
    assert 'interop.shackdata.com/kg/ontology#' not in query
    assert query.count('PREFIX kg:') == 1
    # The other defaults are still added.
    assert 'PREFIX geo:' in query


def test_nothing_is_added_when_every_prefix_is_declared():
    own = '\n'.join(f'PREFIX {n}: <{i}>' for n, i in GRAPH_PREFIXES.items())
    own += '\nSELECT * WHERE { ?s ?p ?o } LIMIT 1'
    assert with_default_prefixes(own) == own


@pytest.mark.parametrize('query', [
    'INSERT DATA { <urn:a> <urn:b> <urn:c> }',
    'DELETE WHERE { ?s ?p ?o }',
    'DROP ALL',
    'LOAD <https://example.org/data.ttl>',
])
def test_updates_are_refused(query):
    with pytest.raises(HTTPException) as err:
        guard_graph_query(query)
    assert err.value.status_code == 400


@pytest.mark.parametrize('query', [
    'CONSTRUCT { ?s ?p ?o } WHERE { ?s ?p ?o }',
    'DESCRIBE <https://interop.shackdata.com/kg/kgs/7706>',
])
def test_graph_returning_forms_are_refused(query):
    with pytest.raises(HTTPException) as err:
        guard_graph_query(query)
    assert err.value.status_code == 400
    assert 'SELECT' in err.value.detail


def test_service_is_refused_before_parsing():
    with pytest.raises(HTTPException) as err:
        guard_graph_query(
            'SELECT * WHERE { SERVICE <https://query.wikidata.org/sparql> { ?s ?p ?o } }'
        )
    assert 'SERVICE' in err.value.detail


def test_a_syntax_error_is_reported_as_such():
    with pytest.raises(HTTPException) as err:
        guard_graph_query('SELECT ?o WHERE { ?o a kg:CulturalProperty ')
    assert err.value.detail.startswith('SPARQL-Fehler')
