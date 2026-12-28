"""Argument checks of the «geo-kurs» tools — pure functions, no SDK, no database.

Every refusal names the argument and the allowed range, so a language model can
correct its call (course module 6, "Gute Werkzeuge"). The messages are German,
like the course.
"""

from __future__ import annotations

import re

# Switzerland in LV95 (EPSG:2056), generously: a box the size of the country plus
# a margin. Anything outside is almost always degrees passed as metres.
LV95_E = (2_450_000.0, 2_850_000.0)
LV95_N = (1_050_000.0, 1_310_000.0)
MAX_BBOX_SIDE_M = 5_000.0

_CANTONS = {
    'AG', 'AI', 'AR', 'BE', 'BL', 'BS', 'FR', 'GE', 'GL', 'GR', 'JU', 'LU', 'NE',
    'NW', 'OW', 'SG', 'SH', 'SO', 'SZ', 'TG', 'TI', 'UR', 'VD', 'VS', 'ZG', 'ZH',
}


class ArgumentError(ValueError):
    """A tool argument outside its allowed range; the message is for the model."""


# ----------------------------------------------------------------- SPARQL text
def sparql_string(value: str, name: str, max_len: int = 80) -> str:
    """A user value as a SPARQL string literal, quotes and backslashes escaped.

    The fixed query pattern of kulturgueter_suchen splices values into the query
    text; this is what keeps a value from closing the literal and adding a clause.
    """
    value = value.strip()
    if not value:
        raise ArgumentError(f'«{name}» ist leer.')
    if len(value) > max_len:
        raise ArgumentError(f'«{name}» ist zu lang (höchstens {max_len} Zeichen).')
    if any(ord(c) < 32 for c in value):
        raise ArgumentError(f'«{name}» enthält Steuerzeichen.')
    escaped = value.replace('\\', '\\\\').replace('"', '\\"')
    return f'"{escaped}"'


def canton_code(value: str) -> str:
    code = value.strip().upper()
    if code not in _CANTONS:
        raise ArgumentError(
            f'«kanton» = {value!r} ist kein Kantonskürzel. Erlaubt: zwei Buchstaben wie ZH, BE, GE.'
        )
    return code


# -------------------------------------------------------------------- LV95 box
def check_bbox_lv95(bbox: list[float], max_side: float = MAX_BBOX_SIDE_M) -> tuple[float, float, float, float]:
    """[E_min, N_min, E_max, N_max] in LV95 metres, inside Switzerland, at most max_side wide."""
    if len(bbox) != 4:
        raise ArgumentError(
            '«bbox_lv95» braucht vier Zahlen: [E_min, N_min, E_max, N_max] in LV95 (Meter).'
        )
    e1, n1, e2, n2 = (float(v) for v in bbox)
    if all(abs(v) < 400 for v in (e1, n1, e2, n2)):
        raise ArgumentError(
            '«bbox_lv95» sieht nach Grad (WGS 84) aus. Erwartet sind LV95-Koordinaten in Metern, '
            'z. B. [2695000, 1243000, 2698000, 1246000].'
        )
    if e1 >= e2 or n1 >= n2:
        raise ArgumentError('«bbox_lv95»: E_min < E_max und N_min < N_max, Reihenfolge [E_min, N_min, E_max, N_max].')
    for e in (e1, e2):
        if not LV95_E[0] <= e <= LV95_E[1]:
            raise ArgumentError(f'«bbox_lv95»: Ost-Wert {e:.0f} liegt nicht in der Schweiz (LV95: {LV95_E[0]:.0f}–{LV95_E[1]:.0f}).')
    for n in (n1, n2):
        if not LV95_N[0] <= n <= LV95_N[1]:
            raise ArgumentError(f'«bbox_lv95»: Nord-Wert {n:.0f} liegt nicht in der Schweiz (LV95: {LV95_N[0]:.0f}–{LV95_N[1]:.0f}).')
    if e2 - e1 > max_side or n2 - n1 > max_side:
        raise ArgumentError(
            f'«bbox_lv95» ist {e2 - e1:.0f} × {n2 - n1:.0f} m gross; erlaubt sind höchstens '
            f'{max_side:.0f} × {max_side:.0f} m. Wählen Sie einen kleineren Ausschnitt.'
        )
    return e1, n1, e2, n2


def looks_like_degrees(coords: list[tuple[float, float]]) -> bool:
    return bool(coords) and all(abs(x) <= 180 and abs(y) <= 90 for x, y in coords)


# ----------------------------------------------------------------------- SQL
_COMMENT_RE = re.compile(r'--[^\n]*|/\*.*?\*/', re.DOTALL)
_LEADING_RE = re.compile(r'^\s*(\w+)', re.IGNORECASE)


def check_select(sql: str, max_len: int = 10_000) -> str:
    """One SELECT or WITH statement, trailing semicolon removed.

    This is the friendly first line. The fence is the database: the role can read
    three schemas and nothing else, the transaction is read-only, and asyncpg sends
    a prepared statement, which refuses a second command on its own.
    """
    text = sql.strip()
    if not text:
        raise ArgumentError('«sql» ist leer.')
    if len(text) > max_len:
        raise ArgumentError(f'«sql» ist zu lang (höchstens {max_len} Zeichen).')
    text = text.rstrip().rstrip(';').rstrip()
    bare = _COMMENT_RE.sub(' ', text)
    if ';' in bare:
        raise ArgumentError('«sql»: nur eine Anweisung, ohne Semikolon in der Mitte.')
    match = _LEADING_RE.match(bare)
    keyword = match.group(1).upper() if match else ''
    if keyword not in ('SELECT', 'WITH'):
        raise ArgumentError(
            f'«sql» beginnt mit {keyword or "nichts"}: erlaubt sind nur Abfragen mit SELECT oder WITH. '
            'Dieses Werkzeug liest nur – Ändern und Löschen sind nicht möglich.'
        )
    return text


def clamp(value: int, low: int, high: int, name: str) -> int:
    if value < low or value > high:
        raise ArgumentError(f'«{name}» muss zwischen {low} und {high} liegen (war {value}).')
    return value
