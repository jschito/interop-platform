"""Executes a UMLT transformation: source store -> target store.

What one TRAFO_ACTION means here, stated once because the published grammar
leaves it to the implementation:

  * The FIRST input pin drives the action: it runs once per object of that pin
    (after the pin's WHERE selection).
  * Every further input pin is reached from an earlier one — through a VIRTUAL
    ASSOCIATION of the transformation, or through an association of the source
    model. Each partner found gives one run (a join); a run without a partner is
    kept with that pin undefined (leftjoin) unless the virtual role says {1}
    (equijoin).
  * An input pin that is connected to nothing is available as a whole only —
    to `Topo.areabuilder`, which builds surfaces from all of its lines.
  * Each run creates one object per output pin. A rule that yields several
    values (`String.split`) creates one object per value instead: 1:n.

Identifiers and associations follow Staub (2009, ch. 5.4.3): object identifiers
are carried over from the driving source object; a target association is
realised from an explicit rule, between objects created in the same run, or —
when exactly one association of the source model corresponds — from that one.

The engine never refuses to produce an invalid result. A missing mandatory
value, an enumeration value the target does not know: these are written (or
left empty) and reported, and it is the validation of the target transfer file
against the target model that gives the verdict. The mapping is a hypothesis;
the model is the judge.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from shapely.geometry import (
    LineString,
    MultiLineString,
    MultiPoint,
    MultiPolygon,
    Point,
    Polygon,
)
from shapely.geometry.base import BaseGeometry

from app.services.umlt import functions
from app.services.umlt.check import ActionPlan, Join, Plan
from app.services.umlt.model import GEOMETRY_KINDS, ModelIndex
from app.services.umlt.store import Obj, Store
from app.services.umlt.syntax import (
    Binary,
    Call,
    EnumConst,
    Expr,
    Num,
    Path,
    Str,
    Unary,
    Undefined,
    TOPOLOGICAL,
    format_expr,
    map_key,
)

MAX_JOIN_PAIRS = 3_000_000
MAX_LINEAGE = 400
MAX_EXAMPLES = 5


class TransformationError(Exception):
    """The mapping cannot be executed at all (as opposed to: produced bad data)."""


class _Skip(Exception):
    """A single rule failed for a single object; the object goes on without it."""


@dataclass(eq=False)
class _Pending:
    """An output object while its run is still being evaluated."""

    local: str
    cls: dict[str, Any]
    pin: str
    values: dict[str, Any] = field(default_factory=dict)
    refs: dict[str, Any] = field(default_factory=dict)
    created: list['_Created'] = field(default_factory=list)


@dataclass(eq=False)
class _Created:
    cls: dict[str, Any]
    pin: str
    action: str
    run: int
    origin: Obj | None
    sources: list[Obj]
    values: dict[str, Any]
    refs: dict[str, Any]
    tid: str = ''
    t_id: int = 0


class _Problems:
    def __init__(self) -> None:
        self._items: dict[tuple[str, str, str, str], dict[str, Any]] = {}

    def add(self, action: str | None, target: str | None, code: str, message: str,
            example: str | None = None) -> None:
        key = (action or '', target or '', code, message)
        item = self._items.setdefault(key, {
            'action': action, 'target': target, 'code': code, 'message': message,
            'count': 0, 'examples': [],
        })
        item['count'] += 1
        if example and example not in item['examples'] and len(item['examples']) < MAX_EXAMPLES:
            item['examples'].append(example)

    def as_list(self) -> list[dict[str, Any]]:
        return sorted(self._items.values(), key=lambda p: -p['count'])


def _truthy(value: Any) -> bool:
    if isinstance(value, str):
        return value.strip().lower() not in ('', 'false', '0')
    return bool(value)


def _comparable(a: Any, b: Any) -> tuple[Any, Any]:
    """Two values in a form in which they can be compared.

    A code stored as the number 1 in one model and as the text "1" in the other
    is the same code, so numbers are compared as numbers wherever both sides can
    be read as one.
    """
    na, nb = functions.as_number(a), functions.as_number(b)
    if na is not None and nb is not None and not isinstance(a, bool) and not isinstance(b, bool):
        return na, nb
    return map_key(a), map_key(b)


class _Run(functions.Context):
    """The evaluation context of one run of one action (or of one WHERE)."""

    def __init__(self, engine: 'Engine', ap: ActionPlan | None, inputs: dict[str, Obj | None],
                 *, pin_names: bool = False) -> None:
        self.engine = engine
        self.ap = ap
        self.inputs = inputs
        # In a WHERE of a pin or of a virtual association, names are transformation
        # pins; inside an action they are the action's own pin names.
        self.pin_names = pin_names
        self.outs: dict[str, _Pending] = {}
        self.vars: dict[str, Any] = {}
        self.sets: set[str] = set()
        self.wanted: dict[str, Any] | None = None
        self.where: tuple[str | None, str | None] = (ap.action.name if ap else None, None)

    # -- Context ---------------------------------------------------------

    def warn(self, code: str, message: str) -> None:
        origin = next((o for o in self.inputs.values() if o is not None), None)
        self.engine.problems.add(self.where[0], self.where[1], code, message,
                                 origin.label if origin else None)

    def value_map(self, name: str) -> dict[str, str] | None:
        if self.ap is not None and name in self.ap.maps:
            return self.ap.maps[name]
        for vmap in self.engine.plan.mapping.maps:
            if vmap.name == name:
                return vmap.lookup()
        return None

    def _pin_of(self, local: str) -> str:
        if self.pin_names or self.ap is None:
            return local
        join = self.ap.join(local)
        return join.pin if join else local

    def extent_values(self, path: Path) -> list[Any]:
        pin = self._pin_of(path.parts[0])
        return [o.values.get(path.parts[1]) for o in self.engine.extent(pin)]

    def built_areas(self, path: Path) -> list[Polygon]:
        pin = self._pin_of(path.parts[0])
        key = (pin, path.parts[1])
        if key not in self.engine.areas:
            lines = [v for v in self.extent_values(path) if isinstance(v, BaseGeometry)]
            self.engine.areas[key] = functions.polygonize_lines(lines)
        return self.engine.areas[key]

    def label_point(self, line_path: Path) -> Any:
        pin = self._pin_of(line_path.parts[0])
        declared = self.engine.plan.label_points.get((pin, line_path.parts[1]))
        if declared is not None:
            if self.pin_names or self.ap is None:
                return self.ev(declared)
            local = next((j.local for j in self.ap.joins if j.pin == declared.parts[0]), None)
            if local is not None:
                return self.ev(Path([local, *declared.parts[1:]]))
        # No declaration: the driving object's only point attribute is the label.
        if self.ap is not None and self.ap.joins:
            driving = self.ap.joins[0]
            obj = self.inputs.get(driving.local)
            points = [a['name'] for a in driving.cls['attributes'] if a['type']['kind'] == 'coord']
            if obj is not None and len(points) == 1:
                return obj.values.get(points[0])
        return None

    def units(self, expr: Expr) -> tuple[str | None, str | None]:
        source = None
        if isinstance(expr, Path) and self.ap is not None and len(expr.parts) >= 2:
            join = self.ap.join(expr.parts[0])
            cls = join.cls if join else None
            for part in expr.parts[1:]:
                if cls is None:
                    break
                attribute = ModelIndex.attribute(cls, part)
                if attribute is not None:
                    source = attribute['type'].get('unit')
                    break
                role = ModelIndex.role(cls, part)
                cls = self.engine.plan.source.classes.get(role['target']) if role else None
        return source, (self.wanted or {}).get('unit')

    # -- evaluation ------------------------------------------------------

    def ev(self, expr: Expr) -> Any:
        if isinstance(expr, Num):
            return expr.value
        if isinstance(expr, Str):
            return expr.value
        if isinstance(expr, EnumConst):
            return expr.value
        if isinstance(expr, Undefined):
            return None
        if isinstance(expr, Path):
            return self._path(expr)
        if isinstance(expr, Unary):
            value = self.ev(expr.operand)
            if expr.op == 'NOT':
                return not _truthy(value)
            number = functions.as_number(value)
            return None if number is None else -number
        if isinstance(expr, Binary):
            return self._binary(expr)
        if isinstance(expr, Call):
            fn = functions.lookup(expr.name)
            if fn is None:
                raise TransformationError(f'The function {expr.name} is not implemented')
            try:
                return fn.impl(self, expr.args)
            except (ValueError, TypeError, ArithmeticError) as exc:
                raise _Skip(f'{fn.name}: {exc}') from exc
        raise TransformationError(f'Cannot evaluate {expr!r}')

    def _path(self, path: Path) -> Any:
        root = path.parts[0]
        if root in self.vars:
            return self.vars[root]
        if root in self.outs:
            return self.outs[root]
        if root in self.sets:
            raise _Skip(f'{root} is not associated with the driving pin; it has no single object')
        if root not in self.inputs:
            raise TransformationError(f'{root} is not a pin or a variable here')
        value: Any = self.inputs[root]
        cls = self._class_of(root)
        for part in path.parts[1:]:
            if isinstance(value, list):
                # A BAG of structures on the way: the first element is read. To
                # run once per element, the structure is an input pin of its own.
                value = value[0] if value else None
            if value is None:
                return None
            if not isinstance(value, Obj) or cls is None:
                raise _Skip(f'{format_expr(path)}: nothing can follow a value')
            attribute = ModelIndex.attribute(cls, part)
            if attribute is not None:
                value = value.values.get(part)
                cls = self._struct_class(attribute)
                continue
            role = ModelIndex.role(cls, part)
            if role is None:
                raise TransformationError(f'{cls["name"]} has no attribute or role {part}')
            partners = self.engine.source.navigate(cls, value, role)
            value = partners[0] if partners else None
            if value is not None:
                # Read through a role, not through a pin — it still contributed.
                self.engine.note_used(value)
            cls = self.engine.plan.source.classes.get(role['target'])
        return value

    def _struct_class(self, attribute: dict[str, Any]) -> dict[str, Any] | None:
        """The structure an attribute holds (None for a plain value)."""
        type_info = attribute['type']
        if type_info.get('kind') in ('structure', 'bag') and type_info.get('struct'):
            return self.engine.plan.source.classes.get(type_info['struct'])
        return None

    def all_values(self, expr: Expr) -> list[Any]:
        """Every value a path reaches, through every element of every BAG and
        every partner of every role on the way (String.join)."""
        if not isinstance(expr, Path) or expr.parts[0] not in self.inputs:
            value = self.ev(expr)
            return value if isinstance(value, list) else [value]
        level: list[tuple[Any, dict[str, Any] | None]] = [(self.inputs[expr.parts[0]],
                                                          self._class_of(expr.parts[0]))]
        for part in expr.parts[1:]:
            following: list[tuple[Any, dict[str, Any] | None]] = []
            for value, cls in level:
                for item in (value if isinstance(value, list) else [value]):
                    if not isinstance(item, Obj) or cls is None:
                        continue
                    attribute = ModelIndex.attribute(cls, part)
                    if attribute is not None:
                        following.append((item.values.get(part), self._struct_class(attribute)))
                        continue
                    role = ModelIndex.role(cls, part)
                    if role is None:
                        raise TransformationError(f'{cls["name"]} has no attribute or role {part}')
                    target = self.engine.plan.source.classes.get(role['target'])
                    for partner in self.engine.source.navigate(cls, item, role):
                        self.engine.note_used(partner)
                        following.append((partner, target))
            level = following
        out: list[Any] = []
        for value, _ in level:
            out.extend(value if isinstance(value, list) else [value])
        return [v for v in out if v is not None]

    def _class_of(self, local: str) -> dict[str, Any] | None:
        if self.ap is not None and not self.pin_names:
            join = self.ap.join(local)
            if join is not None:
                return join.cls
        return self.engine.plan.in_classes.get(local)

    def _binary(self, expr: Binary) -> Any:
        op = expr.op
        if op == 'AND':
            return _truthy(self.ev(expr.left)) and _truthy(self.ev(expr.right))
        if op == 'OR':
            return _truthy(self.ev(expr.left)) or _truthy(self.ev(expr.right))
        left, right = self.ev(expr.left), self.ev(expr.right)

        if op in TOPOLOGICAL:
            if not isinstance(left, BaseGeometry) or not isinstance(right, BaseGeometry):
                return False
            return bool({
                'INSIDE': left.within, 'CONTAINS': left.contains, 'INTERSECTS': left.intersects,
                'TOUCHES': left.touches, 'OVERLAPS': left.overlaps, 'DISJOINT': left.disjoint,
                'EQUALS': left.equals,
            }[op](right))

        if op in ('==', '!='):
            if left is None or right is None:
                same = left is None and right is None
            elif isinstance(left, BaseGeometry) or isinstance(right, BaseGeometry):
                same = (isinstance(left, BaseGeometry) and isinstance(right, BaseGeometry)
                        and left.equals(right))
            elif isinstance(left, Obj) or isinstance(right, Obj):
                same = left is right
            else:
                a, b = _comparable(left, right)
                same = a == b
            return same if op == '==' else not same
        if op in ('<', '<=', '>', '>='):
            if left is None or right is None:
                return False
            a, b = _comparable(left, right)
            try:
                return {'<': a < b, '<=': a <= b, '>': a > b, '>=': a >= b}[op]
            except TypeError:
                return False

        # arithmetic
        if left is None or right is None:
            return None
        if op == '+' and (isinstance(left, str) or isinstance(right, str)):
            na, nb = functions.as_number(left), functions.as_number(right)
            if na is None or nb is None:
                return (functions.as_text(left) or '') + (functions.as_text(right) or '')
        a, b = functions.as_number(left), functions.as_number(right)
        if a is None or b is None:
            raise _Skip(f"'{op}' needs numbers")
        if op == '+':
            return a + b
        if op == '-':
            return a - b
        if op == '*':
            return a * b
        if b == 0:
            raise _Skip('division by zero')
        return a / b


# ---------------------------------------------------------------- coercion

_DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')


def coerce(value: Any, type_info: dict[str, Any]) -> tuple[Any, str | None]:
    """Fit a computed value into the type of the target attribute.

    Returns the value to write and, if it does not really fit, what is wrong
    with it. A value that is merely out of range is still written: saying so is
    the validator's job, and it says it with the object and the line.
    """
    if value is None or value == '':
        return None, None
    kind = type_info.get('kind')

    if kind in GEOMETRY_KINDS:
        if not isinstance(value, BaseGeometry):
            return None, f'a geometry is needed, but the rule yields {value!r}'
        fitted = _fit_geometry(value, kind)
        if fitted is None:
            return None, (f'{type_info.get("label")} cannot hold a '
                          f'{value.geom_type}')
        return fitted, None
    if isinstance(value, (BaseGeometry, Obj, _Pending)):
        return None, f'{type_info.get("label")} cannot hold a geometry or an object'

    if kind == 'text':
        text = functions.as_text(value)
        limit = type_info.get('max_length')
        if limit and text is not None and len(text) > limit:
            return text, f"'{text}' is longer than {limit} characters"
        return text, None
    if kind == 'numeric':
        number = functions.as_number(value)
        if number is None:
            return None, f"'{value}' is not a number"
        decimals = type_info.get('decimals') or 0
        number = round(float(number), decimals) if decimals else int(round(number))
        low, high = functions.as_number(type_info.get('min')), functions.as_number(type_info.get('max'))
        if low is not None and high is not None and not (low <= number <= high):
            return number, f'{number} is outside {type_info.get("min")} .. {type_info.get("max")}'
        return number, None
    if kind == 'enum':
        text = (functions.as_text(value) or '').lstrip('#')
        if text not in (type_info.get('values') or []):
            return text, f"'{text}' is not a value of ({', '.join(type_info.get('values') or [])})"
        return text, None
    if kind == 'boolean':
        if isinstance(value, bool):
            return value, None
        text = str(value).strip().lower()
        if text in ('true', '1', 'yes', 'ja'):
            return True, None
        if text in ('false', '0', 'no', 'nein'):
            return False, None
        return None, f"'{value}' is not true or false"
    if kind == 'date':
        text = functions.as_text(value) or ''
        if _DATE_RE.match(text):
            return text, None
        parsed = functions.parse_date(text)
        if parsed is None:
            return None, f"'{text}' is not a date (YYYY-MM-DD)"
        return parsed, None
    return functions.as_text(value), None


def _fit_geometry(geom: BaseGeometry, kind: str) -> BaseGeometry | None:
    single = {
        'coord': Point, 'polyline': LineString, 'surface': Polygon, 'area': Polygon,
    }
    multi = {
        'multicoord': (Point, MultiPoint), 'multipolyline': (LineString, MultiLineString),
        'multisurface': (Polygon, MultiPolygon), 'multiarea': (Polygon, MultiPolygon),
    }
    if kind in single:
        wanted = single[kind]
        if isinstance(geom, wanted):
            return geom
        parts = list(getattr(geom, 'geoms', []))
        if len(parts) == 1 and isinstance(parts[0], wanted):
            return parts[0]
        return None
    part_type, collection = multi[kind]
    if isinstance(geom, collection):
        return geom
    if isinstance(geom, part_type):
        return collection([geom])
    return None


# ------------------------------------------------------------------ engine


class Engine:
    def __init__(self, plan: Plan, source: Store, target: Store) -> None:
        if not plan.ok:
            raise TransformationError('The mapping has errors; it is not executed')
        self.plan = plan
        self.source = source
        self.target = target
        self.problems = _Problems()
        self.areas: dict[tuple[str, str], list[Polygon]] = {}
        self._extents: dict[str, list[Obj]] = {}
        self._created: list[_Created] = []
        self._trace: dict[tuple[int, str], list[_Created]] = {}
        self._action_stats: list[dict[str, Any]] = []
        self._links: list[dict[str, Any]] = []
        self._used_sources: set[int] = set()
        self._navigated: set[str] = set()
        self._run_counter = 0

    def note_used(self, obj: Obj) -> None:
        self._used_sources.add(id(obj))
        self._navigated.add(obj.cls)

    # ------------------------------------------------------------ extents

    def extent(self, pin: str) -> list[Obj]:
        """The objects of an input pin: its class, narrowed by its WHERE."""
        if pin in self._extents:
            return self._extents[pin]
        cls = self.plan.in_classes[pin]
        objects = self.source.objects(cls['qname'])
        where = next((p.where for p in self.plan.mapping.inputs if p.name == pin), None)
        if where is not None:
            kept = []
            for obj in objects:
                ctx = _Run(self, None, {pin: obj}, pin_names=True)
                ctx.where = (None, f'WHERE of {pin}')
                try:
                    if _truthy(ctx.ev(where)):
                        kept.append(obj)
                except _Skip as exc:
                    self.problems.add(None, f'WHERE of {pin}', 'where', str(exc), obj.label)
            objects = kept
        self._extents[pin] = objects
        return objects

    # -------------------------------------------------------------- joins

    def _partners(self, join: Join, anchor: Join, anchor_obj: Obj,
                  cache: dict[str, Any]) -> list[Obj]:
        if join.kind == 'role':
            assert join.role is not None
            allowed = cache.setdefault('ids', {id(o) for o in self.extent(join.pin)})
            return [o for o in self.source.navigate(anchor.cls, anchor_obj, join.role)
                    if id(o) in allowed]

        va = join.virtual
        assert va is not None
        where = va.where
        candidates = self.extent(join.pin)
        # p->a == q->b is the usual key/foreign-key case; index it instead of
        # comparing every pair.
        if (isinstance(where, Binary) and where.op == '==' and isinstance(where.left, Path)
                and isinstance(where.right, Path)
                and {where.left.parts[0], where.right.parts[0]} == {anchor.pin, join.pin}):
            mine, theirs = ((where.left, where.right) if where.left.parts[0] == anchor.pin
                            else (where.right, where.left))
            if 'index' not in cache:
                index: dict[Any, list[Obj]] = {}
                for obj in candidates:
                    key = _Run(self, None, {join.pin: obj}, pin_names=True).ev(theirs)
                    if key is not None:
                        index.setdefault(map_key(key), []).append(obj)
                cache['index'] = index
            key = _Run(self, None, {anchor.pin: anchor_obj}, pin_names=True).ev(mine)
            return list(cache['index'].get(map_key(key), [])) if key is not None else []

        cache['pairs'] = cache.get('pairs', 0) + len(candidates)
        if cache['pairs'] > MAX_JOIN_PAIRS:
            raise TransformationError(
                f'The virtual association {va.name} compares more than {MAX_JOIN_PAIRS:,} pairs '
                'of objects. Join on equal attribute values (a->x == b->y), or narrow the pins '
                'with WHERE'
            )
        found = []
        for obj in candidates:
            ctx = _Run(self, None, {anchor.pin: anchor_obj, join.pin: obj}, pin_names=True)
            try:
                if _truthy(ctx.ev(where)):
                    found.append(obj)
            except _Skip:
                continue
        return found

    def _runs(self, ap: ActionPlan) -> tuple[list[dict[str, Obj | None]], int]:
        driving = ap.joins[0]
        runs: list[dict[str, Obj | None]] = [{driving.local: o} for o in self.extent(driving.pin)]
        dropped = 0
        for join in ap.joins[1:]:
            if join.kind == 'set':
                continue
            anchor = ap.join(join.anchor or '')
            assert anchor is not None
            cache: dict[str, Any] = {}
            expanded: list[dict[str, Obj | None]] = []
            for run in runs:
                anchor_obj = run.get(anchor.local)
                partners = self._partners(join, anchor, anchor_obj, cache) if anchor_obj else []
                if partners:
                    expanded.extend({**run, join.local: p} for p in partners)
                elif join.optional:
                    expanded.append({**run, join.local: None})
                else:
                    dropped += 1
            runs = expanded
        return runs, dropped

    # ------------------------------------------------------------ actions

    def _execute(self, ap: ActionPlan) -> None:
        action = ap.action
        runs, dropped = self._runs(ap)
        made: dict[str, int] = {}
        sets = {j.local for j in ap.joins if j.kind == 'set'}

        for inputs in runs:
            self._run_counter += 1
            ctx = _Run(self, ap, inputs)
            ctx.sets = sets
            ctx.outs = {o.local: _Pending(o.local, o.cls, o.pin) for o in ap.outputs}
            origin = inputs.get(ap.joins[0].local)
            label = origin.label if origin else None

            for assignment in action.assignments:
                target = '->'.join(assignment.target)
                ctx.where = (action.name, target)
                ctx.wanted = None
                pending = ctx.outs.get(assignment.target[0])
                attribute = role = None
                if pending is not None and len(assignment.target) == 2:
                    attribute = ModelIndex.attribute(pending.cls, assignment.target[1])
                    role = ModelIndex.role(pending.cls, assignment.target[1])
                    ctx.wanted = attribute['type'] if attribute else None
                try:
                    value = ctx.ev(assignment.expr)
                except _Skip as exc:
                    self.problems.add(action.name, target, 'rule', str(exc), label)
                    value = None
                if pending is None:
                    ctx.vars[assignment.target[0]] = value
                elif role is not None:
                    pending.refs[role['name']] = value
                elif attribute is not None:
                    pending.values[attribute['name']] = value

            sources = [o for o in inputs.values() if o is not None]
            for pending in ctx.outs.values():
                for values in self._explode(pending, action.name, label):
                    created = _Created(pending.cls, pending.pin, action.name, self._run_counter,
                                       origin, sources, values, pending.refs)
                    pending.created.append(created)
                    self._created.append(created)
                    made[pending.cls['name']] = made.get(pending.cls['name'], 0) + 1
                    if origin is not None:
                        self._trace.setdefault((id(origin), pending.cls['qname']), []).append(created)
            self._used_sources.update(id(o) for o in sources)

        self._action_stats.append({
            'name': action.name,
            'driving': ap.joins[0].cls['name'],
            'inputs': [{'pin': j.local, 'cls': j.cls['name'], 'kind': j.kind,
                        'via': (j.role or {}).get('name') or (j.virtual.name if j.virtual else None)}
                       for j in ap.joins],
            'runs': len(runs),
            'dropped': dropped,
            'created': made,
        })

    def _explode(self, pending: _Pending, action: str, label: str | None) -> list[dict[str, Any]]:
        """One set of values per object to create — several if a rule yielded a list."""
        lists = {k: v for k, v in pending.values.items() if isinstance(v, list)}
        if not lists:
            return [dict(pending.values)]
        count = min(len(v) for v in lists.values())
        if len({len(v) for v in lists.values()}) > 1:
            self.problems.add(action, pending.local, 'explode',
                              'The list-valued rules yield different numbers of values; '
                              'the shortest list decides', label)
        return [{k: (v[i] if k in lists else v) for k, v in pending.values.items()}
                for i in range(count)]

    # -------------------------------------------------------------- write

    def _assign_tids(self) -> None:
        taken: set[str] = set()
        for created in self._created:
            base = created.origin.label if created.origin is not None else created.pin
            candidate = base
            if candidate in taken:
                candidate = f'{base}.{created.pin}'
            serial = 1
            while candidate in taken:
                serial += 1
                candidate = f'{base}.{created.pin}.{serial}'
            taken.add(candidate)
            created.tid = candidate

    def _write_objects(self) -> None:
        for created in self._created:
            values: dict[str, Any] = {}
            writable = self.target.writable_attributes(created.cls['qname'])
            for attribute in created.cls['attributes']:
                name = attribute['name']
                if name not in created.values:
                    continue
                value, problem = coerce(created.values[name], attribute['type'])
                target = f'{created.pin}->{name}'
                label = created.origin.label if created.origin else None
                if problem:
                    self.problems.add(created.action, target, 'value', problem, label)
                if name not in writable:
                    self.problems.add(created.action, target, 'store',
                                      'The working store has no column for this attribute', label)
                    continue
                values[name] = value
            created.values = values
            created.t_id = self.target.insert(created.cls['qname'], created.tid, values)

    def _resolve(self, value: Any, role: dict[str, Any]) -> _Created | None:
        if isinstance(value, _Pending):
            return value.created[0] if value.created else None
        if isinstance(value, Obj):
            made = self._trace.get((id(value), role['target']), [])
            return made[0] if made else None
        return None

    def _write_links(self) -> None:
        done: set[tuple[str, frozenset[tuple[str, int]]]] = set()
        counts: dict[tuple[str, str, str, str], int] = {}

        def connect(created: _Created, role: dict[str, Any], other: _Created, how: str) -> None:
            key = (role['association'],
                   frozenset({(created.cls['qname'], created.t_id), (other.cls['qname'], other.t_id)}))
            if key in done:
                return
            if self.target.connect(created.cls, created.t_id, role, other.t_id):
                done.add(key)
                stat = (role['association'], created.cls['name'], role['name'], how)
                counts[stat] = counts.get(stat, 0) + 1
            else:
                self.problems.add(created.action, f'{created.pin}->{role["name"]}', 'store',
                                  'The working store cannot hold this association')

        by_run: dict[int, list[_Created]] = {}
        for created in self._created:
            by_run.setdefault(created.run, []).append(created)

        # 1. What the rules say.
        for created in self._created:
            for role in created.cls['roles']:
                if role['name'] not in created.refs:
                    continue
                other = self._resolve(created.refs[role['name']], role)
                if other is None:
                    if created.refs[role['name']] is not None:
                        self.problems.add(
                            created.action, f'{created.pin}->{role["name"]}', 'reference',
                            f'No {role["target"].rsplit(".", 1)[-1]} was created from the referenced '
                            'source object',
                            created.origin.label if created.origin else None)
                    continue
                connect(created, role, other, 'rule')

        # 2. Objects created together belong together (Staub 2009, fig. 5.10 a/c).
        explicit = {(c.cls['qname'], n) for c in self._created for n in c.refs}
        for created in self._created:
            for role in created.cls['roles']:
                if (created.cls['qname'], role['name']) in explicit:
                    continue
                if (role['target'], role['via']) in explicit:
                    continue
                siblings = [o for o in by_run[created.run]
                            if o is not created and o.cls['qname'] == role['target']]
                for other in siblings:
                    connect(created, role, other, 'same action')

        # 3. An association of the source model that corresponds to exactly one
        #    association of the target model is carried over.
        producers: dict[str, set[str]] = {}
        for created in self._created:
            if created.origin is not None:
                producers.setdefault(created.cls['qname'], set()).add(created.origin.cls)
        for created in self._created:
            if created.origin is None:
                continue
            source_cls = self.plan.source.classes.get(created.origin.cls)
            if source_cls is None:
                continue
            for role in created.cls['roles']:
                if (created.cls['qname'], role['name']) in explicit \
                        or (role['target'], role['via']) in explicit:
                    continue
                candidates = [r for r in source_cls['roles']
                              if r['target'] in producers.get(role['target'], set())]
                same_target = [r for r in created.cls['roles'] if r['target'] == role['target']]
                if len(candidates) != 1 or len(same_target) != 1:
                    continue
                source_role = candidates[0]
                for partner in self.source.navigate(source_cls, created.origin, source_role):
                    for other in self._trace.get((id(partner), role['target']), []):
                        connect(created, role, other,
                                f'source association {source_role["association"].rsplit(".", 1)[-1]}')

        self._links = [
            {'association': assoc.rsplit('.', 1)[-1], 'cls': cls, 'role': role, 'how': how, 'count': n}
            for (assoc, cls, role, how), n in counts.items()
        ]

    # ---------------------------------------------------------------- run

    def run(self) -> dict[str, Any]:
        for ap in self.plan.actions:
            if not ap.joins or not ap.outputs:
                continue
            self._execute(ap)
        self._assign_tids()
        self._write_objects()
        self._write_links()
        self.target.commit()
        return self._report()

    def _report(self) -> dict[str, Any]:
        plan = self.plan
        source_rows = []
        read = {j.cls['qname'] for ap in plan.actions for j in ap.joins} | self._navigated
        unused_total = 0
        for cls in plan.source.description['classes']:
            if cls['kind'] != 'class' or not self.source.has_class(cls['qname']):
                continue
            if cls['qname'] in read:
                # exactly this class: objects of a subclass get a row of their own
                objects = [o for o in self.source.objects(cls['qname']) if o.cls == cls['qname']]
                used = sum(1 for o in objects if id(o) in self._used_sources)
                # A set pin (boundary lines) contributes as a whole.
                if any(j.kind == 'set' and j.cls['qname'] == cls['qname']
                       for ap in plan.actions for j in ap.joins):
                    used = len(objects)
                count = len(objects)
            else:
                count, used = self.source.count(cls['qname']), 0
            unused_total += count - used
            source_rows.append({'cls': cls['qname'], 'name': cls['name'], 'objects': count,
                                'used': used, 'read': cls['qname'] in read})

        target_rows = []
        by_class: dict[str, list[_Created]] = {}
        for created in self._created:
            by_class.setdefault(created.cls['qname'], []).append(created)
        for cls in plan.target.description['classes']:
            if cls['kind'] != 'class':
                continue
            objects = by_class.get(cls['qname'], [])
            attributes = [{
                'name': a['name'], 'mandatory': a['mandatory'],
                'filled': sum(1 for o in objects if o.values.get(a['name']) is not None),
            } for a in cls['attributes']]
            target_rows.append({'cls': cls['qname'], 'name': cls['name'], 'objects': len(objects),
                                'attributes': attributes})

        lineage = [{
            'cls': c.cls['name'], 'tid': c.tid, 'action': c.action,
            'sources': [{'cls': s.cls.rsplit('.', 1)[-1], 'tid': s.label} for s in c.sources],
        } for c in self._created[:MAX_LINEAGE]]

        return {
            'actions': self._action_stats,
            'source': source_rows,
            'target': target_rows,
            'links': self._links,
            'problems': self.problems.as_list(),
            'lineage': lineage,
            'lineage_truncated': len(self._created) > MAX_LINEAGE,
            'totals': {
                'source_objects': sum(r['objects'] for r in source_rows),
                'source_objects_unused': unused_total,
                'target_objects': len(self._created),
                'problem_kinds': len(self.problems.as_list()),
            },
        }


def execute(plan: Plan, source: Store, target: Store) -> dict[str, Any]:
    return Engine(plan, source, target).run()
