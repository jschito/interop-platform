"""The UMLT function catalogue.

"A mapping tool must be able to compute, not just rename." In UMLT every
assignment may call a function; the functions are declared in a function model
and — as Staub (2009, ch. 6.1) puts it — "must then of course still be programmed
and integrated into the transformation software". This module is that part.

Three origins are kept apart, and the catalogue says which is which:

  literature  declared in the mdWFS project's function model
              (Fichtinger 2011, table 12 and appendix C; Staub 2009, appendix E/F)
  lecture     the short spellings used on the course slides
              (AreaBuilder(...), ValueMapper(...), convertUnit(...))
  platform    additions of this implementation, for what teaching data needs

Functions never see evaluated arguments by default: each receives the argument
*expressions* and an evaluation context, because some of them work on a whole
class extent (`areabuilder` builds surfaces from all boundary lines of a pin) or
take a name rather than a value (the value map of `ValueMapper.map`).
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Protocol

from shapely.affinity import translate as shapely_translate
from shapely.geometry import LineString, MultiLineString, MultiPolygon, Point, Polygon
from shapely.geometry.base import BaseGeometry

from app.services.umlt.syntax import Expr, Path, Str, map_key


class Context(Protocol):
    """What a function may ask of the engine while one run is evaluated."""

    def ev(self, expr: Expr) -> Any: ...
    def warn(self, code: str, message: str) -> None: ...
    def value_map(self, name: str) -> dict[str, str] | None: ...
    def extent_values(self, path: Path) -> list[Any]: ...
    def label_point(self, line_path: Path) -> Any: ...
    def units(self, expr: Expr) -> tuple[str | None, str | None]: ...
    def built_areas(self, path: Path) -> list[Polygon]: ...
    def all_values(self, expr: Expr) -> list[Any]: ...


# What an argument is, for the static check. 'value' is evaluated per run;
# 'extent' is a pin->attribute path that stands for all objects of the pin;
# 'map' and 'type' are bare names.
ARG_VALUE, ARG_EXTENT, ARG_MAP, ARG_TYPE, ARG_TEXT = 'value', 'extent', 'map', 'type', 'text'


@dataclass
class Function:
    name: str
    aliases: tuple[str, ...]
    args: tuple[str, ...]
    optional: int
    result: str  # a type kind, or 'same' (as the first argument), or 'any'
    origin: str
    signature: str
    doc_en: str
    doc_de: str
    impl: Callable[[Context, list[Expr]], Any] = field(repr=False)
    variadic: bool = False

    def accepts(self, count: int) -> bool:
        if self.variadic:
            return count >= len(self.args) - self.optional
        return len(self.args) - self.optional <= count <= len(self.args)

    def arg_kind(self, index: int) -> str:
        return self.args[min(index, len(self.args) - 1)]

    def describe(self) -> dict[str, Any]:
        return {'name': self.name, 'aliases': list(self.aliases), 'origin': self.origin,
                'signature': self.signature, 'result': self.result,
                'doc_en': self.doc_en, 'doc_de': self.doc_de}


CATALOGUE: list[Function] = []
_BY_NAME: dict[str, Function] = {}


def _register(fn: Function) -> None:
    CATALOGUE.append(fn)
    for name in (fn.name, *fn.aliases):
        _BY_NAME[name.lower()] = fn


def lookup(name: str) -> Function | None:
    return _BY_NAME.get(name.lower())


def catalogue() -> list[dict[str, Any]]:
    return [fn.describe() for fn in CATALOGUE]


# ---------------------------------------------------------------- helpers


def _text(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def _number(value: Any) -> float | int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return value
    try:
        text = str(value).strip().replace("'", '')
        return float(text) if re.search(r'[.eE]', text) else int(text)
    except ValueError:
        return None


def _geom(value: Any) -> BaseGeometry | None:
    return value if isinstance(value, BaseGeometry) and not value.is_empty else None


# ------------------------------------------------------------- value maps


def _value_mapper(ctx: Context, args: list[Expr]) -> Any:
    value = ctx.ev(args[0])
    name = args[1].parts[0] if isinstance(args[1], Path) else str(ctx.ev(args[1]))
    table = ctx.value_map(name)
    if table is None:
        raise ValueError(f'There is no value map named {name!r}')
    if value is None:
        return None
    key = map_key(value)
    if key in table:
        return table[key]
    ctx.warn(f'map:{name}', f"Value map {name} has no entry for '{key}'")
    return None


_register(Function(
    'ValueMapper.map', ('ValueMapper', 'map'), (ARG_VALUE, ARG_MAP), 0, 'text', 'literature',
    'ValueMapper.map(value, MapName)',
    'Looks the value up in a value map (MAP … END) and returns the mapped value. '
    'A value without an entry becomes undefined and is reported.',
    'Schlägt den Wert in einer Wertzuweisungsliste (MAP … END) nach und liefert den '
    'zugeordneten Wert. Fehlt ein Eintrag, bleibt das Ergebnis undefiniert und wird gemeldet.',
    _value_mapper,
))


# ---------------------------------------------------------------- strings


def _concat(ctx: Context, args: list[Expr]) -> Any:
    parts = [_text(ctx.ev(a)) for a in args]
    if all(p is None for p in parts):
        return None
    return ''.join(p or '' for p in parts)


_register(Function(
    'String.concatenator', ('concatenator', 'StringConcatenator', 'String.concat'),
    (ARG_VALUE, ARG_VALUE), 0, 'text', 'literature',
    'String.concatenator(a, b, …)',
    'Joins texts. Undefined parts count as empty.',
    'Fügt Zeichenketten zusammen. Undefinierte Teile zählen als leer.',
    _concat, variadic=True,
))


def _substring(ctx: Context, args: list[Expr]) -> Any:
    text = _text(ctx.ev(args[0]))
    start = _number(ctx.ev(args[1]))
    if text is None or start is None:
        return None
    start = int(start)
    if len(args) > 2:
        length = _number(ctx.ev(args[2]))
        return text[start:start + int(length)] if length is not None else text[start:]
    return text[start:]


_register(Function(
    'String.subString', ('subString', 'substring'), (ARG_VALUE, ARG_VALUE, ARG_VALUE), 1,
    'text', 'literature', 'String.subString(text, startIndex [, length])',
    'Takes a part of a text. startIndex counts from 0.',
    'Entnimmt einen Teil einer Zeichenkette. startIndex zählt ab 0.',
    _substring,
))


def _simple_text(op: Callable[[str], Any]) -> Callable[[Context, list[Expr]], Any]:
    def impl(ctx: Context, args: list[Expr]) -> Any:
        text = _text(ctx.ev(args[0]))
        return None if text is None else op(text)
    return impl


_register(Function('String.toUpper', ('toUpper',), (ARG_VALUE,), 0, 'text', 'platform',
                   'String.toUpper(text)', 'Upper case.', 'Grossbuchstaben.',
                   _simple_text(str.upper)))
_register(Function('String.toLower', ('toLower',), (ARG_VALUE,), 0, 'text', 'platform',
                   'String.toLower(text)', 'Lower case.', 'Kleinbuchstaben.',
                   _simple_text(str.lower)))
_register(Function('String.trim', ('trim',), (ARG_VALUE,), 0, 'text', 'platform',
                   'String.trim(text)', 'Removes leading and trailing blanks.',
                   'Entfernt Leerzeichen am Anfang und am Ende.', _simple_text(str.strip)))
_register(Function('String.length', ('len',), (ARG_VALUE,), 0, 'numeric', 'platform',
                   'String.length(text)', 'Number of characters.', 'Anzahl Zeichen.',
                   _simple_text(len)))


def _replace(ctx: Context, args: list[Expr]) -> Any:
    text = _text(ctx.ev(args[0]))
    if text is None:
        return None
    return text.replace(_text(ctx.ev(args[1])) or '', _text(ctx.ev(args[2])) or '')


_register(Function('String.replace', ('replace',), (ARG_VALUE, ARG_VALUE, ARG_VALUE), 0, 'text',
                   'platform', 'String.replace(text, search, replacement)',
                   'Replaces every occurrence of search.', 'Ersetzt jedes Vorkommen von search.',
                   _replace))


def _split(ctx: Context, args: list[Expr]) -> Any:
    text = _text(ctx.ev(args[0]))
    separator = _text(ctx.ev(args[1])) or ';'
    if text is None:
        # Nothing to split is an empty list, not an undefined value: no part,
        # no object. An undefined value would create one object without content.
        return []
    parts = [p.strip() for p in text.split(separator)]
    return [p for p in parts if p]


_register(Function(
    'String.split', ('split',), (ARG_VALUE, ARG_VALUE), 0, 'bag', 'platform',
    'String.split(text, separator)',
    'Splits a text into its parts. Assigned to an attribute of an output pin, it creates '
    'ONE TARGET OBJECT PER PART — the way one object becomes several (1:n).',
    'Zerlegt einen Text in seine Teile. Einem Attribut eines Output-Pins zugewiesen, entsteht '
    'EIN ZIELOBJEKT PRO TEIL — so wird aus einem Objekt mehrere (1:n).',
    _split,
))


def _join(ctx: Context, args: list[Expr]) -> Any:
    separator = _text(ctx.ev(args[1])) if len(args) > 1 else ', '
    parts = [_text(v) for v in ctx.all_values(args[0])]
    parts = [p for p in parts if p]
    return separator.join(parts) if parts else None


_register(Function(
    'String.join', ('join',), (ARG_VALUE, ARG_VALUE), 1, 'text', 'platform',
    'String.join(pin->bag->attribute, separator)',
    'Joins the values of ALL elements of a BAG (or all partners of a role) into one text, '
    'in the order of the transfer file. A path through a BAG elsewhere reads only its first '
    'element. The counterpart of String.split, and of STRING_AGG in SQL.',
    'Verbindet die Werte ALLER Elemente eines BAG (oder aller Partner einer Rolle) zu einem Text, '
    'in der Reihenfolge der Transferdatei. Ein Pfad durch einen BAG liest sonst nur dessen erstes '
    'Element. Das Gegenstück zu String.split und zu STRING_AGG in SQL.',
    _join,
))


# ---------------------------------------------------------------- numbers


def _parse_number(ctx: Context, args: list[Expr]) -> Any:
    raw = ctx.ev(args[0])
    if raw is None:
        return None
    number = _number(raw)
    if number is None:
        ctx.warn('number', f"'{raw}' is not a number")
    return number


def _to_integer(ctx: Context, args: list[Expr]) -> Any:
    number = _parse_number(ctx, args)
    return None if number is None else int(round(number))


_register(Function('Integer.parseString', ('parseString', 'Real.parseString'), (ARG_VALUE,), 0,
                   'numeric', 'literature', 'Integer.parseString(text)',
                   'Converts a text into a number.', 'Wandelt eine Zeichenkette in eine Zahl um.',
                   _parse_number))
_register(Function('Integer.toInteger', ('toInteger',), (ARG_VALUE,), 0, 'numeric', 'literature',
                   'Integer.toInteger(value)', 'Converts a value into a whole number.',
                   'Wandelt einen Wert in eine ganze Zahl um.', _to_integer))


def _round(ctx: Context, args: list[Expr]) -> Any:
    number = _number(ctx.ev(args[0]))
    digits = _number(ctx.ev(args[1])) if len(args) > 1 else 0
    if number is None:
        return None
    result = round(float(number), int(digits or 0))
    return int(result) if not digits else result


_register(Function('Math.round', ('round',), (ARG_VALUE, ARG_VALUE), 1, 'numeric', 'platform',
                   'Math.round(number [, decimals])', 'Rounds a number.', 'Rundet eine Zahl.',
                   _round))

# Factors to a base unit, by the short name a model declares in brackets
# (`SquareMeters [m2]`). Deliberately a table, not a derivation from the UNIT
# definitions: INTERLIS writes `km = 1000 [m]` and `Gon = 200 / PI [rad]`, which
# read the factor in opposite directions, so deriving it would be right for one
# family of units and silently wrong for the other.
_UNITS: dict[str, tuple[str, float]] = {
    'm': ('length', 1.0), 'km': ('length', 1000.0), 'dm': ('length', 0.1),
    'cm': ('length', 0.01), 'mm': ('length', 0.001),
    'm2': ('area', 1.0), 'km2': ('area', 1e6), 'dm2': ('area', 1e-2), 'cm2': ('area', 1e-4),
    'mm2': ('area', 1e-6), 'ha': ('area', 1e4), 'a': ('area', 100.0),
    'm3': ('volume', 1.0), 'dm3': ('volume', 1e-3), 'cm3': ('volume', 1e-6), 'l': ('volume', 1e-3),
    's': ('time', 1.0), 'min': ('time', 60.0), 'h': ('time', 3600.0), 'd': ('time', 86400.0),
    'ms': ('speed', 1.0), 'kmh': ('speed', 1 / 3.6),
    'kg': ('mass', 1.0), 'g': ('mass', 1e-3), 't': ('mass', 1000.0),
    'rad': ('angle', 1.0), 'gon': ('angle', math.pi / 200), 'grads': ('angle', math.pi / 200),
    'degree': ('angle', math.pi / 180), 'deg': ('angle', math.pi / 180),
    'degrees': ('angle', math.pi / 180),
}


def unit_factor(source: str | None, target: str | None) -> float | None:
    """The factor that turns a value in `source` into one in `target`, if known."""
    a = _UNITS.get((source or '').lower())
    b = _UNITS.get((target or '').lower())
    if a is None or b is None or a[0] != b[0]:
        return None
    return a[1] / b[1]


def _convert_unit(ctx: Context, args: list[Expr]) -> Any:
    number = _number(ctx.ev(args[0]))
    if len(args) == 3:
        source, target = _text(ctx.ev(args[1])), _text(ctx.ev(args[2]))
    else:
        source, target = ctx.units(args[0])
    factor = unit_factor(source, target)
    if factor is None:
        raise ValueError(
            f'convertUnit cannot convert [{source or "no unit"}] into [{target or "no unit"}] — '
            'name both units, convertUnit(value, "cm2", "m2"), or multiply by the factor'
        )
    return None if number is None else number * factor


_register(Function(
    'convertUnit', ('Math.convertUnit',), (ARG_VALUE, ARG_VALUE, ARG_VALUE), 2, 'numeric', 'lecture',
    'convertUnit(value [, "fromUnit", "toUnit"])',
    'Converts between units. With one argument the units are read from the two models: '
    'the unit of the source attribute and the unit of the target attribute.',
    'Rechnet zwischen Einheiten um. Mit einem Argument werden die Einheiten aus den beiden '
    'Modellen gelesen: jene des Quellattributs und jene des Zielattributs.',
    _convert_unit,
))


# ------------------------------------------------------------------ dates

_DATE_PATTERNS = ('YYYYMMDD', 'YYYY-MM-DD', 'DD.MM.YYYY', 'DD/MM/YYYY', 'YYYY/MM/DD')


def parse_date(text: str, pattern: str | None = None) -> str | None:
    """A date text -> 'YYYY-MM-DD' (INTERLIS.XMLDate), or None if it does not fit."""
    for candidate in ([pattern] if pattern else _DATE_PATTERNS):
        regex = re.escape(candidate)
        for token, group in (('YYYY', r'(?P<y>\d{4})'), ('MM', r'(?P<m>\d{1,2})'),
                             ('DD', r'(?P<d>\d{1,2})')):
            regex = regex.replace(token, group, 1)
        m = re.fullmatch(regex, text.strip())
        if not m:
            continue
        year, month, day = int(m['y']), int(m['m']), int(m['d'])
        if 1 <= month <= 12 and 1 <= day <= 31:
            return f'{year:04d}-{month:02d}-{day:02d}'
    return None


def _to_xml_date(ctx: Context, args: list[Expr]) -> Any:
    raw = _text(ctx.ev(args[0]))
    if raw is None or not raw.strip():
        return None
    pattern = _text(ctx.ev(args[1])) if len(args) > 1 else None
    result = parse_date(raw, pattern)
    if result is None:
        ctx.warn('date', f"'{raw}' is not a date" + (f' of the form {pattern}' if pattern else ''))
    return result


_register(Function(
    'Date.toXmlDate', ('toXmlDate',), (ARG_VALUE, ARG_VALUE), 1, 'date', 'platform',
    'Date.toXmlDate(text [, "YYYYMMDD"])',
    'Reads a date written as text and returns an INTERLIS.XMLDate (YYYY-MM-DD). The pattern '
    'uses YYYY, MM and DD; without one the usual forms are tried.',
    'Liest ein als Text geschriebenes Datum und liefert ein INTERLIS.XMLDate (YYYY-MM-DD). '
    'Das Muster verwendet YYYY, MM und DD; ohne Muster werden die üblichen Formen versucht.',
    _to_xml_date,
))


# --------------------------------------------------------------- geometry


def polygonize_lines(lines: list[BaseGeometry]) -> list[Polygon]:
    """Surfaces from boundary lines: node the line work, then build the faces."""
    from shapely.ops import polygonize, unary_union

    usable = [g for g in lines if isinstance(g, (LineString, MultiLineString)) and not g.is_empty]
    if not usable:
        return []
    return [p for p in polygonize(unary_union(usable)) if p.area > 0]


def _area_builder(ctx: Context, args: list[Expr]) -> Any:
    if not isinstance(args[0], Path) or len(args[0].parts) != 2:
        raise ValueError('areabuilder needs the boundary lines as pin->attribute')
    areas = ctx.built_areas(args[0])
    point = _geom(ctx.ev(args[1])) if len(args) > 1 else _geom(ctx.label_point(args[0]))
    if point is None:
        return None
    if not isinstance(point, Point):
        point = point.representative_point()
    hits = [a for a in areas if a.contains(point)]
    if not hits:
        ctx.warn('area', 'No closed boundary surrounds the label point')
        return None
    # Nested boundaries: the innermost surface is the one the point labels.
    return min(hits, key=lambda a: a.area)


_AREA_DOC_EN = (
    'Builds surfaces from all boundary lines of an input pin and returns the one that '
    'contains the label point of the current object — the INTERLIS 1 way of storing an area '
    'as boundary lines plus a point, turned into one surface per object. With one argument '
    'the label point is taken from the virtual association '
    '"WHERE point INSIDE AreaBuilder(lines)".'
)
_AREA_DOC_DE = (
    'Bildet Flächen aus allen Randlinien eines Input-Pins und liefert jene, die den '
    'Bezugspunkt des aktuellen Objekts enthält — die INTERLIS-1-Art, eine Fläche als '
    'Randlinien plus Punkt zu speichern, wird zu einer Fläche pro Objekt. Mit einem Argument '
    'stammt der Bezugspunkt aus der virtuellen Assoziation '
    '"WHERE punkt INSIDE AreaBuilder(linien)".'
)

_register(Function(
    'Topo.areabuilder', ('areabuilder', 'AreaBuilder'), (ARG_EXTENT, ARG_VALUE), 1, 'surface',
    'literature', 'Topo.areabuilder(linePin->lineAttribute [, point])',
    _AREA_DOC_EN, _AREA_DOC_DE, _area_builder,
))


def _polygon_builder(ctx: Context, args: list[Expr]) -> Any:
    line = _geom(ctx.ev(args[0]))
    if line is None:
        return None
    areas = polygonize_lines([line])
    if not areas:
        ctx.warn('polygon', 'The line is not closed, so it encloses no surface')
        return None
    return areas[0] if len(areas) == 1 else MultiPolygon(areas)


_register(Function(
    'Topo.polygonbuilder', ('polygonbuilder',), (ARG_VALUE,), 0, 'surface', 'literature',
    'Topo.polygonbuilder(line)',
    'Turns the closed line of ONE object into a surface.',
    'Macht aus dem geschlossenen Linienzug EINES Objekts eine Fläche.',
    _polygon_builder,
))


def _boundary(ctx: Context, args: list[Expr]) -> Any:
    surface = _geom(ctx.ev(args[0]))
    if surface is None:
        return None
    boundary = surface.boundary
    if isinstance(boundary, MultiLineString) and len(boundary.geoms) == 1:
        return boundary.geoms[0]
    return boundary


_register(Function('Geometry.boundary', ('boundary',), (ARG_VALUE,), 0, 'polyline', 'literature',
                   'Geometry.boundary(surface)', 'The boundary line of a surface.',
                   'Der Randlinienzug einer Fläche.', _boundary))


def _measure(attr: str) -> Callable[[Context, list[Expr]], Any]:
    def impl(ctx: Context, args: list[Expr]) -> Any:
        geom = _geom(ctx.ev(args[0]))
        return None if geom is None else float(getattr(geom, attr))
    return impl


_register(Function('Geometry.area', ('area',), (ARG_VALUE,), 0, 'numeric', 'literature',
                   'Geometry.area(surface)',
                   'The area of a surface, in the square of the coordinate unit.',
                   'Der Flächeninhalt, im Quadrat der Koordinateneinheit.', _measure('area')))
_register(Function('Geometry.length', ('length',), (ARG_VALUE,), 0, 'numeric', 'platform',
                   'Geometry.length(line)', 'The length of a line or of a boundary.',
                   'Die Länge einer Linie oder eines Umrisses.', _measure('length')))


def _centroid(ctx: Context, args: list[Expr]) -> Any:
    geom = _geom(ctx.ev(args[0]))
    if geom is None:
        return None
    # For a surface, a point that is guaranteed to lie inside it: a centroid can
    # fall outside an L-shaped building, and a label point outside its object is
    # exactly the error an AREA model forbids.
    return geom.representative_point() if isinstance(geom, (Polygon, MultiPolygon)) else geom.centroid


_register(Function('Geometry.centroid', ('centroid', 'Geometry.pointOnSurface'), (ARG_VALUE,), 0,
                   'coord', 'platform', 'Geometry.centroid(geometry)',
                   'A point inside the geometry (for a surface: guaranteed inside).',
                   'Ein Punkt innerhalb der Geometrie (bei Flächen garantiert innen).', _centroid))


def _point(ctx: Context, args: list[Expr]) -> Any:
    x, y = _number(ctx.ev(args[0])), _number(ctx.ev(args[1]))
    return None if x is None or y is None else Point(float(x), float(y))


_register(Function('Geometry.point', ('point',), (ARG_VALUE, ARG_VALUE), 0, 'coord', 'platform',
                   'Geometry.point(c1, c2)', 'A coordinate from two numbers.',
                   'Eine Koordinate aus zwei Zahlen.', _point))


def _translate(ctx: Context, args: list[Expr]) -> Any:
    geom = _geom(ctx.ev(args[0]))
    dx, dy = _number(ctx.ev(args[1])), _number(ctx.ev(args[2]))
    if geom is None or dx is None or dy is None:
        return None
    return shapely_translate(geom, xoff=float(dx), yoff=float(dy))


_register(Function(
    'Geometry.translate', ('translate',), (ARG_VALUE, ARG_VALUE, ARG_VALUE), 0, 'same', 'platform',
    'Geometry.translate(geometry, dx, dy)',
    'The geometry shifted by dx, dy — a point, a line or a surface. LV03 → LV95 is '
    'translate(g, 2000000, 1000000): an offset that is exact to about a metre, not a datum '
    'transformation (that needs FINELTRA).',
    'Die Geometrie um dx, dy verschoben — Punkt, Linie oder Fläche. LV03 → LV95 ist '
    'translate(g, 2000000, 1000000): eine Verschiebung, auf etwa einen Meter genau, keine '
    'Bezugsrahmentransformation (dafür braucht es FINELTRA).',
    _translate))


def _ordinate(index: int) -> Callable[[Context, list[Expr]], Any]:
    def impl(ctx: Context, args: list[Expr]) -> Any:
        geom = _geom(ctx.ev(args[0]))
        if not isinstance(geom, Point):
            return None
        return geom.x if index == 0 else geom.y
    return impl


_register(Function('Geometry.c1', ('c1',), (ARG_VALUE,), 0, 'numeric', 'platform',
                   'Geometry.c1(coord)', 'First ordinate of a coordinate (LV95: East).',
                   'Erste Ordinate einer Koordinate (LV95: Ost).', _ordinate(0)))
_register(Function('Geometry.c2', ('c2',), (ARG_VALUE,), 0, 'numeric', 'platform',
                   'Geometry.c2(coord)', 'Second ordinate of a coordinate (LV95: North).',
                   'Zweite Ordinate einer Koordinate (LV95: Nord).', _ordinate(1)))


# ------------------------------------------------------------ type, logic


def _is_of_type(ctx: Context, args: list[Expr]) -> Any:
    # The conversion itself happens where every assignment ends up: when the
    # value is written into the target attribute, whose type the model fixes.
    return ctx.ev(args[0])


_register(Function(
    'Type.isOfType', ('isOfType',), (ARG_VALUE, ARG_TYPE), 0, 'same', 'literature',
    'Type.isOfType(value, TYPE)',
    'States the type a value is to be read as. The conversion follows from the type of the '
    'target attribute, so this is documentation that the checker can read.',
    'Gibt an, als welcher Typ ein Wert zu lesen ist. Die Umwandlung ergibt sich aus dem Typ '
    'des Zielattributs; die Funktion dokumentiert die Absicht.',
    _is_of_type,
))


def _if(ctx: Context, args: list[Expr]) -> Any:
    return ctx.ev(args[1]) if ctx.ev(args[0]) else ctx.ev(args[2])


_register(Function('if', ('Logic.if',), (ARG_VALUE, ARG_VALUE, ARG_VALUE), 0, 'any', 'platform',
                   'if(condition, thenValue, elseValue)', 'Chooses between two values.',
                   'Wählt zwischen zwei Werten.', _if))


def _coalesce(ctx: Context, args: list[Expr]) -> Any:
    for arg in args:
        value = ctx.ev(arg)
        if value is not None and value != '':
            return value
    return None


_register(Function('coalesce', ('Logic.coalesce',), (ARG_VALUE, ARG_VALUE), 0, 'same', 'platform',
                   'coalesce(a, b, …)', 'The first value that is defined.',
                   'Der erste definierte Wert.', _coalesce, variadic=True))


def _is_defined(ctx: Context, args: list[Expr]) -> Any:
    value = ctx.ev(args[0])
    return value is not None and value != ''


_register(Function('isDefined', ('DEFINED',), (ARG_VALUE,), 0, 'boolean', 'platform',
                   'isDefined(value)', 'Whether a value is defined.',
                   'Ob ein Wert definiert ist.', _is_defined))


def as_text(value: Any) -> str | None:
    return _text(value)


def as_number(value: Any) -> float | int | None:
    return _number(value)


# A function argument that is a bare quoted text is a constant — used by the
# checker to read unit names and date patterns without evaluating anything.
def constant_text(expr: Expr) -> str | None:
    return expr.value if isinstance(expr, Str) else None
