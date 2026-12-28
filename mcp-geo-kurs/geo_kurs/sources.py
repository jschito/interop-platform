"""Geometry results kept on the server, per participant, under a short name.

A language model cannot carry a few thousand river segments from one tool call into
the next: it would have to copy the coordinates token by token. So every tool that
produces geometries stores them here and answers with a name (``gewaesser_1``) and a
summary; ``geo_operation`` takes names. Everything is LV95 (EPSG:2056), in metres.

Bounded on purpose — one process serves the whole course: at most MAX_PER_USER
sources per participant (the oldest goes first), MAX_FEATURES features and
MAX_VERTICES coordinates per source, and a source expires after TTL_SECONDS.
"""

from __future__ import annotations

import time
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Any

import shapely
from shapely.geometry.base import BaseGeometry

from geo_kurs.checks import ArgumentError

MAX_PER_USER = 12
MAX_FEATURES = 5_000
MAX_VERTICES = 400_000
TTL_SECONDS = 3 * 3600


@dataclass
class Source:
    name: str
    kind: str
    geoms: list[BaseGeometry]
    props: list[dict[str, Any]]
    note: str
    created: float = field(default_factory=time.time)

    def __len__(self) -> int:
        return len(self.geoms)

    def bbox(self) -> list[float] | None:
        if not self.geoms:
            return None
        b = shapely.total_bounds(self.geoms)
        return [round(float(v), 1) for v in b]

    def summary(self, sample: int = 20) -> dict[str, Any]:
        types: dict[str, int] = {}
        for g in self.geoms:
            types[g.geom_type] = types.get(g.geom_type, 0) + 1
        return {
            'quelle': self.name,
            'anzahl': len(self.geoms),
            'geometrietypen': types,
            'bbox_lv95': self.bbox(),
            'hinweis': self.note,
            'beispiele': self.props[:sample],
        }


class SourceStore:
    def __init__(self) -> None:
        self._by_user: dict[str, OrderedDict[str, Source]] = {}
        self._counter: dict[str, int] = {}

    def _sweep(self, user: str) -> OrderedDict[str, Source]:
        now = time.time()
        sources = self._by_user.setdefault(user, OrderedDict())
        for name in [n for n, s in sources.items() if now - s.created > TTL_SECONDS]:
            sources.pop(name)
        return sources

    def put(self, user: str, kind: str, geoms: list[BaseGeometry],
            props: list[dict[str, Any]], note: str) -> Source:
        if len(geoms) > MAX_FEATURES:
            raise ArgumentError(
                f'Das Ergebnis hätte {len(geoms)} Objekte; erlaubt sind {MAX_FEATURES} je Quelle. '
                'Wählen Sie einen kleineren Ausschnitt oder filtern Sie stärker.'
            )
        vertices = int(shapely.get_num_coordinates(geoms).sum()) if geoms else 0
        if vertices > MAX_VERTICES:
            raise ArgumentError(
                f'Das Ergebnis hätte {vertices} Stützpunkte; erlaubt sind {MAX_VERTICES} je Quelle. '
                'Wählen Sie einen kleineren Ausschnitt.'
            )
        sources = self._sweep(user)
        n = self._counter.get(user, 0) + 1
        self._counter[user] = n
        source = Source(name=f'{kind}_{n}', kind=kind, geoms=geoms, props=props, note=note)
        sources[source.name] = source
        while len(sources) > MAX_PER_USER:
            sources.popitem(last=False)
        return source

    def get(self, user: str, name: str) -> Source:
        sources = self._sweep(user)
        source = sources.get(name.strip())
        if source is None:
            known = ', '.join(sources) or 'keine'
            raise ArgumentError(
                f'Quelle «{name}» gibt es nicht (mehr). Vorhanden: {known}. Quellen verfallen nach '
                f'{TTL_SECONDS // 3600} Stunden; es werden höchstens {MAX_PER_USER} behalten.'
            )
        return source

    def listing(self, user: str) -> list[dict[str, Any]]:
        return [
            {'quelle': s.name, 'anzahl': len(s), 'hinweis': s.note,
             'alter_min': round((time.time() - s.created) / 60)}
            for s in self._sweep(user).values()
        ]
