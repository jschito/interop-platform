"""UMLT HUTN — the textual notation of a transformation model (*.ilit).

The grammar is the one published by Staub (2009, ch. 5.3.3) and repeated in full
by Fichtinger (2011, appendix C). It is embedded in INTERLIS 2.3: a mapping is a
`MAPPING MODEL` whose topic holds an `ACTIVITY`, whose `TRANSFORMATION` holds the
pins, the virtual associations, the value maps and the `TRAFO_ACTION`s.

    ActivityDef       = 'ACTIVITY' Name '=' { TransformationDef } 'END' Name ';' .
    TransformationDef = 'TRANSFORMATION' Name '='
                          { InputDef } { OutputDef } { VirtualAssocDef } { ValueMapDef }
                          { ActionDef } [ FlowDef ]
                        'END' Name ';' .
    InputDef          = 'IN' Name [ ':' ClassRef [ Cardinality ] [ 'WHERE' Expr ';' ] ] ';' .
    OutputDef         = 'OUT' Name [ ':' ClassRef [ Cardinality ] ] ';' .
    VirtualAssocDef   = 'VIRTUAL' 'ASSOCIATION' [ Name ] '='
                          RoleDef RoleDef 'WHERE' Expr ';' 'END' [ Name ] ';' .
    RoleDef           = Name ( '--' | '-<>' | '-<#>' ) [ Cardinality ] PinRef ';' .
    ValueMapDef       = 'MAP' Name '=' { Key '->' Value ';' } 'END' Name ';' .
    ActionDef         = 'TRAFO_ACTION' Name '='
                          { InputDef } { OutputDef } { ValueMapDef } { 'VARIABLE' Name ':' Type ';' }
                          'MAPPING' { Path ':=' Expr ';' }
                        'END' Name ';' .
    FlowDef           = 'CONTROLFLOW' 'START_FLOW' '---' Action ';' { Action '---' Action ';' }
                          Action '---' 'END_FLOW' ';'
                        'DATAFLOW' { PinRef '---' PinRef ';' } .

A mapping exists in three equivalent forms: the diagram, this text, and XMI. Here
the text is the reference: the editor's diagram is a view of the tree this module
builds, and `xmi` serialises the same tree.

Two liberties are taken, both in the direction of accepting more:

  * a single trailing ';' after a WHERE clause is enough (the grammar asks for two);
  * a transformation without CONTROLFLOW/DATAFLOW runs its actions in the order
    written and binds action pins to transformation pins of the same name.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

# ------------------------------------------------------------------ errors


class UmltSyntaxError(Exception):
    def __init__(self, message: str, line: int = 0, col: int = 0) -> None:
        super().__init__(message)
        self.message = message
        self.line = line
        self.col = col

    def as_dict(self) -> dict[str, Any]:
        return {'severity': 'error', 'code': 'syntax', 'message': self.message,
                'line': self.line, 'col': self.col}


# ------------------------------------------------------------- expressions


@dataclass
class Expr:
    line: int = field(default=0, kw_only=True)
    col: int = field(default=0, kw_only=True)


@dataclass
class Num(Expr):
    text: str

    @property
    def value(self) -> float | int:
        return float(self.text) if re.search(r'[.eE]', self.text) else int(self.text)


@dataclass
class Str(Expr):
    value: str


@dataclass
class EnumConst(Expr):
    """`#valid` — an enumeration value, as INTERLIS writes constants of that kind."""

    value: str


@dataclass
class Undefined(Expr):
    pass


@dataclass
class Path(Expr):
    """`pin->attribute->…` — or a bare name: a pin, a variable or a value map."""

    parts: list[str]


@dataclass
class Call(Expr):
    name: str
    args: list[Expr]


@dataclass
class Unary(Expr):
    op: str
    operand: Expr


@dataclass
class Binary(Expr):
    op: str
    left: Expr
    right: Expr


TOPOLOGICAL = ('INSIDE', 'CONTAINS', 'INTERSECTS', 'TOUCHES', 'OVERLAPS', 'DISJOINT', 'EQUALS')
_COMPARISON = ('==', '!=', '<>', '<=', '>=', '<', '>')
_PRECEDENCE = {'OR': 1, 'AND': 2, **{op: 4 for op in _COMPARISON}, **{op: 4 for op in TOPOLOGICAL},
               '+': 5, '-': 5, '*': 6, '/': 6}


def format_expr(expr: Expr, parent: int = 0) -> str:
    """The canonical text of an expression — what the editor shows and stores."""
    if isinstance(expr, Num):
        return expr.text
    if isinstance(expr, Str):
        return '"' + expr.value.replace('\\', '\\\\').replace('"', '\\"') + '"'
    if isinstance(expr, EnumConst):
        return '#' + expr.value
    if isinstance(expr, Undefined):
        return 'UNDEFINED'
    if isinstance(expr, Path):
        return '->'.join(expr.parts)
    if isinstance(expr, Call):
        return f'{expr.name}({", ".join(format_expr(a) for a in expr.args)})'
    if isinstance(expr, Unary):
        inner = format_expr(expr.operand, 7)
        text = f'NOT {inner}' if expr.op == 'NOT' else f'-{inner}'
        return f'({text})' if parent > 3 and expr.op == 'NOT' else text
    if isinstance(expr, Binary):
        level = _PRECEDENCE[expr.op]
        text = f'{format_expr(expr.left, level)} {expr.op} {format_expr(expr.right, level + 1)}'
        return f'({text})' if level < parent else text
    raise TypeError(f'not an expression: {expr!r}')


# ---------------------------------------------------------------- the tree


@dataclass
class Pin:
    name: str
    cls: str | None = None
    cardinality: str | None = None
    where: Expr | None = None
    line: int = 0

    def to_json(self) -> dict[str, Any]:
        return {'name': self.name, 'cls': self.cls, 'cardinality': self.cardinality,
                'where': format_expr(self.where) if self.where is not None else None}


@dataclass
class VirtualRole:
    name: str
    pin: str
    kind: str = '--'
    cardinality: str | None = None

    def to_json(self) -> dict[str, Any]:
        return {'name': self.name, 'pin': self.pin, 'kind': self.kind,
                'cardinality': self.cardinality}


@dataclass
class VirtualAssociation:
    name: str
    roles: list[VirtualRole]
    where: Expr
    line: int = 0

    def to_json(self) -> dict[str, Any]:
        return {'name': self.name, 'roles': [r.to_json() for r in self.roles],
                'where': format_expr(self.where)}


@dataclass
class ValueMap:
    name: str
    entries: list[tuple[str, str]]
    line: int = 0

    def to_json(self) -> dict[str, Any]:
        return {'name': self.name, 'entries': [{'key': k, 'value': v} for k, v in self.entries]}

    def lookup(self) -> dict[str, str]:
        return {map_key(k): v for k, v in self.entries}


def map_key(value: Any) -> str:
    """How a value is compared against the keys of a value map.

    `1`, `1.0` and `"1"` are the same key, and so are `#valid` and `"valid"`: a
    map translates between two encodings of the same idea, and the source side
    may well store a code as a number in one model and as text in the next.
    """
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


@dataclass
class Assignment:
    target: list[str]
    expr: Expr
    line: int = 0

    def to_json(self) -> dict[str, Any]:
        return {'target': '->'.join(self.target), 'expr': format_expr(self.expr)}


@dataclass
class Action:
    name: str
    inputs: list[Pin] = field(default_factory=list)
    outputs: list[Pin] = field(default_factory=list)
    maps: list[ValueMap] = field(default_factory=list)
    variables: list[tuple[str, str]] = field(default_factory=list)
    assignments: list[Assignment] = field(default_factory=list)
    line: int = 0

    def to_json(self) -> dict[str, Any]:
        return {
            'name': self.name,
            'inputs': [p.name for p in self.inputs],
            'outputs': [p.name for p in self.outputs],
            'maps': [m.to_json() for m in self.maps],
            'variables': [{'name': n, 'type': t} for n, t in self.variables],
            'assignments': [a.to_json() for a in self.assignments],
        }


@dataclass
class Mapping:
    """One transformation model: a TOPIC with one ACTIVITY and one TRANSFORMATION."""

    name: str = 'Mapping'
    language: str | None = None
    issuer: str | None = None
    version: str | None = None
    imports: list[str] = field(default_factory=list)
    topic: str = 'Mapping'
    activity: str = 'TrafoActivity'
    transformation: str = 'Trafo'
    inputs: list[Pin] = field(default_factory=list)
    outputs: list[Pin] = field(default_factory=list)
    virtual_associations: list[VirtualAssociation] = field(default_factory=list)
    maps: list[ValueMap] = field(default_factory=list)
    actions: list[Action] = field(default_factory=list)
    control_flow: list[str] | None = None
    data_flow: list[tuple[str, str]] | None = None

    # -- what the flow sections mean -----------------------------------

    def ordered_actions(self) -> list[Action]:
        """Actions in control-flow order; the order written, when no flow is given."""
        if not self.control_flow:
            return list(self.actions)
        by_name = {a.name: a for a in self.actions}
        ordered = [by_name[n] for n in self.control_flow if n in by_name]
        return ordered + [a for a in self.actions if a not in ordered]

    def binding(self, action: Action, local: str) -> str | None:
        """Which transformation pin an action pin is wired to.

        DATAFLOW is the wiring. Without it, a pin of the same name is meant —
        the form the editor writes, where action pins simply reuse the names.
        """
        for left, right in self.data_flow or []:
            if right == f'{action.name}.{local}':
                return left
            if left == f'{action.name}.{local}':
                return right
        names = {p.name for p in self.inputs} | {p.name for p in self.outputs}
        return local if local in names else None

    def pin(self, name: str) -> Pin | None:
        for p in (*self.inputs, *self.outputs):
            if p.name == name:
                return p
        return None

    def to_json(self) -> dict[str, Any]:
        return {
            'name': self.name, 'language': self.language, 'issuer': self.issuer,
            'version': self.version, 'imports': list(self.imports),
            'topic': self.topic, 'activity': self.activity,
            'transformation': self.transformation,
            'inputs': [p.to_json() for p in self.inputs],
            'outputs': [p.to_json() for p in self.outputs],
            'virtual_associations': [v.to_json() for v in self.virtual_associations],
            'maps': [m.to_json() for m in self.maps],
            'actions': [a.to_json() for a in self.actions],
        }


# ------------------------------------------------------------------ lexer

_TOKEN = re.compile(
    r"""
      (?P<ws>\s+)
    | (?P<comment>!!.*?$|/\*.*?\*/)
    | (?P<string>"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')
    | (?P<number>\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)
    | (?P<name>[A-Za-z_][A-Za-z0-9_]*)
    | (?P<sym>---|-<\#>|-<>|--|->|:=|==|!=|<>|<=|>=|\.\.|[-+*/<>=;:,.(){}\#])
    """,
    re.X | re.S | re.M,
)


@dataclass
class Token:
    kind: str  # 'string' | 'number' | 'name' | 'sym' | 'eof'
    text: str
    line: int
    col: int


def tokenize(text: str) -> list[Token]:
    tokens: list[Token] = []
    pos, line, line_start = 0, 1, 0
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if m is None:
            raise UmltSyntaxError(f'Unexpected character {text[pos]!r}', line, pos - line_start + 1)
        kind = m.lastgroup or ''
        chunk = m.group()
        if kind not in ('ws', 'comment'):
            tokens.append(Token(kind, chunk, line, pos - line_start + 1))
        newlines = chunk.count('\n')
        if newlines:
            line += newlines
            line_start = pos + chunk.rfind('\n') + 1
        pos = m.end()
    tokens.append(Token('eof', '', line, pos - line_start + 1))
    return tokens


def _unquote(raw: str) -> str:
    return re.sub(r'\\(.)', r'\1', raw[1:-1])


# ----------------------------------------------------------------- parser


class _Parser:
    def __init__(self, text: str) -> None:
        self.tokens = tokenize(text)
        self.i = 0

    # -- token helpers ---------------------------------------------------

    @property
    def tok(self) -> Token:
        return self.tokens[self.i]

    def peek(self, offset: int = 1) -> Token:
        return self.tokens[min(self.i + offset, len(self.tokens) - 1)]

    def error(self, message: str, tok: Token | None = None) -> UmltSyntaxError:
        tok = tok or self.tok
        return UmltSyntaxError(message, tok.line, tok.col)

    def at(self, text: str) -> bool:
        return self.tok.kind in ('name', 'sym') and self.tok.text == text

    def accept(self, text: str) -> bool:
        if self.at(text):
            self.i += 1
            return True
        return False

    def expect(self, text: str) -> Token:
        if not self.at(text):
            found = self.tok.text or 'end of text'
            raise self.error(f"Expected '{text}' but found '{found}'")
        self.i += 1
        return self.tokens[self.i - 1]

    def name(self, what: str = 'a name') -> str:
        if self.tok.kind != 'name':
            found = self.tok.text or 'end of text'
            raise self.error(f"Expected {what} but found '{found}'")
        self.i += 1
        return self.tokens[self.i - 1].text

    def dotted(self, what: str) -> str:
        parts = [self.name(what)]
        while self.at('.') and self.peek().kind == 'name':
            self.i += 1
            parts.append(self.name(what))
        return '.'.join(parts)

    def end(self, name: str | None, terminator: str = ';') -> None:
        self.expect('END')
        if self.tok.kind == 'name' and not self.at('END'):
            closing = self.name()
            if name and closing != name:
                raise self.error(f"'END {closing}' does not close '{name}'", self.tokens[self.i - 1])
        self.expect(terminator)

    # -- model -----------------------------------------------------------

    def mapping(self) -> Mapping:
        mapping = Mapping()
        if self.accept('INTERLIS'):
            if self.tok.kind != 'number':
                raise self.error('Expected the INTERLIS version, e.g. INTERLIS 2.3;')
            self.i += 1
            self.expect(';')
        self.expect('MAPPING')
        self.expect('MODEL')
        mapping.name = self.name('the name of the mapping model')
        if self.accept('('):
            mapping.language = self.name('a language code')
            self.expect(')')
        if self.accept('AT'):
            mapping.issuer = self._string()
        if self.accept('VERSION'):
            mapping.version = self._string()
        self.expect('=')

        while self.accept('IMPORTS'):
            self.accept('UNQUALIFIED')
            while True:
                model = self.name('a model name')
                if model != 'UMLT':
                    mapping.imports.append(model)
                if not self.accept(','):
                    break
            self.expect(';')

        self.expect('TOPIC')
        mapping.topic = self.name('the topic name')
        self.expect('=')
        self.expect('ACTIVITY')
        mapping.activity = self.name('the activity name')
        self.expect('=')
        self.expect('TRANSFORMATION')
        mapping.transformation = self.name('the transformation name')
        self.expect('=')
        self._transformation(mapping)
        self.end(mapping.transformation)
        if self.at('TRANSFORMATION'):
            raise self.error('This implementation executes one TRANSFORMATION per mapping model')
        self.end(mapping.activity)
        if self.at('ACTIVITY'):
            raise self.error('This implementation executes one ACTIVITY per mapping model')
        self.end(mapping.topic)
        self.end(mapping.name, '.')
        if self.tok.kind != 'eof':
            raise self.error(f"Unexpected '{self.tok.text}' after the end of the mapping model")
        return mapping

    def _string(self) -> str:
        if self.tok.kind != 'string':
            raise self.error(f"Expected a quoted text but found '{self.tok.text}'")
        self.i += 1
        return _unquote(self.tokens[self.i - 1].text)

    def _transformation(self, mapping: Mapping) -> None:
        while True:
            if self.at('IN'):
                mapping.inputs.append(self._pin('IN', typed=True))
            elif self.at('OUT'):
                mapping.outputs.append(self._pin('OUT', typed=True))
            elif self.at('VIRTUAL'):
                mapping.virtual_associations.append(self._virtual_association())
            elif self.at('MAP'):
                mapping.maps.append(self._value_map())
            elif self.at('TRAFO_ACTION'):
                mapping.actions.append(self._action())
            elif self.at('CONTROLFLOW'):
                self._flow(mapping)
            elif self.at('DATAFLOW'):
                self._data_flow(mapping)
            else:
                return

    def _pin(self, keyword: str, *, typed: bool) -> Pin:
        start = self.expect(keyword)
        pin = Pin(self.name('a pin name'), line=start.line)
        if self.accept(':'):
            pin.cls = self.dotted('a class')
            if self.at('{'):
                pin.cardinality = self._cardinality()
            if self.at('WHERE'):
                if keyword != 'IN':
                    raise self.error('Only an input pin can carry a WHERE selection')
                self.i += 1
                pin.where = self.expression()
                self.expect(';')
                self.accept(';')
                return pin
        elif typed:
            raise self.error(
                f"The pin '{pin.name}' needs a class: {keyword} {pin.name}: Model.Topic.Class;",
                start,
            )
        self.expect(';')
        return pin

    def _cardinality(self) -> str:
        self.expect('{')
        parts: list[str] = []
        while not self.at('}'):
            if self.tok.kind == 'eof':
                raise self.error("Cardinality is not closed with '}'")
            parts.append(self.tok.text)
            self.i += 1
        self.expect('}')
        text = ''.join(parts)
        if not re.fullmatch(r'(\d+|\*)(\.\.(\d+|\*))?', text):
            raise self.error(f"'{{{text}}}' is not a cardinality — write {{1}}, {{0..1}} or {{0..*}}")
        return '{' + text + '}'

    def _virtual_association(self) -> VirtualAssociation:
        start = self.expect('VIRTUAL')
        self.expect('ASSOCIATION')
        name = '' if self.at('=') else self.name('the association name')
        self.expect('=')
        roles: list[VirtualRole] = []
        while not self.at('WHERE'):
            role_name = self.name('a role name')
            kind = self.tok.text
            if kind not in ('--', '-<>', '-<#>'):
                raise self.error("Expected '--', '-<>' or '-<#>' after the role name")
            self.i += 1
            card = self._cardinality() if self.at('{') else None
            roles.append(VirtualRole(role_name, self.name('an input pin'), kind, card))
            self.expect(';')
        if len(roles) != 2:
            raise self.error('A virtual association connects exactly two input pins', start)
        self.expect('WHERE')
        where = self.expression()
        self.expect(';')
        self.end(name or None)
        return VirtualAssociation(name, roles, where, line=start.line)

    def _value_map(self) -> ValueMap:
        start = self.expect('MAP')
        name = self.name('the name of the value map')
        self.expect('=')
        entries: list[tuple[str, str]] = []
        while not self.at('END'):
            key = self._literal()
            self.expect('->')
            value = self._literal()
            self.expect(';')
            entries.append((key, value))
        self.end(name)
        return ValueMap(name, entries, line=start.line)

    def _literal(self) -> str:
        tok = self.tok
        if tok.kind == 'string':
            self.i += 1
            return _unquote(tok.text)
        if tok.kind == 'number':
            self.i += 1
            return tok.text
        if self.accept('-') and self.tok.kind == 'number':
            self.i += 1
            return '-' + self.tokens[self.i - 1].text
        if self.accept('#'):
            return self.dotted('an enumeration value')
        if tok.kind == 'name':
            return self.dotted('a value')
        raise self.error(f"Expected a value but found '{tok.text}'")

    def _action(self) -> Action:
        start = self.expect('TRAFO_ACTION')
        action = Action(self.name('the action name'), line=start.line)
        self.expect('=')
        while True:
            if self.at('IN'):
                action.inputs.append(self._pin('IN', typed=False))
            elif self.at('OUT'):
                action.outputs.append(self._pin('OUT', typed=False))
            elif self.at('MAP'):
                action.maps.append(self._value_map())
            elif self.accept('VARIABLE'):
                var = self.name('a variable name')
                self.expect(':')
                type_tokens: list[str] = []
                while not self.at(';'):
                    if self.tok.kind == 'eof':
                        raise self.error("The variable declaration is not closed with ';'")
                    type_tokens.append(self.tok.text)
                    self.i += 1
                self.expect(';')
                action.variables.append((var, ' '.join(type_tokens)))
            else:
                break
        self.expect('MAPPING')
        while not self.at('END'):
            if self.tok.kind == 'eof':
                raise self.error(f"The action '{action.name}' is not closed with END {action.name};")
            line = self.tok.line
            target = [self.name('a target: outputPin->Attribute')]
            while self.accept('->'):
                target.append(self.name('an attribute name'))
            self.expect(':=')
            expr = self.expression()
            self.expect(';')
            action.assignments.append(Assignment(target, expr, line=line))
        self.end(action.name)
        return action

    def _flow(self, mapping: Mapping) -> None:
        self.expect('CONTROLFLOW')
        order: list[str] = []
        while self.tok.kind == 'name' and not self.at('DATAFLOW') and not self.at('END'):
            left = self.name()
            self.expect('---')
            right = self.name('an action name or END_FLOW')
            self.expect(';')
            for item in (left, right):
                if item not in ('START_FLOW', 'END_FLOW') and item not in order:
                    order.append(item)
        mapping.control_flow = order

    def _data_flow(self, mapping: Mapping) -> None:
        self.expect('DATAFLOW')
        flow: list[tuple[str, str]] = []
        while self.tok.kind == 'name' and not self.at('END') and not self.at('CONTROLFLOW'):
            left = self.dotted('a pin')
            self.expect('---')
            right = self.dotted('a pin')
            self.expect(';')
            flow.append((left, right))
        mapping.data_flow = flow

    # -- expressions -----------------------------------------------------

    def expression(self) -> Expr:
        return self._or()

    def _or(self) -> Expr:
        left = self._and()
        while self.at('OR'):
            tok = self.tok
            self.i += 1
            left = Binary('OR', left, self._and(), line=tok.line, col=tok.col)
        return left

    def _and(self) -> Expr:
        left = self._not()
        while self.at('AND'):
            tok = self.tok
            self.i += 1
            left = Binary('AND', left, self._not(), line=tok.line, col=tok.col)
        return left

    def _not(self) -> Expr:
        if self.at('NOT'):
            tok = self.tok
            self.i += 1
            return Unary('NOT', self._not(), line=tok.line, col=tok.col)
        return self._comparison()

    def _topological(self) -> str | None:
        """`a INSIDE b`, or the dotted form `a .inside. b` used on the slides."""
        if self.tok.kind == 'name' and self.tok.text.upper() in TOPOLOGICAL:
            return self.tok.text.upper()
        return None

    def _comparison(self) -> Expr:
        left = self._additive()
        tok = self.tok
        if tok.kind == 'sym' and tok.text in _COMPARISON:
            self.i += 1
            op = '!=' if tok.text == '<>' else tok.text
            return Binary(op, left, self._additive(), line=tok.line, col=tok.col)
        if self.at('.') and self.peek().kind == 'name' and self.peek().text.upper() in TOPOLOGICAL \
                and self.peek(2).text == '.':
            op = self.peek().text.upper()
            self.i += 3
            return Binary(op, left, self._additive(), line=tok.line, col=tok.col)
        op = self._topological()
        if op:
            self.i += 1
            return Binary(op, left, self._additive(), line=tok.line, col=tok.col)
        return left

    def _additive(self) -> Expr:
        left = self._multiplicative()
        while self.tok.kind == 'sym' and self.tok.text in ('+', '-'):
            tok = self.tok
            self.i += 1
            left = Binary(tok.text, left, self._multiplicative(), line=tok.line, col=tok.col)
        return left

    def _multiplicative(self) -> Expr:
        left = self._unary()
        while self.tok.kind == 'sym' and self.tok.text in ('*', '/'):
            tok = self.tok
            self.i += 1
            left = Binary(tok.text, left, self._unary(), line=tok.line, col=tok.col)
        return left

    def _unary(self) -> Expr:
        if self.at('-'):
            tok = self.tok
            self.i += 1
            return Unary('-', self._unary(), line=tok.line, col=tok.col)
        return self._primary()

    def _primary(self) -> Expr:
        tok = self.tok
        if tok.kind == 'number':
            self.i += 1
            return Num(tok.text, line=tok.line, col=tok.col)
        if tok.kind == 'string':
            self.i += 1
            return Str(_unquote(tok.text), line=tok.line, col=tok.col)
        if self.accept('#'):
            return EnumConst(self.dotted('an enumeration value'), line=tok.line, col=tok.col)
        if self.accept('('):
            inner = self.expression()
            self.expect(')')
            return inner
        if tok.kind == 'name':
            if tok.text == 'UNDEFINED':
                self.i += 1
                return Undefined(line=tok.line, col=tok.col)
            # A function is a dotted name directly followed by '(' — but a dotted
            # topological operator (`a .inside. b`) is not part of such a name.
            j, parts = self.i, [tok.text]
            while (self.tokens[j + 1].text == '.' and self.tokens[j + 2].kind == 'name'
                   and self.tokens[j + 2].text.upper() not in TOPOLOGICAL
                   and parts[-1].upper() not in TOPOLOGICAL):
                parts.append(self.tokens[j + 2].text)
                j += 2
            if self.tokens[j + 1].text == '(':
                self.i = j + 2
                args: list[Expr] = []
                if not self.at(')'):
                    while True:
                        args.append(self.expression())
                        if not self.accept(','):
                            break
                self.expect(')')
                return Call('.'.join(parts), args, line=tok.line, col=tok.col)
            self.i += 1
            path = [tok.text]
            while self.accept('->'):
                path.append(self.name('an attribute or role name'))
            return Path(path, line=tok.line, col=tok.col)
        found = tok.text or 'end of text'
        raise self.error(f"Expected a value, a path or a function but found '{found}'")


def parse(text: str) -> Mapping:
    """UMLT HUTN text -> tree. Raises UmltSyntaxError with line and column."""
    return _Parser(text).mapping()


def parse_expression(text: str) -> Expr:
    parser = _Parser(text)
    expr = parser.expression()
    if parser.tok.kind != 'eof':
        raise parser.error(f"Unexpected '{parser.tok.text}' after the expression")
    return expr


# ------------------------------------------------------ editor state -> tree

_NAME_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')


def _checked_name(value: Any, what: str) -> str:
    if not isinstance(value, str) or not _NAME_RE.match(value):
        raise UmltSyntaxError(f'{what} {value!r} is not a valid name (letters, digits, _)')
    return value


def _expr_field(value: Any, what: str) -> Expr:
    if not isinstance(value, str) or not value.strip():
        raise UmltSyntaxError(f'{what}: the rule is empty')
    try:
        return parse_expression(value)
    except UmltSyntaxError as exc:
        raise UmltSyntaxError(f'{what}: {exc.message}') from exc


def from_json(data: dict[str, Any]) -> Mapping:
    """The editor's state -> tree.

    The graphical editor never writes UMLT text itself. It holds this structure,
    and the text it shows is printed from the tree by `to_hutn` — so the diagram
    and the text cannot drift apart.
    """
    mapping = Mapping(
        name=_checked_name(data.get('name') or 'Mapping', 'Mapping model'),
        language=data.get('language') or None,
        issuer=data.get('issuer') or None,
        version=data.get('version') or None,
        imports=[_checked_name(m, 'Imported model') for m in data.get('imports') or []],
        topic=_checked_name(data.get('topic') or 'Mapping', 'Topic'),
        activity=_checked_name(data.get('activity') or 'TrafoActivity', 'Activity'),
        transformation=_checked_name(data.get('transformation') or 'Trafo', 'Transformation'),
    )
    for raw in data.get('inputs') or []:
        name = _checked_name(raw.get('name'), 'Input pin')
        where = raw.get('where')
        mapping.inputs.append(Pin(
            name, raw.get('cls'), raw.get('cardinality') or None,
            _expr_field(where, f'Selection of {name}') if where else None,
        ))
    for raw in data.get('outputs') or []:
        mapping.outputs.append(Pin(_checked_name(raw.get('name'), 'Output pin'), raw.get('cls'),
                                   raw.get('cardinality') or None))
    for raw in data.get('virtual_associations') or []:
        name = raw.get('name') or ''
        if name:
            _checked_name(name, 'Virtual association')
        roles = [
            VirtualRole(_checked_name(r.get('name'), 'Role'), _checked_name(r.get('pin'), 'Pin'),
                        r.get('kind') or '--', r.get('cardinality') or None)
            for r in raw.get('roles') or []
        ]
        if len(roles) != 2:
            raise UmltSyntaxError('A virtual association connects exactly two input pins')
        mapping.virtual_associations.append(VirtualAssociation(
            name, roles, _expr_field(raw.get('where'), f'Virtual association {name}'.strip()),
        ))

    def value_map(raw: dict[str, Any]) -> ValueMap:
        return ValueMap(
            _checked_name(raw.get('name'), 'Value map'),
            [(str(e.get('key', '')), str(e.get('value', ''))) for e in raw.get('entries') or []],
        )

    mapping.maps = [value_map(m) for m in data.get('maps') or []]
    for raw in data.get('actions') or []:
        action = Action(_checked_name(raw.get('name'), 'Action'))
        action.inputs = [Pin(_checked_name(p, 'Action input')) for p in raw.get('inputs') or []]
        action.outputs = [Pin(_checked_name(p, 'Action output')) for p in raw.get('outputs') or []]
        action.maps = [value_map(m) for m in raw.get('maps') or []]
        action.variables = [(_checked_name(v.get('name'), 'Variable'), str(v.get('type') or 'TEXT'))
                            for v in raw.get('variables') or []]
        for item in raw.get('assignments') or []:
            target = str(item.get('target') or '')
            parts = [p.strip() for p in target.split('->')]
            for part in parts:
                _checked_name(part, f'Target in action {action.name}')
            action.assignments.append(
                Assignment(parts, _expr_field(item.get('expr'), f'{action.name}: {target}'))
            )
        mapping.actions.append(action)
    return mapping


# ------------------------------------------------------------ tree -> text

_NUMBER_RE = re.compile(r'^-?\d+(\.\d+)?$')


def _literal_text(value: str) -> str:
    if _NUMBER_RE.match(value):
        return value
    return '"' + value.replace('\\', '\\\\').replace('"', '\\"') + '"'


def _map_lines(vmap: ValueMap, indent: str) -> list[str]:
    lines = [f'{indent}MAP {vmap.name} =']
    lines += [f'{indent}  {_literal_text(k)} -> {_literal_text(v)};' for k, v in vmap.entries]
    lines.append(f'{indent}END {vmap.name};')
    return lines


def to_hutn(mapping: Mapping) -> str:
    """Tree -> canonical UMLT HUTN.

    CONTROLFLOW and DATAFLOW are always written out, even where the tree was
    built without them: they are what makes the text a complete transformation
    model in the sense of the grammar, and they are the two things the diagram
    shows as arrows.
    """
    out: list[str] = ['INTERLIS 2.3;', '']
    head = f'MAPPING MODEL {mapping.name}'
    if mapping.language:
        head += f' ({mapping.language})'
    if mapping.issuer:
        head += f' AT "{mapping.issuer}"'
    if mapping.version:
        head += f' VERSION "{mapping.version}"'
    out.append(head + ' =')
    out.append('  IMPORTS UNQUALIFIED UMLT;')
    if mapping.imports:
        out.append(f'  IMPORTS {", ".join(mapping.imports)};')
    out += ['', f'  TOPIC {mapping.topic} =', '',
            f'    ACTIVITY {mapping.activity} =', '',
            f'      TRANSFORMATION {mapping.transformation} =']

    i8 = ' ' * 8
    for pin in mapping.inputs:
        line = f'{i8}IN {pin.name}: {pin.cls}'
        if pin.cardinality:
            line += f' {pin.cardinality}'
        if pin.where is not None:
            line += f' WHERE {format_expr(pin.where)};'
        out.append(line + ';')
    for pin in mapping.outputs:
        line = f'{i8}OUT {pin.name}: {pin.cls}'
        if pin.cardinality:
            line += f' {pin.cardinality}'
        out.append(line + ';')

    for va in mapping.virtual_associations:
        out += ['', f'{i8}VIRTUAL ASSOCIATION {va.name} ='.replace('  =', ' =')]
        for role in va.roles:
            card = f' {role.cardinality}' if role.cardinality else ''
            out.append(f'{i8}  {role.name} {role.kind}{card} {role.pin};')
        out.append(f'{i8}  WHERE {format_expr(va.where)};')
        out.append(f'{i8}END {va.name};'.replace('END ;', 'END;'))

    for vmap in mapping.maps:
        out.append('')
        out += _map_lines(vmap, i8)

    actions = mapping.ordered_actions()
    for action in actions:
        out += ['', f'{i8}TRAFO_ACTION {action.name} =']
        out += [f'{i8}  IN {p.name};' for p in action.inputs]
        out += [f'{i8}  OUT {p.name};' for p in action.outputs]
        for vmap in action.maps:
            out += _map_lines(vmap, i8 + '  ')
        out += [f'{i8}  VARIABLE {name}: {type_};' for name, type_ in action.variables]
        out.append(f'{i8}  MAPPING')
        out += [f'{i8}    {"->".join(a.target)} := {format_expr(a.expr)};' for a in action.assignments]
        out.append(f'{i8}END {action.name};')

    if actions:
        out += ['', f'{i8}CONTROLFLOW']
        chain = ['START_FLOW', *[a.name for a in actions], 'END_FLOW']
        out += [f'{i8}  {a} --- {b};' for a, b in zip(chain, chain[1:])]
        out.append(f'{i8}DATAFLOW')
        for action in actions:
            for pin in action.inputs:
                bound = mapping.binding(action, pin.name) or pin.name
                out.append(f'{i8}  {bound} --- {action.name}.{pin.name};')
            for pin in action.outputs:
                bound = mapping.binding(action, pin.name) or pin.name
                out.append(f'{i8}  {action.name}.{pin.name} --- {bound};')

    out += ['', f'      END {mapping.transformation};', '',
            f'    END {mapping.activity};', '',
            f'  END {mapping.topic};', '',
            f'END {mapping.name}.', '']
    return '\n'.join(out)


# ------------------------------------------------- one name per pin (editor)


def _rename(expr: Expr, names: dict[str, str]) -> Expr:
    if isinstance(expr, Path):
        if expr.parts[0] in names:
            return Path([names[expr.parts[0]], *expr.parts[1:]], line=expr.line, col=expr.col)
        return expr
    if isinstance(expr, Call):
        return Call(expr.name, [_rename(a, names) for a in expr.args], line=expr.line, col=expr.col)
    if isinstance(expr, Unary):
        return Unary(expr.op, _rename(expr.operand, names), line=expr.line, col=expr.col)
    if isinstance(expr, Binary):
        return Binary(expr.op, _rename(expr.left, names), _rename(expr.right, names),
                      line=expr.line, col=expr.col)
    return expr


def normalize(mapping: Mapping) -> bool:
    """Give every action pin the name of the transformation pin it is wired to.

    The grammar lets an action call its pins what it likes and wires them up in
    DATAFLOW (`mm --- mm2vmch.mm1`). The diagram editor draws one box per class
    and has no place for a second name, so it works on this normal form, in
    which DATAFLOW says nothing a reader could not guess.

    Returns False — and changes nothing — when an action uses the same
    transformation pin twice under different names. Such a mapping is valid and
    runs; it can only be edited as text.
    """
    plans: list[tuple[Action, dict[str, str]]] = []
    for action in mapping.actions:
        names: dict[str, str] = {}
        for pin in (*action.inputs, *action.outputs):
            bound = mapping.binding(action, pin.name)
            if bound is None:
                continue
            names[pin.name] = bound
        if len(set(names.values())) != len(names):
            return False
        variables = {name for name, _ in action.variables}
        if variables & set(names.values()):
            return False
        plans.append((action, names))

    for action, names in plans:
        for pin in (*action.inputs, *action.outputs):
            pin.name = names.get(pin.name, pin.name)
        for assignment in action.assignments:
            if assignment.target[0] in names:
                assignment.target = [names[assignment.target[0]], *assignment.target[1:]]
            assignment.expr = _rename(assignment.expr, names)
    mapping.data_flow = None
    return True
