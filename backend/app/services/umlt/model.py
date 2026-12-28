"""The conceptual models of a transformation, read from the compiler's output.

`ili2c -oIMD16` writes a compiled model as an IlisMeta16 transfer file: the
INTERLIS metamodel, instantiated. This module reads that file and reduces it to
what a mapping needs to know — classes, attributes with their types, the roles
by which one object reaches another — as plain dictionaries that travel to the
browser unchanged.

The .ili text itself is never parsed here. Deciding what a model *means* is the
compiler's job; reading its answer keeps this code from growing a second,
subtly different INTERLIS parser.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

IMD_NS = 'http://www.interlis.ch/xtf/2.4/IlisMeta16'
ILI_NS = 'http://www.interlis.ch/xtf/2.4/INTERLIS'
_TID = f'{{{ILI_NS}}}tid'
_REF = f'{{{ILI_NS}}}ref'
_ORDER = f'{{{ILI_NS}}}order_pos'

# Models that are part of the language, not of the data being described.
PREDEFINED_MODELS = {'INTERLIS'}

GEOMETRY_KINDS = {'coord', 'multicoord', 'polyline', 'multipolyline', 'surface',
                  'multisurface', 'area', 'multiarea'}

# The structures of CHBase for texts in several languages. ili2db expands them
# into columns (--expandMultilingual is its default), so they are read as text.
MULTILINGUAL = {
    'LocalisationCH_V1.MultilingualText', 'LocalisationCH_V1.MultilingualMText',
    'Localisation_V1.MultilingualText', 'Localisation_V1.MultilingualMText',
}


def _local(tag: str) -> str:
    return tag.rsplit('}', 1)[-1]


class _Element:
    """One metamodel object: its class, its TID, and its direct children."""

    __slots__ = ('tag', 'tid', 'node')

    def __init__(self, node: ET.Element) -> None:
        self.tag = _local(node.tag)
        self.tid = node.get(_TID)
        self.node = node

    def text(self, name: str) -> str | None:
        child = self.node.find(f'{{{IMD_NS}}}{name}')
        return child.text if child is not None else None

    def ref(self, name: str) -> str | None:
        child = self.node.find(f'{{{IMD_NS}}}{name}')
        return child.get(_REF) if child is not None else None

    def order(self, name: str) -> int:
        child = self.node.find(f'{{{IMD_NS}}}{name}')
        if child is None:
            return 0
        try:
            return int(child.get(_ORDER) or 0)
        except ValueError:
            return 0

    def flag(self, name: str) -> bool:
        return (self.text(name) or '').strip().lower() == 'true'


class ModelSet:
    """Everything one ili2c run compiled: the named model and what it imports."""

    def __init__(self, imd_path: Path | str) -> None:
        tree = ET.parse(str(imd_path))
        self._by_tid: dict[str, _Element] = {}
        self._all: list[_Element] = []
        for basket in tree.getroot().iter(f'{{{IMD_NS}}}ModelData'):
            for node in basket:
                el = _Element(node)
                self._all.append(el)
                if el.tid:
                    self._by_tid[el.tid] = el

        self._children: dict[str, list[_Element]] = {}
        self._enum_children: dict[str, list[_Element]] = {}
        self._enum_top: dict[str, _Element] = {}
        self._axes: dict[str, int] = {}
        self._role_classes: dict[str, list[str]] = {}
        self._roles_of_assoc: dict[str, list[_Element]] = {}
        self._subclasses: dict[str, list[str]] = {}

        for el in self._all:
            if el.tag == 'AttrOrParam':
                parent = el.ref('AttrParent')
                if parent:
                    self._children.setdefault(parent, []).append(el)
            elif el.tag == 'EnumNode':
                parent = el.ref('ParentNode')
                if parent:
                    self._enum_children.setdefault(parent, []).append(el)
                enum_type = el.ref('EnumType')
                if enum_type:
                    self._enum_top[enum_type] = el
            elif el.tag == 'AxisSpec':
                coord = el.ref('CoordType')
                if coord:
                    self._axes[coord] = self._axes.get(coord, 0) + 1
            elif el.tag == 'BaseClass':
                role, cls = el.ref('CRT'), el.ref('BaseClass')
                if role and cls:
                    self._role_classes.setdefault(role, []).append(cls)
            elif el.tag == 'Role':
                assoc = el.ref('Association')
                if assoc:
                    self._roles_of_assoc.setdefault(assoc, []).append(el)
            elif el.tag == 'Class':
                sup = el.ref('Super')
                if sup and el.tid:
                    self._subclasses.setdefault(sup, []).append(el.tid)

        for group in (self._children, self._enum_children):
            for items in group.values():
                items.sort(key=lambda e: e.order('AttrParent') or e.order('ParentNode'))
        for items in self._roles_of_assoc.values():
            items.sort(key=lambda e: e.order('Association'))

    # ------------------------------------------------------------ models

    def model_names(self) -> list[str]:
        return [
            el.tid for el in self._all
            if el.tag == 'Model' and el.tid and el.tid not in PREDEFINED_MODELS
        ]

    def describe(self, model_name: str | None = None) -> dict[str, Any]:
        """The model as the editor and the checker see it.

        Without a name, the last model in the file is described: ili2c writes
        imported models first, so the last one is the one that was compiled.
        """
        names = self.model_names()
        if not names:
            raise ValueError('The compiled metamodel contains no model')
        name = model_name or names[-1]
        if name not in names:
            raise ValueError(f'Model {name!r} is not in this compilation ({", ".join(names)})')
        head = self._by_tid[name]

        classes: list[dict[str, Any]] = []
        for el in self._all:
            if el.tag != 'Class' or not el.tid or not el.tid.startswith(name + '.'):
                continue
            kind = (el.text('Kind') or 'Class').lower()
            if kind not in ('class', 'structure'):
                continue
            classes.append(self._describe_class(el))

        return {
            'name': name,
            'ili_version': head.text('iliVersion') or '',
            'version': head.text('Version') or '',
            'issuer': head.text('At') or '',
            'imports': [n for n in names if n != name],
            'classes': classes,
        }

    # ------------------------------------------------------------ classes

    def _supers(self, tid: str) -> list[str]:
        """The classes `tid` extends, nearest first."""
        out: list[str] = []
        seen = {tid}
        sup = self._by_tid[tid].ref('Super') if tid in self._by_tid else None
        while sup and sup in self._by_tid and sup not in seen:
            out.append(sup)
            seen.add(sup)
            sup = self._by_tid[sup].ref('Super')
        return out

    def _descendants(self, tid: str) -> list[str]:
        out: list[str] = []
        stack = list(self._subclasses.get(tid, []))
        while stack:
            sub = stack.pop(0)
            if sub in out:
                continue
            out.append(sub)
            stack.extend(self._subclasses.get(sub, []))
        return out

    def _describe_class(self, el: _Element) -> dict[str, Any]:
        assert el.tid
        topic = el.ref('ElementInPackage') or ''
        kind = (el.text('Kind') or 'Class').lower()
        supers = self._supers(el.tid)
        # Inherited attributes first, in the order of the hierarchy, as INTERLIS
        # writes them. An attribute keeps the qualified name of the class that
        # defines it: that is the name ili2db records it under.
        attributes: list[dict[str, Any]] = []
        for owner in [*reversed(supers), el.tid]:
            for a in self._children.get(owner, []):
                attr = self._describe_attribute(a)
                if owner != el.tid:
                    attr['inherited_from'] = owner
                attributes.append(attr)
        roles = self._roles_from(el.tid)
        own_roles = {r['name'] for r in roles}
        for owner in supers:
            for role in self._roles_from(owner):
                if role['name'] not in own_roles:
                    roles.append(dict(role, inherited_from=owner))
                    own_roles.add(role['name'])

        # What keeps this class from being a TARGET class: writing an object of a
        # class in a hierarchy would need ili2db's type column. As a source class
        # inheritance is fine (the store reads the hierarchy). Stated per class so
        # the editor can say so before anything is run.
        unsupported: list[str] = []
        if el.ref('Super'):
            unsupported.append('extends another class')
        if self._subclasses.get(el.tid):
            unsupported.append('is extended by other classes')
        if el.flag('Abstract'):
            unsupported.append('is abstract')

        return {
            'qname': el.tid,
            'name': el.text('Name') or el.tid.rsplit('.', 1)[-1],
            'topic': topic,
            'kind': kind,
            'abstract': el.flag('Abstract'),
            'extends': supers[0] if supers else None,
            'subclasses': self._descendants(el.tid),
            'attributes': attributes,
            'roles': roles,
            'unsupported': unsupported,
        }

    def _describe_attribute(self, el: _Element) -> dict[str, Any]:
        assert el.tid
        type_info = self._describe_type(el.ref('Type'))
        return {
            'name': el.text('Name') or el.tid.rsplit('.', 1)[-1],
            'qname': el.tid,
            'mandatory': bool(type_info.pop('mandatory', False)),
            'type': type_info,
        }

    def _roles_from(self, class_tid: str) -> list[dict[str, Any]]:
        """The roles by which an object of this class reaches another object.

        In `ASSOCIATION = a -- {1} A; b -- {0..*} B; END;` an A reaches its Bs
        through role `b`. So the roles *of* a class are the opposite ends of the
        associations it takes part in.
        """
        out: list[dict[str, Any]] = []
        for assoc_tid, roles in self._roles_of_assoc.items():
            assoc = self._by_tid.get(assoc_tid)
            if assoc is None or len(roles) != 2:
                continue
            has_attributes = bool(self._children.get(assoc_tid))
            for mine, other in ((roles[0], roles[1]), (roles[1], roles[0])):
                if class_tid not in self._role_classes.get(mine.tid or '', []):
                    continue
                targets = self._role_classes.get(other.tid or '', [])
                if not targets:
                    continue
                low, high = self._multiplicity(other)
                out.append({
                    'name': other.text('Name') or '',
                    'qname': other.tid,
                    'association': assoc_tid,
                    'target': targets[0],
                    'min': low,
                    'max': high,
                    'via': mine.text('Name') or '',
                    'association_has_attributes': has_attributes,
                })
        return out

    @staticmethod
    def _multiplicity(role: _Element) -> tuple[int, int | None]:
        low, high = 0, None
        for node in role.node.iter(f'{{{IMD_NS}}}Multiplicity'):
            lo = node.find(f'{{{IMD_NS}}}Min')
            hi = node.find(f'{{{IMD_NS}}}Max')
            if lo is not None and lo.text is not None:
                low = int(lo.text)
                high = int(hi.text) if hi is not None and hi.text is not None else None
                break
        return low, high

    # -------------------------------------------------------------- types

    def _chain(self, tid: str | None) -> list[_Element]:
        """A type and everything it extends, nearest first."""
        chain: list[_Element] = []
        seen: set[str] = set()
        while tid and tid in self._by_tid and tid not in seen:
            seen.add(tid)
            el = self._by_tid[tid]
            chain.append(el)
            tid = el.ref('Super')
        return chain

    def _describe_type(self, tid: str | None) -> dict[str, Any]:
        chain = self._chain(tid)
        if not chain:
            return {'kind': 'unknown', 'label': 'unknown'}

        first = chain[0]
        # MANDATORY is a property of the use, so the nearest definition decides.
        info: dict[str, Any] = {'mandatory': first.flag('Mandatory')}
        # A named domain is worth showing: "Status" says more than "enumeration".
        for el in chain:
            if el.tid and not el.tid.endswith('.TYPE'):
                info['domain'] = el.tid
                break

        def first_text(name: str) -> str | None:
            for el in chain:
                value = el.text(name)
                if value is not None:
                    return value
            return None

        tag = first.tag
        if tag == 'Class' and first.tid in MULTILINGUAL:
            # ili2db expands a multilingual text into one column per language plus
            # one for the text without a language; read, it is a text.
            info.update(kind='text', multiline='MText' in first.tid, max_length=None, multilingual=True,
                        label=f'{first.text("Name")} (read as text)')
        elif tag == 'Class':
            info.update(kind='structure', struct=first.tid, label=f'STRUCTURE {first.text("Name")}')
        elif tag == 'TextType':
            length = first_text('MaxLength')
            multiline = (first_text('Kind') or '').lower() == 'mtext'
            info.update(kind='text', multiline=multiline,
                        max_length=int(length) if length else None,
                        label=('MTEXT' if multiline else 'TEXT') + (f'*{length}' if length else ''))
        elif tag == 'NumType':
            low, high = first_text('Min'), first_text('Max')
            unit_tid = next((el.ref('Unit') for el in chain if el.ref('Unit')), None)
            unit = self._by_tid[unit_tid].text('Name') if unit_tid in self._by_tid else None
            decimals = len(low.split('.', 1)[1]) if low and '.' in low else 0
            info.update(kind='numeric', min=low, max=high, unit=unit, decimals=decimals,
                        label=(f'{low} .. {high}' if low is not None else 'NUMERIC')
                        + (f' [{unit}]' if unit else ''))
        elif tag == 'EnumType':
            tids = [el.tid for el in chain]
            if 'INTERLIS.BOOLEAN' in tids:
                info.update(kind='boolean', label='BOOLEAN')
            else:
                values = self._enum_values(chain)
                info.update(kind='enum', values=values,
                            label='(' + ', '.join(values[:4]) + (', …' if len(values) > 4 else '') + ')')
        elif tag == 'FormattedType':
            tids = [el.tid for el in chain]
            if 'INTERLIS.XMLDateTime' in tids:
                info.update(kind='datetime', label='XMLDateTime')
            elif 'INTERLIS.XMLTime' in tids:
                info.update(kind='time', label='XMLTime')
            elif 'INTERLIS.XMLDate' in tids:
                info.update(kind='date', label='XMLDate')
            else:
                info.update(kind='text', max_length=None, multiline=False,
                            label=f'FORMAT {first_text("Format") or ""}'.strip())
        elif tag == 'CoordType':
            multi = any(el.flag('Multi') for el in chain)
            dims = next((self._axes[el.tid] for el in chain if el.tid in self._axes), 2)
            info.update(kind='multicoord' if multi else 'coord', dimensions=dims,
                        label=('MULTICOORD' if multi else 'COORD') + (' 3D' if dims == 3 else ''))
        elif tag == 'LineType':
            raw = (first_text('Kind') or 'Polyline').lower()
            multi = any(el.flag('Multi') for el in chain)
            base = {'polyline': 'polyline', 'directedpolyline': 'polyline',
                    'surface': 'surface', 'area': 'area'}.get(raw, 'polyline')
            info.update(kind=('multi' + base) if multi else base,
                        label=('MULTI' if multi else '') + base.upper())
        elif tag == 'MultiValue':
            # IlisMeta16 writes every attribute of a structure type as a MultiValue;
            # its multiplicity tells a single structure (max 1) from a BAG or LIST.
            base = self._describe_type(first.ref('BaseType'))
            base.pop('mandatory', None)
            _, high = self._multiplicity(first)
            ordered = first.flag('Ordered')
            if base.get('multilingual'):
                info.update({k: v for k, v in base.items() if k != 'domain'})
            elif high == 1:
                info.update(kind='structure', struct=base.get('struct'),
                            label=base.get('label', 'STRUCTURE'))
            else:
                info.update(kind='bag', of=base, struct=base.get('struct'), ordered=ordered,
                            label=f'{"LIST" if ordered else "BAG"} OF {base.get("label", "")}')
        elif tag == 'ReferenceType':
            info.update(kind='reference', label='REFERENCE TO')
        elif tag == 'BlackboxType':
            info.update(kind='blackbox', label='BLACKBOX')
        else:
            info.update(kind='unknown', label=tag)
        return info

    def _enum_values(self, chain: list[_Element]) -> list[str]:
        """The leaves of the enumeration tree, as the dotted names a transfer uses."""
        for el in chain:
            top = self._enum_top.get(el.tid or '')
            if top is None or not top.tid:
                continue
            values: list[str] = []

            def walk(node_tid: str, prefix: str) -> None:
                for child in self._enum_children.get(node_tid, []):
                    name = child.text('Name') or ''
                    path = f'{prefix}.{name}' if prefix else name
                    if child.tid and self._enum_children.get(child.tid):
                        walk(child.tid, path)
                    else:
                        values.append(path)

            walk(top.tid, '')
            if values:
                return values
        return []


def describe_model(imd_path: Path | str, model_name: str | None = None) -> dict[str, Any]:
    return ModelSet(imd_path).describe(model_name)


# ---------------------------------------------------------------- lookups


class ModelIndex:
    """Fast lookups over one described model."""

    def __init__(self, description: dict[str, Any]) -> None:
        self.description = description
        self.name: str = description['name']
        self.classes: dict[str, dict[str, Any]] = {c['qname']: c for c in description['classes']}

    def find_class(self, ref: str) -> dict[str, Any] | None:
        """A class by its qualified name, or by a unique unqualified tail of it."""
        if ref in self.classes:
            return self.classes[ref]
        matches = [c for q, c in self.classes.items() if q.endswith('.' + ref)]
        return matches[0] if len(matches) == 1 else None

    @staticmethod
    def attribute(cls: dict[str, Any], name: str) -> dict[str, Any] | None:
        for attr in cls['attributes']:
            if attr['name'] == name:
                return attr
        return None

    @staticmethod
    def role(cls: dict[str, Any], name: str) -> dict[str, Any] | None:
        for role in cls['roles']:
            if role['name'] == name:
                return role
        return None
