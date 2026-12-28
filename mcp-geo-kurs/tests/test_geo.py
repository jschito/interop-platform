"""The fixed geo operations, on a small LV95 case whose answers can be checked by hand."""

import pytest
import shapely

from geo_kurs import geo
from geo_kurs.checks import ArgumentError
from geo_kurs.sources import MAX_PER_USER, SourceStore

E, N = 2696000.0, 1244000.0
# Three objects: 50 m, 150 m and 1000 m north of a river running east-west.
POINTS = ([shapely.Point(E, N + 50), shapely.Point(E + 10, N + 150), shapely.Point(E, N + 1000)],
          [{'kennung': 1}, {'kennung': 2}, {'kennung': 3}])
RIVER = ([shapely.LineString([(E - 500, N), (E + 500, N)])], [{'name': 'Aabach'}])


def test_within_distance_keeps_the_near_objects_with_their_distance():
    out = geo.run('within_distance', POINTS, RIVER, 100)
    assert [p['kennung'] for p in out['props']] == [1]
    assert out['props'][0]['distanz_m'] == pytest.approx(50.0)


def test_buffer_then_intersection_gives_the_same_objects():
    buffered = geo.run('buffer', RIVER, None, 100)
    out = geo.run('intersection', POINTS, (buffered['geoms'], buffered['props']), None)
    assert [p['kennung'] for p in out['props']] == [1]


def test_distance_reports_every_object():
    out = geo.run('distance', POINTS, RIVER, None)
    assert [p['distanz_m'] for p in out['props']] == pytest.approx([50.0, 150.0, 1000.0])


def test_area_of_a_100_m_square():
    square = ([shapely.box(E, N, E + 100, N + 100)], [{}])
    out = geo.run('area', square, None, None)
    assert out['total'] == pytest.approx(10_000.0)
    assert out['unit'] == 'm2'


@pytest.mark.parametrize('op, b, d, message', [
    ('teleport', None, None, 'gibt es nicht'),
    ('intersection', None, None, 'zweite Quelle'),
    ('buffer', None, None, 'distanz_m'),
    ('buffer', None, -5, 'grösser als 0'),
])
def test_wrong_calls_name_the_argument(op, b, d, message):
    with pytest.raises(ArgumentError, match=message):
        geo.run(op, POINTS, b, d)


def test_degrees_are_refused_as_lv95():
    with pytest.raises(ArgumentError, match='Grad'):
        geo.check_lv95([shapely.Point(8.7, 47.3)], 'quelle_a')


def test_the_store_keeps_sources_per_user_and_forgets_the_oldest():
    store = SourceStore()
    first = store.put('u1', 'test', *POINTS, 'eins')
    assert first.name == 'test_1'
    with pytest.raises(ArgumentError, match='gibt es nicht'):
        store.get('u2', 'test_1')
    for _ in range(MAX_PER_USER):
        store.put('u1', 'test', *POINTS, 'mehr')
    with pytest.raises(ArgumentError):
        store.get('u1', 'test_1')
    assert len(store.listing('u1')) == MAX_PER_USER
