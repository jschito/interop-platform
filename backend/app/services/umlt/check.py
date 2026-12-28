"""A mapping against its two models — before any data is touched.

The models are known, so most mistakes in a mapping can be found by reading it:
a pin that names no class, a boundary line assigned to a surface, a mandatory
target attribute nobody fills. This module resolves every name in a mapping,
infers the type of every expression, and returns

  * diagnostics — errors (the mapping cannot run), warnings (it runs, but the
    result will probably not validate) and notes;
  * a plan — the resolved form the engine executes;
  * the coverage — which target attributes are filled and which source
    attributes are never read.

The coverage is the part with a lesson in it. A semantic transformation is in
general neither complete nor reversible (Staub 2009), and the two lists are that
sentence made concrete: what the target asks for that the source cannot give,
and what the source knows that the target has no place for.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.services.umlt import functions
from app.services.umlt.model import GEOMETRY_KINDS, ModelIndex
from app.services.umlt.syntax import (
    Action,
    Binary,
    Call,
    EnumConst,
    Expr,
    Mapping,
    Num,
    Path,
    Str,
    Unary,
    Undefined,
    VirtualAssociation,
    TOPOLOGICAL,
    map_key,
)

ERROR, WARNING, INFO = 'error', 'warning', 'info'

_FAMILY = {
    'coord': 'point', 'multicoord': 'point',
    'polyline': 'line', 'multipolyline': 'line',
    'surface': 'surface', 'multisurface': 'surface', 'area': 'surface', 'multiarea': 'surface',
}
_UNSUPPORTED_TARGET = {'structure', 'bag', 'reference', 'blackbox', 'unknown'}


@dataclass
class Diagnostic:
    severity: str
    code: str
    message: str
    action: str | None = None
    target: str | None = None
    line: int = 0

    def as_dict(self) -> dict[str, Any]:
        return {'severity': self.severity, 'code': self.code, 'message': self.message,
                'action': self.action, 'target': self.target, 'line': self.line}


@dataclass
class Join:
    """How one input pin of an action gets its object(s) for a run."""

    local: str
    pin: str
    cls: dict[str, Any]
    # driving: the run iterates over this pin's objects.
    # role / virtual: reached from `anchor` through an association.
    # set: not connected — usable only as a whole extent (areabuilder).
    kind: str
    anchor: str | None = None
    role: dict[str, Any] | None = None
    virtual: VirtualAssociation | None = None
    optional: bool = True


@dataclass
class OutBinding:
    local: str
    pin: str
    cls: dict[str, Any]


@dataclass
class ActionPlan:
    action: Action
    joins: list[Join] = field(default_factory=list)
    outputs: list[OutBinding] = field(default_factory=list)
    maps: dict[str, dict[str, str]] = field(default_factory=dict)
    variables: set[str] = field(default_factory=set)

    def join(self, local: str) -> Join | None:
        return next((j for j in self.joins if j.local == local), None)

    def output(self, local: str) -> OutBinding | None:
        return next((o for o in self.outputs if o.local == local), None)


@dataclass
class Plan:
    mapping: Mapping
    source: ModelIndex
    target: ModelIndex
    in_classes: dict[str, dict[str, Any]] = field(default_factory=dict)
    out_classes: dict[str, dict[str, Any]] = field(default_factory=dict)
    actions: list[ActionPlan] = field(default_factory=list)
    # (line pin, line attribute) -> the path of the label point, in
    # transformation-pin names; from `WHERE p->g INSIDE AreaBuilder(l->g)`.
    label_points: dict[tuple[str, str], Path] = field(default_factory=dict)
    diagnostics: list[Diagnostic] = field(default_factory=list)
    coverage: dict[str, Any] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not any(d.severity == ERROR for d in self.diagnostics)


def _kind(type_info: dict[str, Any] | None) -> str:
    return (type_info or {}).get('kind', 'unknown')


def is_label_association(va: VirtualAssociation) -> tuple[Path, Path] | None:
    """`point INSIDE AreaBuilder(lines)` — returns (point path, line path).

    This virtual association does not pair objects: it relates a label point to
    the surface that all boundary lines of the other pin enclose together.
    """
    where = va.where
    if not isinstance(where, Binary) or where.op not in ('INSIDE', 'CONTAINS'):
        return None
    point, built = (where.left, where.right) if where.op == 'INSIDE' else (where.right, where.left)
    if (isinstance(built, Call) and (fn := functions.lookup(built.name)) is not None
            and fn.name == 'Topo.areabuilder' and built.args
            and isinstance(built.args[0], Path) and len(built.args[0].parts) == 2
            and isinstance(point, Path) and len(point.parts) == 2):
        return point, built.args[0]
    return None


class _Analyzer:
    def __init__(self, mapping: Mapping, source: dict[str, Any], target: dict[str, Any]) -> None:
        self.plan = Plan(mapping, ModelIndex(source), ModelIndex(target))
        self.mapping = mapping
        self.used: set[tuple[str, str]] = set()        # (source class, attribute or role)
        self.assigned: dict[str, set[str]] = {}         # target class -> attribute/role names
        self.producers: dict[str, set[str]] = {}        # target class -> source classes it is made from
        self._action: str | None = None
        self._target: str | None = None
        self._collecting = False

    # ------------------------------------------------------------ report

    def add(self, severity: str, code: str, message: str, line: int = 0) -> None:
        self.plan.diagnostics.append(
            Diagnostic(severity, code, message, self._action, self._target, line)
        )

    # --------------------------------------------------------------- run

    def run(self) -> Plan:
        self._pins()
        self._virtual_associations()
        for action in self.mapping.ordered_actions():
            self._action, self._target = action.name, None
            self._analyze_action(action)
        self._action = self._target = None
        self._global_checks()
        self._coverage()
        return self.plan

    # -------------------------------------------------------------- pins

    def _pins(self) -> None:
        plan, mapping = self.plan, self.mapping
        for wanted, index in ((plan.source.name, plan.source), (plan.target.name, plan.target)):
            if mapping.imports and wanted not in mapping.imports:
                self.add(WARNING, 'imports',
                         f'The mapping model does not import {wanted} — add it to IMPORTS')
        seen: set[str] = set()
        for pin in mapping.inputs:
            self._unique(pin.name, seen, pin.line)
            cls = self._resolve_class(pin.cls, plan.source, plan.target, 'IN', pin.name, pin.line)
            if cls is not None:
                plan.in_classes[pin.name] = cls
                if pin.where is not None:
                    kind = self._infer(pin.where, {pin.name: ('in', cls)})
                    if _kind(kind) not in ('boolean', 'any', 'unknown'):
                        self.add(WARNING, 'where',
                                 f'The selection of {pin.name} is not a yes/no condition', pin.line)
        for pin in mapping.outputs:
            self._unique(pin.name, seen, pin.line)
            cls = self._resolve_class(pin.cls, plan.target, plan.source, 'OUT', pin.name, pin.line)
            if cls is not None:
                plan.out_classes[pin.name] = cls
        if not mapping.inputs:
            self.add(ERROR, 'no-input', 'The transformation has no input pin (IN …)')
        if not mapping.outputs:
            self.add(ERROR, 'no-output', 'The transformation has no output pin (OUT …)')

    def _unique(self, name: str, seen: set[str], line: int) -> None:
        if name in seen:
            self.add(ERROR, 'duplicate-pin', f'The pin name {name} is used twice', line)
        seen.add(name)

    def _resolve_class(self, ref: str | None, own: ModelIndex, other: ModelIndex,
                       keyword: str, pin: str, line: int) -> dict[str, Any] | None:
        side = 'source' if keyword == 'IN' else 'target'
        if not ref:
            self.add(ERROR, 'pin-class', f'{keyword} {pin} names no class', line)
            return None
        cls = own.find_class(ref)
        if cls is None:
            if other.find_class(ref) is not None:
                wrong = 'target' if keyword == 'IN' else 'source'
                self.add(ERROR, 'pin-side',
                         f'{keyword} {pin}: {ref} is a class of the {wrong} model — '
                         f'an {keyword} pin takes a class of the {side} model {own.name}', line)
            else:
                self.add(ERROR, 'pin-class',
                         f'{keyword} {pin}: the {side} model {own.name} has no class {ref}', line)
            return None
        if cls['kind'] != 'class':
            if keyword == 'IN':
                # The elements of a BAG of this structure: one run per element when
                # the pin is reached from the owner's pin (see _join_for).
                return cls
            self.add(ERROR, 'pin-class', f'{keyword} {pin}: {ref} is a STRUCTURE, not a class', line)
            return None
        if cls['unsupported'] and keyword == 'OUT':
            # Reading a class hierarchy is supported; writing into one is not.
            self.add(ERROR, 'class-unsupported',
                     f'{keyword} {pin}: the class {cls["name"]} {" and ".join(cls["unsupported"])} — '
                     'as a target class, class inheritance is not supported by this implementation',
                     line)
            return None
        return cls

    def _virtual_associations(self) -> None:
        plan = self.plan
        for va in self.mapping.virtual_associations:
            self._target = f'VIRTUAL ASSOCIATION {va.name}'.strip()
            scope: dict[str, tuple[str, Any]] = {}
            for role in va.roles:
                cls = plan.in_classes.get(role.pin)
                if cls is None:
                    if role.pin in plan.out_classes:
                        self.add(ERROR, 'virtual-pin',
                                 f'{role.pin} is an output pin — a virtual association '
                                 'connects two INPUT pins', va.line)
                    elif not any(p.name == role.pin for p in self.mapping.inputs):
                        self.add(ERROR, 'virtual-pin',
                                 f'The virtual association refers to an unknown pin {role.pin}',
                                 va.line)
                    continue
                scope[role.pin] = ('in', cls)
            if len(scope) < 2:
                continue
            label = is_label_association(va)
            if label is not None:
                point, lines = label
                # The line path is meant as an extent; only the point is a value.
                self._infer(point, scope)
                self._extent(lines, scope, 'line')
                plan.label_points[(lines.parts[0], lines.parts[1])] = point
                continue
            kind = self._infer(va.where, scope)
            if _kind(kind) not in ('boolean', 'any', 'unknown'):
                self.add(WARNING, 'where', 'The join condition is not a yes/no condition', va.line)
        self._target = None

    # ------------------------------------------------------------ actions

    def _analyze_action(self, action: Action) -> None:
        plan, mapping = self.plan, self.mapping
        ap = ActionPlan(action)
        scope: dict[str, tuple[str, Any]] = {}

        if not action.inputs:
            self.add(ERROR, 'action-input',
                     f'The action {action.name} has no input pin — it needs one to know '
                     'for which objects it runs', action.line)
        if not action.outputs:
            self.add(ERROR, 'action-output', f'The action {action.name} has no output pin',
                     action.line)

        for pin in action.inputs:
            bound = mapping.binding(action, pin.name)
            cls = plan.in_classes.get(bound or '')
            if cls is None:
                if bound in plan.out_classes:
                    self.add(ERROR, 'action-pin',
                             f'IN {pin.name} is wired to the output pin {bound}', action.line)
                elif not any(p.name == bound for p in mapping.inputs):
                    self.add(ERROR, 'action-pin',
                             f'IN {pin.name} is not connected to an input pin of the '
                             'transformation (DATAFLOW)', action.line)
                continue
            ap.joins.append(self._join_for(ap, pin.name, bound or pin.name, cls))
            scope[pin.name] = ('set' if ap.joins[-1].kind == 'set' else 'in', cls)

        for pin in action.outputs:
            bound = mapping.binding(action, pin.name)
            cls = plan.out_classes.get(bound or '')
            if cls is None:
                if bound in plan.in_classes:
                    self.add(ERROR, 'action-pin',
                             f'OUT {pin.name} is wired to the input pin {bound}', action.line)
                elif not any(p.name == bound for p in mapping.outputs):
                    self.add(ERROR, 'action-pin',
                             f'OUT {pin.name} is not connected to an output pin of the '
                             'transformation (DATAFLOW)', action.line)
                continue
            ap.outputs.append(OutBinding(pin.name, bound or pin.name, cls))
            scope[pin.name] = ('out', cls)
            self.assigned.setdefault(cls['qname'], set())
            driving = next((j for j in ap.joins if j.kind == 'driving'), None)
            if driving is not None:
                self.producers.setdefault(cls['qname'], set()).add(driving.cls['qname'])

        for vmap in (*mapping.maps, *action.maps):
            ap.maps[vmap.name] = vmap.lookup()
            keys = [map_key(k) for k, _ in vmap.entries]
            doubled = sorted({k for k in keys if keys.count(k) > 1})
            if doubled:
                self.add(WARNING, 'map-duplicate',
                         f'Value map {vmap.name} lists {", ".join(doubled)} more than once', vmap.line)
        for name, _ in action.variables:
            ap.variables.add(name)
            scope[name] = ('var', None)

        seen_targets: set[str] = set()
        for assignment in action.assignments:
            self._target = '->'.join(assignment.target)
            self._assignment(ap, assignment, scope, seen_targets)
        self._target = None
        plan.actions.append(ap)

    def _join_for(self, ap: ActionPlan, local: str, pin: str, cls: dict[str, Any]) -> Join:
        if not ap.joins:
            return Join(local, pin, cls, 'driving')
        connected = [j for j in ap.joins if j.kind != 'set']

        for va in self.mapping.virtual_associations:
            pins = [r.pin for r in va.roles]
            if pin not in pins:
                continue
            if is_label_association(va) is not None:
                continue
            other = pins[0] if pins[1] == pin else pins[1]
            anchor = next((j for j in connected if j.pin == other), None)
            if anchor is not None:
                role = next(r for r in va.roles if r.pin == pin)
                # {1} or {1..*} on a role is an equijoin: runs without a partner
                # are dropped. Anything else keeps them (leftjoin).
                optional = not (role.cardinality or '').startswith(('{1}', '{1..'))
                return Join(local, pin, cls, 'virtual', anchor.local, virtual=va, optional=optional)

        for anchor in connected:
            # A BAG (or a single structure) of the anchor: each element is a partner.
            bags = [a for a in anchor.cls['attributes']
                    if _kind(a['type']) in ('bag', 'structure') and a['type'].get('struct') == cls['qname']]
            if bags:
                attr = bags[0]
                self.used.add((anchor.cls['qname'], attr['name']))
                pseudo = {'name': attr['name'], 'qname': attr['qname'], 'association': attr['qname'],
                          'target': cls['qname'], 'via': '', 'attribute': attr['name'],
                          'min': 1 if attr['mandatory'] else 0,
                          'max': None if _kind(attr['type']) == 'bag' else 1,
                          'association_has_attributes': False}
                return Join(local, pin, cls, 'role', anchor.local, role=pseudo)
            family = {cls['qname'], *cls.get('subclasses', [])}
            sup = cls.get('extends')
            while sup:
                family.add(sup)
                sup = (self.plan.source.classes.get(sup) or {}).get('extends')
            roles = [r for r in anchor.cls['roles'] if r['target'] in family]
            if not roles:
                continue
            if len(roles) > 1:
                self.add(WARNING, 'join-ambiguous',
                         f'{anchor.cls["name"]} reaches {cls["name"]} through several roles '
                         f'({", ".join(r["name"] for r in roles)}); {roles[0]["name"]} is used',
                         ap.action.line)
            self.used.add((anchor.cls['qname'], roles[0]['name']))
            return Join(local, pin, cls, 'role', anchor.local, role=roles[0])

        return Join(local, pin, cls, 'set')

    # -------------------------------------------------------- assignments

    def _assignment(self, ap: ActionPlan, assignment: Any, scope: dict[str, tuple[str, Any]],
                    seen: set[str]) -> None:
        target = assignment.target
        line = assignment.line
        head = target[0]

        if len(target) == 1:
            if head in ap.variables:
                self._infer(assignment.expr, scope, ap)
                return
            self.add(ERROR, 'target',
                     f'{head} := … needs an attribute: write {head}->Attribute := …', line)
            self._infer(assignment.expr, scope, ap)
            return

        out = ap.output(head)
        if out is None:
            what = 'an input pin' if ap.join(head) else 'not an output pin of this action'
            self.add(ERROR, 'target', f'{head} is {what} — only output pins can be assigned', line)
            self._infer(assignment.expr, scope, ap)
            return
        if len(target) > 2:
            self.add(ERROR, 'target',
                     'Attributes of structures (a->b->c) cannot be assigned by this implementation',
                     line)
            self._infer(assignment.expr, scope, ap)
            return

        name = target[1]
        key = '->'.join(target)
        if key in seen:
            self.add(WARNING, 'target-twice', f'{key} is assigned more than once; the last rule wins',
                     line)
        seen.add(key)

        cls = out.cls
        attribute = ModelIndex.attribute(cls, name)
        role = ModelIndex.role(cls, name)
        if attribute is None and role is None:
            known = [a['name'] for a in cls['attributes']] + [r['name'] for r in cls['roles']]
            self.add(ERROR, 'target-attribute',
                     f'{cls["name"]} has no attribute or role {name} (it has: {", ".join(known)})',
                     line)
            self._infer(assignment.expr, scope, ap)
            return
        self.assigned.setdefault(cls['qname'], set()).add(name)

        if role is not None:
            self._role_assignment(ap, role, assignment.expr, scope, line)
            return

        assert attribute is not None
        wanted = attribute['type']
        if _kind(wanted) in _UNSUPPORTED_TARGET:
            self.add(ERROR, 'target-type',
                     f'{name} is of type {wanted.get("label")}, which this implementation cannot write',
                     line)
            self._infer(assignment.expr, scope, ap)
            return
        got = self._infer(assignment.expr, scope, ap, wanted)
        self._compatible(name, wanted, got, line)

    def _role_assignment(self, ap: ActionPlan, role: dict[str, Any], expr: Expr,
                         scope: dict[str, tuple[str, Any]], line: int) -> None:
        got = self._infer(expr, scope, ap)
        if _kind(got) != 'object':
            self.add(ERROR, 'role-value',
                     f'{role["name"]} is a role: assign an object — an output pin of this action, '
                     'or the source object the target object was made from '
                     f'(e.g. {role["name"]} := inputPin->role)', line)
            return
        cls = got.get('cls') or {}
        if got.get('side') == 'out':
            if cls.get('qname') != role['target']:
                self.add(ERROR, 'role-class',
                         f'{role["name"]} refers to {role["target"].rsplit(".", 1)[-1]}, '
                         f'not to {cls.get("name")}', line)
            return
        # A source object stands for "the target object made from it". Whether
        # some action makes one is only known once all actions are read.
        self._pending_refs.append((self._action, self._target, role, cls, line))

    _pending_refs: list[tuple[Any, Any, dict[str, Any], dict[str, Any], int]]

    def _compatible(self, name: str, wanted: dict[str, Any], got: dict[str, Any], line: int) -> None:
        want, have = _kind(wanted), _kind(got)
        if have in ('any', 'unknown', 'undefined'):
            return
        if have == 'object':
            self.add(ERROR, 'type', f'{name} is an attribute, but the rule yields an object', line)
            return
        if have == 'bag':
            if want in GEOMETRY_KINDS:
                self.add(ERROR, 'type', f'{name} is a geometry, but the rule yields a list of texts', line)
            else:
                self.add(INFO, 'explode',
                         f'{name}: the rule yields several values, so one target object is created per value',
                         line)
            return

        if want in GEOMETRY_KINDS or have in GEOMETRY_KINDS:
            fw, fh = _FAMILY.get(want), _FAMILY.get(have)
            if fw == fh:
                if want in ('area', 'multiarea') and have not in ('area', 'multiarea'):
                    self.add(INFO, 'area',
                             f'{name} is an AREA: the surfaces must not overlap. The rule cannot '
                             'guarantee that — the validation of the result will tell', line)
                return
            hints = {
                ('surface', 'line'): 'boundary lines become a surface with Topo.areabuilder(linePin->attr)',
                ('point', 'surface'): 'a point inside a surface is Geometry.centroid(…)',
                ('point', 'line'): 'a point on a line is Geometry.centroid(…)',
                ('line', 'surface'): 'the boundary of a surface is Geometry.boundary(…)',
            }
            hint = hints.get((fw or '', fh or ''))
            self.add(ERROR, 'type',
                     f'{name} is {wanted.get("label")}, but the rule yields {got.get("label") or have}'
                     + (f' — {hint}' if hint else ''), line)
            return

        if want == 'enum':
            allowed = list(wanted.get('values') or [])
            if got.get('map_values') is not None:
                bad = sorted({v for v in got['map_values'] if v not in allowed})
                if bad:
                    self.add(WARNING, 'enum-map',
                             f'{name} only allows ({", ".join(allowed)}), but the value map yields '
                             f'{", ".join(bad)}', line)
                return
            if got.get('constant') is not None:
                if str(got['constant']).lstrip('#') not in allowed:
                    self.add(WARNING, 'enum-value',
                             f'{name} only allows ({", ".join(allowed)}), not {got["constant"]}', line)
                return
            if have == 'enum':
                missing = [v for v in got.get('values') or [] if v not in allowed]
                if missing:
                    self.add(WARNING, 'enum-values',
                             f'{name} only allows ({", ".join(allowed)}); the source also has '
                             f'{", ".join(missing)} — translate with a value map', line)
                return
            self.add(WARNING, 'enum-text',
                     f'{name} is an enumeration ({", ".join(allowed)}); the rule yields free '
                     f'{have} — translate with a value map, or the result may not validate', line)
            return
        if want == 'numeric' and have in ('text', 'enum'):
            self.add(WARNING, 'type',
                     f'{name} is numeric but the rule yields {have}; values that are not numbers '
                     'become undefined', line)
        elif want == 'date' and have != 'date':
            self.add(WARNING, 'type',
                     f'{name} is a date (XMLDate) but the rule yields {have} — '
                     'convert with Date.toXmlDate(text, "YYYYMMDD")', line)
        elif want == 'boolean' and have not in ('boolean',):
            self.add(WARNING, 'type', f'{name} is BOOLEAN but the rule yields {have}', line)
        elif want == 'text' and have == 'text':
            limit, length = wanted.get('max_length'), got.get('max_length')
            if limit and length and length > limit:
                self.add(WARNING, 'length',
                         f'{name} holds {limit} characters, the source up to {length} — '
                         'longer values will fail the validation', line)
        elif want == 'numeric' and have == 'numeric':
            ws, hs = wanted.get('unit'), got.get('unit')
            if ws and hs and ws.lower() != hs.lower() and not got.get('converted'):
                factor = functions.unit_factor(hs, ws)
                self.add(WARNING, 'unit',
                         f'{name} is in [{ws}], the source value in [{hs}]'
                         + (' — use convertUnit(…)' if factor is not None else ''), line)

    # --------------------------------------------------------- inference

    def _extent(self, path: Path, scope: dict[str, tuple[str, Any]], family: str | None) -> None:
        """Resolve a path that stands for all objects of a pin (function argument)."""
        entry = scope.get(path.parts[0])
        if entry is None or entry[0] not in ('in', 'set'):
            self.add(ERROR, 'path', f'{path.parts[0]} is not an input pin', path.line)
            return
        cls = entry[1]
        if len(path.parts) != 2:
            self.add(ERROR, 'path', 'Expected pin->attribute', path.line)
            return
        attribute = ModelIndex.attribute(cls, path.parts[1])
        if attribute is None:
            self.add(ERROR, 'path', f'{cls["name"]} has no attribute {path.parts[1]}', path.line)
            return
        self.used.add((cls['qname'], attribute['name']))
        if family and _FAMILY.get(_kind(attribute['type'])) != family:
            self.add(ERROR, 'type',
                     f'{path.parts[0]}->{path.parts[1]} is {attribute["type"].get("label")}, '
                     f'but boundary lines (POLYLINE) are needed here', path.line)

    def _infer(self, expr: Expr, scope: dict[str, tuple[str, Any]], ap: ActionPlan | None = None,
               wanted: dict[str, Any] | None = None) -> dict[str, Any]:
        if isinstance(expr, Num):
            return {'kind': 'numeric', 'label': 'a number', 'constant': expr.text}
        if isinstance(expr, Str):
            return {'kind': 'text', 'label': 'a text', 'constant': expr.value,
                    'max_length': len(expr.value)}
        if isinstance(expr, EnumConst):
            return {'kind': 'enum', 'label': f'#{expr.value}', 'constant': expr.value,
                    'values': [expr.value]}
        if isinstance(expr, Undefined):
            return {'kind': 'undefined'}
        if isinstance(expr, Path):
            return self._infer_path(expr, scope)
        if isinstance(expr, Unary):
            inner = self._infer(expr.operand, scope, ap)
            return {'kind': 'boolean', 'label': 'a condition'} if expr.op == 'NOT' else \
                {'kind': 'numeric', 'label': 'a number', 'unit': inner.get('unit')}
        if isinstance(expr, Binary):
            left = self._infer(expr.left, scope, ap)
            right = self._infer(expr.right, scope, ap)
            if expr.op in TOPOLOGICAL:
                for side in (left, right):
                    if _kind(side) not in GEOMETRY_KINDS and _kind(side) not in ('any', 'unknown'):
                        self.add(ERROR, 'type',
                                 f'{expr.op} compares geometries, not {side.get("label") or _kind(side)}',
                                 expr.line)
                return {'kind': 'boolean', 'label': 'a condition'}
            if expr.op in ('AND', 'OR', '==', '!=', '<', '<=', '>', '>='):
                return {'kind': 'boolean', 'label': 'a condition'}
            for side in (left, right):
                if _kind(side) in GEOMETRY_KINDS or _kind(side) == 'object':
                    self.add(ERROR, 'type', f"'{expr.op}' cannot calculate with a geometry or an object",
                             expr.line)
            if expr.op == '+' and 'text' in (_kind(left), _kind(right)):
                return {'kind': 'text', 'label': 'a text'}
            # Calculating with a value is how a unit is converted by hand.
            return {'kind': 'numeric', 'label': 'a number', 'converted': True}
        if isinstance(expr, Call):
            return self._infer_call(expr, scope, ap, wanted)
        return {'kind': 'unknown'}

    def _infer_path(self, path: Path, scope: dict[str, tuple[str, Any]]) -> dict[str, Any]:
        root = path.parts[0]
        entry = scope.get(root)
        if entry is None:
            maps = {m.name for m in self.mapping.maps}
            if root in maps and len(path.parts) == 1:
                self.add(ERROR, 'path', f'{root} is a value map — use ValueMapper.map(value, {root})',
                         path.line)
            else:
                self.add(ERROR, 'path',
                         f'{root} is neither a pin of this action nor a variable'
                         + (f' (known here: {", ".join(scope)})' if scope else ''), path.line)
            return {'kind': 'unknown'}
        side, cls = entry
        if side == 'var':
            return {'kind': 'any'}
        if side == 'out':
            if len(path.parts) > 1:
                self.add(ERROR, 'path',
                         f'{root} is an output pin; its attributes cannot be read in a rule', path.line)
                return {'kind': 'unknown'}
            return {'kind': 'object', 'cls': cls, 'side': 'out', 'label': f'the new {cls["name"]}'}
        if side == 'set':
            self.add(ERROR, 'path-set',
                     f'{root} is not associated with the first input pin of this action, so there '
                     f'is no single {cls["name"]} to read from. Connect the two with a VIRTUAL '
                     'ASSOCIATION, or use the pin as a whole in Topo.areabuilder(…)', path.line)
            return {'kind': 'unknown'}

        current = cls
        result: dict[str, Any] = {'kind': 'object', 'cls': cls, 'side': 'in',
                                  'label': f'a {cls["name"]}'}
        for index, part in enumerate(path.parts[1:], start=1):
            if result['kind'] != 'object':
                self.add(ERROR, 'path',
                         f'{"->".join(path.parts[:index])} is a value; nothing follows it', path.line)
                return {'kind': 'unknown'}
            attribute = ModelIndex.attribute(current, part)
            if attribute is not None:
                self.used.add((current['qname'], part))
                struct = attribute['type'].get('struct') \
                    if _kind(attribute['type']) in ('structure', 'bag') else None
                if struct:
                    target = self.plan.source.classes.get(struct)
                    label = attribute['type'].get('label') or struct
                    if index < len(path.parts) - 1:
                        if target is None:
                            self.add(ERROR, 'path', f'{part} is {label}, a structure of another model, '
                                                    'which this implementation cannot read', path.line)
                            return {'kind': 'unknown'}
                        if _kind(attribute['type']) == 'bag' and not self._collecting:
                            self.add(WARNING, 'bag-first',
                                     f'{"->".join(path.parts[:index + 1])} is a {label}: one '
                                     f'{current["name"]} can have several; the first one is read. To list '
                                     f'all, use String.join({"->".join(path.parts)}, ", "); to run once '
                                     f'per element, add an input pin of the structure {target["name"]}',
                                     path.line)
                        current = target
                        result = {'kind': 'object', 'cls': target, 'side': 'in',
                                  'label': f'a {target["name"]}'}
                        continue
                    result = {'kind': 'object', 'cls': target or {'name': label}, 'side': 'in',
                              'label': label}
                    continue
                result = dict(attribute['type'])
                result['attribute'] = attribute
                continue
            role = ModelIndex.role(current, part)
            if role is not None:
                self.used.add((current['qname'], part))
                target = self.plan.source.classes.get(role['target'])
                if target is None:
                    self.add(ERROR, 'path', f'The role {part} leads outside the model', path.line)
                    return {'kind': 'unknown'}
                if (role['max'] is None or role['max'] > 1) and not self._collecting:
                    self.add(WARNING, 'role-many',
                             f'{"->".join(path.parts[:index + 1])}: a {current["name"]} can have '
                             f'several {target["name"]}; the first one is read. To run once per '
                             f'{target["name"]}, make it the first input pin', path.line)
                current = target
                result = {'kind': 'object', 'cls': target, 'side': 'in',
                          'label': f'a {target["name"]}'}
                continue
            known = [a['name'] for a in current['attributes']] + [r['name'] for r in current['roles']]
            self.add(ERROR, 'path',
                     f'{current["name"]} has no attribute or role {part} (it has: {", ".join(known)})',
                     path.line)
            return {'kind': 'unknown'}
        return result

    def _infer_call(self, call: Call, scope: dict[str, tuple[str, Any]], ap: ActionPlan | None,
                    wanted: dict[str, Any] | None) -> dict[str, Any]:
        fn = functions.lookup(call.name)
        if fn is None:
            self.add(ERROR, 'function',
                     f'The function {call.name} is not implemented by this service. '
                     'A UMLT function must be declared AND programmed into the transformation '
                     'software; see the function catalogue for what is available', call.line)
            for arg in call.args:
                if not (isinstance(arg, Path) and len(arg.parts) == 1 and arg.parts[0] not in scope):
                    self._infer(arg, scope, ap)
            return {'kind': 'unknown'}
        if not fn.accepts(len(call.args)):
            self.add(ERROR, 'function-args', f'Wrong number of arguments: {fn.signature}', call.line)
            return {'kind': fn.result if fn.result not in ('same', 'any') else 'any'}

        inferred: list[dict[str, Any]] = []
        for index, arg in enumerate(call.args):
            kind = fn.arg_kind(index)
            if kind == functions.ARG_MAP:
                inferred.append(self._map_argument(arg, ap, call))
            elif kind == functions.ARG_TYPE:
                inferred.append({'kind': 'any'})
            elif kind == functions.ARG_EXTENT:
                if isinstance(arg, Path):
                    self._extent(arg, scope, 'line')
                else:
                    self.add(ERROR, 'function-args',
                             f'{fn.name}: the first argument must be pin->attribute', call.line)
                inferred.append({'kind': 'any'})
            elif fn.name == 'String.join' and index == 0:
                # All elements are meant: no "the first one is read" warning.
                self._collecting = True
                try:
                    inferred.append(self._infer(arg, scope, ap))
                finally:
                    self._collecting = False
            else:
                inferred.append(self._infer(arg, scope, ap))

        if fn.name == 'ValueMapper.map':
            source, table = inferred[0], inferred[1]
            if table.get('entries') is not None and _kind(source) == 'enum' and source.get('values'):
                missing = [v for v in source['values'] if map_key(v) not in table['entries']]
                if missing:
                    self.add(WARNING, 'map-keys',
                             f'Value map {table["name"]} has no entry for {", ".join(missing)} — '
                             'objects with these values get an undefined result', call.line)
            return {'kind': 'text', 'label': 'a mapped value',
                    'map_values': list((table.get('entries') or {}).values())
                    if table.get('entries') is not None else None}
        if fn.name == 'Topo.areabuilder':
            if len(call.args) == 1 and isinstance(call.args[0], Path) and len(call.args[0].parts) == 2:
                line_local = call.args[0].parts[0]
                pin = ap.join(line_local).pin if ap and ap.join(line_local) else line_local
                if (pin, call.args[0].parts[1]) not in self.plan.label_points and not self._has_point(ap):
                    self.add(ERROR, 'area-point',
                             'areabuilder does not know which surface belongs to the current object. '
                             'Give the label point as second argument — '
                             f'Topo.areabuilder({"->".join(call.args[0].parts)}, pin->point) — or '
                             'declare a VIRTUAL ASSOCIATION … WHERE pin->point INSIDE AreaBuilder(…)',
                             call.line)
            elif len(call.args) == 2 and _FAMILY.get(_kind(inferred[1])) not in ('point', 'surface', None):
                self.add(ERROR, 'type', 'areabuilder: the second argument must be a point', call.line)
            return {'kind': 'surface', 'label': 'SURFACE'}
        if fn.name == 'convertUnit':
            if len(call.args) == 1:
                source_unit = inferred[0].get('unit')
                target_unit = (wanted or {}).get('unit')
                if functions.unit_factor(source_unit, target_unit) is None:
                    self.add(ERROR, 'unit',
                             f'convertUnit cannot convert [{source_unit or "no unit"}] into '
                             f'[{target_unit or "no unit"}]. Name both units — '
                             'convertUnit(value, "cm2", "m2") — or multiply by the factor', call.line)
            else:
                names = [functions.constant_text(a) for a in call.args[1:]]
                if None not in names and functions.unit_factor(names[0], names[1]) is None:
                    self.add(ERROR, 'unit', f'convertUnit does not know how to convert '
                                            f'[{names[0]}] into [{names[1]}]', call.line)
            return {'kind': 'numeric', 'label': 'a number', 'converted': True,
                    'unit': (wanted or {}).get('unit')}
        if fn.result == 'same':
            return dict(inferred[0]) if inferred else {'kind': 'any'}
        if fn.result == 'any':
            return {'kind': 'any'}
        return {'kind': fn.result, 'label': fn.result}

    def _has_point(self, ap: ActionPlan | None) -> bool:
        """Whether the first input pin has exactly one point attribute to fall back on."""
        if ap is None or not ap.joins:
            return False
        points = [a for a in ap.joins[0].cls['attributes'] if _kind(a['type']) == 'coord']
        return len(points) == 1

    def _map_argument(self, arg: Expr, ap: ActionPlan | None, call: Call) -> dict[str, Any]:
        if not isinstance(arg, Path) or len(arg.parts) != 1:
            self.add(ERROR, 'map', 'ValueMapper.map(value, MapName): the second argument is the '
                                   'name of a value map', call.line)
            return {'kind': 'any'}
        name = arg.parts[0]
        tables = ap.maps if ap is not None else {m.name: m.lookup() for m in self.mapping.maps}
        if name not in tables:
            self.add(ERROR, 'map',
                     f'There is no value map {name}'
                     + (f' (defined: {", ".join(tables)})' if tables else ' — define one with MAP … END'),
                     call.line)
            return {'kind': 'any'}
        return {'kind': 'any', 'name': name, 'entries': tables[name]}

    # ------------------------------------------------------------ overall

    def _global_checks(self) -> None:
        plan = self.plan
        used_inputs = {j.pin for ap in plan.actions for j in ap.joins}
        used_outputs = {o.pin for ap in plan.actions for o in ap.outputs}
        for pin in self.mapping.inputs:
            if pin.name in plan.in_classes and pin.name not in used_inputs:
                self.add(INFO, 'pin-unused', f'The input pin {pin.name} is used by no action', pin.line)
        for pin in self.mapping.outputs:
            if pin.name in plan.out_classes and pin.name not in used_outputs:
                self.add(WARNING, 'pin-unused',
                         f'No action produces the output pin {pin.name}: no '
                         f'{plan.out_classes[pin.name]["name"]} objects will be created', pin.line)
        if not self.mapping.actions:
            self.add(ERROR, 'no-action', 'The transformation has no action (TRAFO_ACTION)')

        for action, target, role, cls, line in self._pending_refs:
            made_from = self.producers.get(role['target'], set())
            if cls.get('qname') not in made_from:
                self.plan.diagnostics.append(Diagnostic(
                    WARNING, 'role-trace',
                    f'{role["name"]} refers to the {role["target"].rsplit(".", 1)[-1]} made from a '
                    f'{cls.get("name")}, but no action makes one from that class as its first '
                    'input pin — the reference will stay empty',
                    action, target, line,
                ))

    def _coverage(self) -> None:
        plan = self.plan
        target_rows: list[dict[str, Any]] = []
        missing_mandatory = 0
        for cls in plan.target.description['classes']:
            if cls['kind'] != 'class':
                continue
            produced = cls['qname'] in self.assigned
            assigned = self.assigned.get(cls['qname'], set())
            attributes = []
            for attr in cls['attributes']:
                is_set = attr['name'] in assigned
                if produced and attr['mandatory'] and not is_set:
                    missing_mandatory += 1
                    self.plan.diagnostics.append(Diagnostic(
                        WARNING, 'mandatory',
                        f'{cls["name"]}.{attr["name"]} is MANDATORY in the target model but no rule '
                        'fills it — the result will not validate',
                        None, f'{cls["name"]}->{attr["name"]}',
                    ))
                attributes.append({'name': attr['name'], 'mandatory': attr['mandatory'],
                                   'assigned': is_set, 'label': attr['type'].get('label')})
            roles = [{'name': r['name'], 'target': r['target'], 'mandatory': r['min'] >= 1,
                      'assigned': r['name'] in assigned} for r in cls['roles']]
            target_rows.append({'cls': cls['qname'], 'name': cls['name'], 'produced': produced,
                                'attributes': attributes, 'roles': roles})

        source_rows: list[dict[str, Any]] = []
        unread = 0
        read_classes = {j.cls['qname'] for ap in plan.actions for j in ap.joins}
        for cls in plan.source.description['classes']:
            if cls['kind'] != 'class':
                continue
            attributes = []
            for attr in cls['attributes']:
                is_used = (cls['qname'], attr['name']) in self.used
                unread += 0 if is_used else 1
                attributes.append({'name': attr['name'], 'used': is_used,
                                   'label': attr['type'].get('label')})
            roles = [{'name': r['name'], 'target': r['target'],
                      'used': (cls['qname'], r['name']) in self.used} for r in cls['roles']]
            source_rows.append({'cls': cls['qname'], 'name': cls['name'],
                                'used': cls['qname'] in read_classes,
                                'attributes': attributes, 'roles': roles})

        plan.coverage = {
            'target': target_rows,
            'source': source_rows,
            'summary': {
                'target_classes': len(target_rows),
                'target_classes_produced': sum(1 for r in target_rows if r['produced']),
                'target_mandatory_missing': missing_mandatory,
                'source_attributes': sum(len(r['attributes']) for r in source_rows),
                'source_attributes_unread': unread,
            },
        }


def analyze(mapping: Mapping, source: dict[str, Any], target: dict[str, Any]) -> Plan:
    analyzer = _Analyzer(mapping, source, target)
    analyzer._pending_refs = []
    return analyzer.run()
