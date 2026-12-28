"""The fixed geo operations of «geo-kurs», in LV95 metres, with GEOS (shapely).

A language model gets no free code to run here: a closed list of operations, each
with its arguments checked, computed in-process. GEOS is the
engine PostGIS uses as well, so results match the SQL reference of the exercise.
"""

from __future__ import annotations

from typing import Any

import shapely
from shapely.geometry.base import BaseGeometry
from shapely.strtree import STRtree

from geo_kurs.checks import ArgumentError, LV95_E, LV95_N

OPERATIONS = {
    'buffer': 'Puffer um jedes Objekt von A; «distanz_m» = Pufferbreite in Metern.',
    'intersection': 'Schnitt jedes Objekts von A mit der Vereinigung von B (leere Schnitte fallen weg).',
    'difference': 'Jedes Objekt von A ohne die Vereinigung von B.',
    'union': 'Alle Objekte von A zu einem verschmelzen.',
    'within_distance': 'Die Objekte von A, die höchstens «distanz_m» Meter von einem Objekt von B entfernt sind.',
    'distance': 'Für jedes Objekt von A die kürzeste Distanz zu B in Metern.',
    'area': 'Fläche jedes Objekts von A in m² und die Summe.',
    'length': 'Länge (Linien) bzw. Umfang (Flächen) jedes Objekts von A in Metern und die Summe.',
    'centroid': 'Schwerpunkt jedes Objekts von A.',
}
NEEDS_B = {'intersection', 'difference', 'within_distance', 'distance'}
NEEDS_DISTANCE = {'buffer', 'within_distance'}
MAX_DISTANCE_M = 50_000.0


def check_lv95(geoms: list[BaseGeometry], label: str) -> None:
    """Refuse coordinates that are not LV95 — the classic degrees-as-metres mistake."""
    if not geoms:
        return
    e1, n1, e2, n2 = shapely.total_bounds(geoms)
    if all(abs(v) <= 400 for v in (e1, n1, e2, n2)):
        raise ArgumentError(
            f'{label} hat Koordinaten in Grad (WGS 84). Dieser Server rechnet in LV95 (EPSG:2056, Meter).'
        )
    if e1 < LV95_E[0] or e2 > LV95_E[1] or n1 < LV95_N[0] or n2 > LV95_N[1]:
        raise ArgumentError(f'{label} liegt nicht in der Schweiz (LV95, EPSG:2056).')


def run(operation: str, a: tuple[list[BaseGeometry], list[dict]],
        b: tuple[list[BaseGeometry], list[dict]] | None,
        distance_m: float | None) -> dict[str, Any]:
    """Return {'geoms', 'props'} for a new source, or {'values', 'total'} for a measure."""
    if operation not in OPERATIONS:
        raise ArgumentError(
            f'«operation» = {operation!r} gibt es nicht. Erlaubt: {", ".join(OPERATIONS)}.'
        )
    if operation in NEEDS_B and b is None:
        raise ArgumentError(f'«{operation}» braucht eine zweite Quelle («quelle_b»).')
    if operation in NEEDS_DISTANCE:
        if distance_m is None:
            raise ArgumentError(f'«{operation}» braucht «distanz_m» (Meter).')
        if not 0 < distance_m <= MAX_DISTANCE_M:
            raise ArgumentError(f'«distanz_m» muss grösser als 0 und höchstens {MAX_DISTANCE_M:.0f} m sein.')
    ga, pa = a
    if not ga:
        raise ArgumentError('Quelle A ist leer.')

    if operation == 'buffer':
        return {'geoms': list(shapely.buffer(ga, distance_m)), 'props': [dict(p) for p in pa]}
    if operation == 'centroid':
        return {'geoms': list(shapely.centroid(ga)), 'props': [dict(p) for p in pa]}
    if operation == 'union':
        merged = shapely.union_all(ga)
        return {'geoms': [merged], 'props': [{'objekte_vereinigt': len(ga)}]}
    if operation in ('area', 'length'):
        measure = shapely.area(ga) if operation == 'area' else shapely.length(ga)
        unit = 'm2' if operation == 'area' else 'm'
        values = [{**p, unit: round(float(v), 2)} for p, v in zip(pa, measure)]
        return {'values': values, 'total': round(float(measure.sum()), 2), 'unit': unit}

    gb = b[0]
    if not gb:
        raise ArgumentError('Quelle B ist leer.')
    if operation in ('intersection', 'difference'):
        other = shapely.union_all(gb)
        out = shapely.intersection(ga, other) if operation == 'intersection' else shapely.difference(ga, other)
        keep = [i for i, g in enumerate(out) if not g.is_empty]
        return {'geoms': [out[i] for i in keep], 'props': [dict(pa[i]) for i in keep]}

    # distance / within_distance: nearest object of B for every object of A, via an index.
    tree = STRtree(gb)
    idx_a, idx_b = tree.query_nearest(ga, all_matches=False, return_distance=False)
    nearest = {int(i): int(j) for i, j in zip(idx_a, idx_b)}
    dist = {i: float(ga[i].distance(gb[j])) for i, j in nearest.items()}
    if operation == 'distance':
        props = [{**pa[i], 'distanz_m': round(dist[i], 2)} for i in range(len(ga))]
        return {'geoms': list(ga), 'props': props}
    keep = [i for i in range(len(ga)) if dist[i] <= distance_m]
    return {'geoms': [ga[i] for i in keep],
            'props': [{**pa[i], 'distanz_m': round(dist[i], 2)} for i in keep]}
