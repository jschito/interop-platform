"""The working store: a GeoPackage whose tables ili2db derived from a model.

The semantic transformation does not read or write transfer files itself. On
both sides stands the one-to-one processor — ili2db — which derives a table
layout from the compiled model and moves data between that layout and XTF/ITF
without changing its structure:

    source.xtf --ili2gpkg--> source store ==UMLT==> target store --ili2gpkg--> target.xtf

This is the architecture of the mdWFS prototype (Staub 2009, ch. 5.4), with
ili2gpkg and a file in place of ili2ora and an Oracle schema. Leaving the
transfer syntax to ili2db is also what makes INTERLIS 1 (ITF), INTERLIS 2.3 and
2.4 and INTERLIS-GML come for free: none of them is parsed here.

How a class or an attribute is called in SQL is not guessed. ili2db records its
own mapping in the T_ILI2DB_* tables, and this module only ever looks names up
there.
"""

from __future__ import annotations

import sqlite3
import struct
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from shapely import from_wkb, to_wkb
from shapely.geometry.base import BaseGeometry

# Beyond this a teaching dataset has become a production one, and an in-memory
# transformation is the wrong tool; the limit keeps one job from eating the worker.
MAX_OBJECTS = 250_000


class StoreError(Exception):
    pass


# ------------------------------------------------------- GeoPackage geometry

_ENVELOPE_BYTES = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}


def decode_geometry(blob: bytes | None) -> BaseGeometry | None:
    """GeoPackage binary (header + WKB) -> geometry."""
    if not blob:
        return None
    if blob[:2] != b'GP':
        raise StoreError('Not a GeoPackage geometry')
    flags = blob[3]
    if flags & 0b00010000:  # the "empty geometry" flag
        return None
    offset = 8 + _ENVELOPE_BYTES.get((flags >> 1) & 0b111, 0)
    geom = from_wkb(bytes(blob[offset:]))
    return None if geom is None or geom.is_empty else geom


def encode_geometry(geom: BaseGeometry, srid: int, *, with_z: bool = False) -> bytes:
    """Geometry -> GeoPackage binary, little-endian, with an XY envelope.

    The third ordinate is written only for a column declared with Z (a COORD
    with three axes in the model) — and then only if the geometry has one.
    """
    minx, miny, maxx, maxy = geom.bounds
    header = b'GP' + bytes([0, 0b00000011]) + struct.pack('<i', srid)
    envelope = struct.pack('<dddd', minx, maxx, miny, maxy)
    dimension = 3 if with_z and geom.has_z else 2
    return header + envelope + to_wkb(geom, byte_order=1, flavor='iso', output_dimension=dimension)


# ----------------------------------------------------------------- objects


@dataclass(eq=False)
class Obj:
    """One object of a class, as read from (or about to be written to) a store."""

    cls: str
    t_id: int
    tid: str | None
    values: dict[str, Any] = field(default_factory=dict)

    @property
    def label(self) -> str:
        return self.tid if self.tid not in (None, '') else str(self.t_id)


@dataclass
class _Column:
    sql: str
    geometry: bool = False
    srid: int = 0
    with_z: bool = False
    table: str = ''          # the table that holds the column (another one in a hierarchy)


@dataclass
class _StructAttr:
    """An attribute whose value is a structure or a BAG/LIST of structures."""

    struct: str              # qualified name of the structure
    table: str               # the structure's table
    fk: str                  # its column pointing back to the owner
    many: bool               # BAG/LIST (a list) or a single structure


@dataclass
class _ClassTable:
    qname: str
    table: str
    columns: dict[str, _Column]
    has_tid: bool
    # A class in a hierarchy shares the table of its base class (ili2db's default,
    # smart1Inheritance): its rows are those whose T_Type names it or a subclass.
    types: list[str] | None = None
    own_type: str | None = None
    joins: list[str] = field(default_factory=list)
    structs: dict[str, _StructAttr] = field(default_factory=dict)
    has_seq: bool = False


@dataclass
class _Link:
    """Where the reference behind a role is stored."""

    # here:  a foreign key in the table of the class that owns the role
    # there: a foreign key in the table of the role's target class
    # table: an association table with one foreign key per role
    kind: str
    table: str
    column: str
    other_column: str = ''


def _q(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


class Store:
    def __init__(self, path: Path | str, model: dict[str, Any], *, writable: bool = False) -> None:
        self.path = Path(path)
        if not self.path.is_file():
            raise StoreError(f'Working store {self.path.name} does not exist')
        mode = 'rw' if writable else 'ro'
        self.db = sqlite3.connect(f'{self.path.as_uri()}?mode={mode}', uri=True)
        self.model = model
        self._classes: dict[str, _ClassTable] = {}
        self._structs: dict[str, _ClassTable] = {}
        self._links: dict[tuple[str, str], _Link | None] = {}
        self._cache: dict[str, list[Obj]] = {}
        self._by_id: dict[str, dict[int, Obj]] = {}
        self._struct_rows: dict[str, dict[int, Obj]] = {}
        self._loaded = 0
        self._next_id = 0
        self._read_mapping()

    def close(self) -> None:
        self.db.close()

    # ------------------------------------------------------ ili2db mapping

    def _rows(self, sql: str, args: Iterable[Any] = ()) -> list[tuple]:
        try:
            return self.db.execute(sql, tuple(args)).fetchall()
        except sqlite3.Error as exc:
            raise StoreError(f'{self.path.name}: {exc}') from exc

    def _read_mapping(self) -> None:
        try:
            class_tables = {ili.lower(): (ili, sql) for ili, sql in
                            self._rows('SELECT IliName, SqlName FROM T_ILI2DB_CLASSNAME')}
            attr_rows = self._rows('SELECT IliName, SqlName, ColOwner, Target FROM T_ILI2DB_ATTRNAME')
        except StoreError as exc:
            raise StoreError(
                f'{self.path.name} was not created by ili2db (no T_ILI2DB_* tables): {exc}'
            ) from exc
        self._class_tables = {ili: sql for ili, sql in class_tables.values()}
        self._attr_rows = attr_rows
        self._geometry = {(t.lower(), c.lower()): (srid, z == 1) for t, c, srid, z in
                          self._rows('SELECT table_name, column_name, srs_id, z FROM gpkg_geometry_columns')}
        self._tables = {r[0].lower(): r[0] for r in
                        self._rows("SELECT name FROM sqlite_master WHERE type = 'table'")}
        try:
            self._inherits = {this: base for this, base in
                              self._rows('SELECT thisClass, baseClass FROM T_ILI2DB_INHERITANCE') if base}
        except StoreError:
            self._inherits = {}
        self._type_to_class = {sql.lower(): ili for ili, sql in self._class_tables.items()}

        by_qname = {c['qname']: c for c in self.model['classes']}
        for cls in self.model['classes']:
            info = self._layout(cls, by_qname)
            if info is None:
                continue
            (self._classes if cls['kind'] == 'class' else self._structs)[cls['qname']] = info

    def _table_columns(self, table: str) -> dict[str, str]:
        return {r[1].lower(): r[1] for r in self._rows(f'PRAGMA table_info({_q(table)})')}

    def _layout(self, cls: dict[str, Any], by_qname: dict[str, dict[str, Any]]) -> _ClassTable | None:
        """Where the objects of a class (or the elements of a structure) are stored."""
        chain = [cls['qname']]
        while chain[-1] in self._inherits and len(chain) < 20:
            chain.append(self._inherits[chain[-1]])
        tables = []
        for qname in chain:
            sql = self._class_tables.get(qname)
            if sql and sql.lower() in self._tables and self._tables[sql.lower()] not in tables:
                tables.append(self._tables[sql.lower()])
        if not tables:
            return None
        root = tables[-1]
        table_columns = {t.lower(): self._table_columns(t) for t in tables}
        root_columns = table_columns[root.lower()]

        types = own_type = None
        if 't_type' in root_columns:
            family = [cls['qname'], *cls.get('subclasses', [])]
            types = [self._class_tables[q] for q in family if q in self._class_tables]
            own_type = self._class_tables.get(cls['qname'])

        columns: dict[str, _Column] = {}
        structs: dict[str, _StructAttr] = {}
        lowered = {t.lower() for t in tables}
        for attr in cls['attributes']:
            kind = attr['type'].get('kind')
            if kind in ('structure', 'bag') and attr['type'].get('struct'):
                row = next(((s, owner) for ili, s, owner, target in self._attr_rows
                            if ili == attr['qname'] and (target or '').lower() in lowered), None)
                if row and row[1].lower() in self._tables:
                    structs[attr['name']] = _StructAttr(attr['type']['struct'], self._tables[row[1].lower()],
                                                        row[0], kind == 'bag')
                continue
            row = next(((s, owner) for ili, s, owner, _ in self._attr_rows
                        if ili == attr['qname'] and owner.lower() in lowered), None)
            if row is None:
                continue
            sql, owner = row
            existing = table_columns[owner.lower()]
            if sql.lower() not in existing:
                continue
            key = (owner.lower(), sql.lower())
            srid, with_z = self._geometry.get(key, (0, False))
            columns[attr['name']] = _Column(existing[sql.lower()], key in self._geometry, srid, with_z,
                                            self._tables[owner.lower()])
        joins = [t for t in tables if t != root and any(c.table == t for c in columns.values())]
        return _ClassTable(cls['qname'], root, columns, 't_ili_tid' in root_columns, types, own_type,
                           joins, structs, 't_seq' in root_columns)

    def has_class(self, qname: str) -> bool:
        return qname in self._classes

    def table_of(self, qname: str) -> str:
        return self._classes[qname].table

    def _link(self, cls: dict[str, Any], role: dict[str, Any]) -> _Link | None:
        key = (cls['qname'], role['name'])
        if key in self._links:
            return self._links[key]
        mine = self._classes.get(cls['qname'])
        target = self._classes.get(role['target'])
        link: _Link | None = None
        if mine is not None and target is not None:
            role_ili = role['qname']
            via_ili = f'{role["association"]}.{role["via"]}'
            assoc_table = self._class_tables.get(role['association'])
            for ili, sql, owner, _ in self._attr_rows:
                if ili == role_ili and owner.lower() == mine.table.lower():
                    link = _Link('here', mine.table, sql)
                elif ili == via_ili and owner.lower() == target.table.lower() and link is None:
                    link = _Link('there', target.table, sql)
            if link is None and assoc_table is not None:
                cols = {ili: sql for ili, sql, owner, _ in self._attr_rows
                        if owner.lower() == assoc_table.lower()}
                if role_ili in cols and via_ili in cols:
                    link = _Link('table', assoc_table, cols[via_ili], cols[role_ili])
        self._links[key] = link
        return link

    # --------------------------------------------------------------- read

    def _select(self, info: _ClassTable, where: str = '', args: Iterable[Any] = ()) -> tuple[list[str], list[tuple]]:
        names = list(info.columns)
        select = ['r.T_Id', 'r.T_Ili_Tid' if info.has_tid else 'NULL',
                  'r.T_Type' if info.types is not None else 'NULL']
        aliases = {info.table: 'r', **{t: f'j{i}' for i, t in enumerate(info.joins)}}
        select += [f'{aliases[info.columns[n].table or info.table]}.{_q(info.columns[n].sql)}' for n in names]
        sql = f'SELECT {", ".join(select)} FROM {_q(info.table)} r'
        for t in info.joins:
            sql += f' LEFT JOIN {_q(t)} {aliases[t]} ON {aliases[t]}.T_Id = r.T_Id'
        conditions, params = [], list(args)
        if info.types is not None:
            conditions.append(f'r.T_Type IN ({", ".join("?" * len(info.types))})')
            params = [*info.types, *params]
        if where:
            conditions.append(where)
        if conditions:
            sql += ' WHERE ' + ' AND '.join(conditions)
        sql += ' ORDER BY ' + ('r.T_Seq, r.T_Id' if info.has_seq else 'r.T_Id')
        return names, self._rows(sql, params)

    def _guard(self, more: int) -> None:
        self._loaded += more
        if self._loaded > MAX_OBJECTS:
            raise StoreError(
                f'The dataset holds more than {MAX_OBJECTS:,} objects — too many for this service'
            )

    def _make(self, info: _ClassTable, names: list[str], row: tuple) -> Obj:
        values: dict[str, Any] = {}
        for name, raw in zip(names, row[3:]):
            values[name] = decode_geometry(raw) if info.columns[name].geometry else raw
        # The object's own class: in a hierarchy, the one its T_Type names.
        actual = self._type_to_class.get((row[2] or '').lower(), info.qname) if row[2] else info.qname
        return Obj(actual, row[0], row[1], values)

    def _elements(self, struct: str) -> dict[int, Obj]:
        """Every element of a structure (all its rows), each read once."""
        if struct in self._struct_rows:
            return self._struct_rows[struct]
        info = self._structs.get(struct)
        if info is None:
            self._struct_rows[struct] = {}
            return {}
        names, rows = self._select(info)
        self._guard(len(rows))
        elements = {row[0]: self._make(info, names, row) for row in rows}
        self._struct_rows[struct] = elements
        for attr, sa in info.structs.items():  # structures inside structures
            self._attach(info, list(elements.values()), attr, sa)
        return elements

    def _attach(self, info: _ClassTable, owners: list[Obj], attr: str, sa: _StructAttr) -> None:
        """Fill `attr` of every owner with its element(s), in the order of the transfer."""
        elements = self._elements(sa.struct)
        by_owner: dict[int, list[Obj]] = {}
        if elements:
            seq = 'T_Seq, ' if 't_seq' in self._table_columns(sa.table) else ''
            for t_id, owner in self._rows(f'SELECT T_Id, {_q(sa.fk)} FROM {_q(sa.table)} '
                                          f'WHERE {_q(sa.fk)} IS NOT NULL ORDER BY {seq}T_Id'):
                if t_id in elements:
                    by_owner.setdefault(owner, []).append(elements[t_id])
        for obj in owners:
            found = by_owner.get(obj.t_id, [])
            obj.values[attr] = found if sa.many else (found[0] if found else None)

    def objects(self, qname: str) -> list[Obj]:
        """The objects of a class — in a hierarchy including those of its subclasses."""
        if qname in self._cache:
            return self._cache[qname]
        info = self._classes.get(qname)
        if info is None:
            if qname in self._structs:
                out = list(self._elements(qname).values())
                self._cache[qname] = out
                self._by_id[qname] = {o.t_id: o for o in out}
                return out
            raise StoreError(f'The working store has no table for the class {qname}')
        # Objects already read for a class of the same table are reused, so that
        # one source object is one Python object whichever pin reads it.
        names, rows = self._select(info)
        known: dict[int, Obj] = {}
        for other, objs in self._by_id.items():
            if other in self._classes and self._classes[other].table == info.table:
                known.update(objs)
        out = []
        fresh = 0
        for row in rows:
            obj = known.get(row[0])
            if obj is None:
                obj = self._make(info, names, row)
                fresh += 1
            else:
                # read before through its base class: add what the subclass adds
                more = self._make(info, names, row).values
                for name, value in more.items():
                    obj.values.setdefault(name, value)
            out.append(obj)
        self._guard(fresh)
        for attr, sa in info.structs.items():
            pending = [o for o in out if attr not in o.values]
            if pending:
                self._attach(info, pending, attr, sa)
        self._cache[qname] = out
        self._by_id[qname] = {o.t_id: o for o in out}
        return out

    def navigate(self, cls: dict[str, Any], obj: Obj, role: dict[str, Any]) -> list[Obj]:
        """The objects `obj` reaches through `role`."""
        if role.get('attribute'):
            # A BAG of structures used like a role: each element is a partner.
            value = obj.values.get(role['attribute'])
            if isinstance(value, list):
                return list(value)
            return [value] if isinstance(value, Obj) else []
        link = self._link(cls, role)
        if link is None:
            return []
        self.objects(role['target'])
        targets = self._by_id[role['target']]
        if link.kind == 'here':
            mine = self._classes[cls['qname']]
            row = self._rows(f'SELECT {_q(link.column)} FROM {_q(mine.table)} WHERE T_Id = ?',
                             (obj.t_id,))
            ids = [row[0][0]] if row and row[0][0] is not None else []
        elif link.kind == 'there':
            ids = [r[0] for r in self._rows(
                f'SELECT T_Id FROM {_q(link.table)} WHERE {_q(link.column)} = ? ORDER BY T_Id',
                (obj.t_id,))]
        else:
            ids = [r[0] for r in self._rows(
                f'SELECT {_q(link.other_column)} FROM {_q(link.table)} WHERE {_q(link.column)} = ?',
                (obj.t_id,))]
        return [targets[i] for i in ids if i in targets]

    def count(self, qname: str) -> int:
        """The objects of exactly this class (in a hierarchy: not those of its subclasses)."""
        info = self._classes.get(qname)
        if info is None:
            return 0
        if info.own_type is not None:
            return self._rows(f'SELECT count(*) FROM {_q(info.table)} WHERE T_Type = ?',
                              (info.own_type,))[0][0]
        return self._rows(f'SELECT count(*) FROM {_q(info.table)}')[0][0]

    # -------------------------------------------------------------- write

    def insert(self, qname: str, tid: str | None, values: dict[str, Any]) -> int:
        info = self._classes.get(qname)
        if info is None:
            raise StoreError(f'The working store has no table for the class {qname}')
        self._next_id += 1
        t_id = self._next_id
        columns, params = ['T_Id'], [t_id]
        if info.has_tid:
            columns.append('T_Ili_Tid')
            params.append(tid)
        for name, value in values.items():
            column = info.columns.get(name)
            if column is None or value is None:
                continue
            columns.append(_q(column.sql))
            if column.geometry:
                params.append(encode_geometry(value, column.srid, with_z=column.with_z))
            elif isinstance(value, bool):
                params.append(1 if value else 0)
            else:
                params.append(value)
        try:
            self.db.execute(
                f'INSERT INTO {_q(info.table)} ({", ".join(columns)}) '
                f'VALUES ({", ".join("?" * len(params))})', params)
        except sqlite3.Error as exc:
            raise StoreError(f'Could not write a {qname.rsplit(".", 1)[-1]}: {exc}') from exc
        return t_id

    def connect(self, cls: dict[str, Any], t_id: int, role: dict[str, Any], target_id: int) -> bool:
        """Store the reference `object(t_id) --role--> object(target_id)`."""
        link = self._link(cls, role)
        if link is None:
            return False
        if link.kind == 'here':
            self.db.execute(f'UPDATE {_q(link.table)} SET {_q(link.column)} = ? WHERE T_Id = ?',
                            (target_id, t_id))
        elif link.kind == 'there':
            self.db.execute(f'UPDATE {_q(link.table)} SET {_q(link.column)} = ? WHERE T_Id = ?',
                            (t_id, target_id))
        else:
            self._next_id += 1
            self.db.execute(
                f'INSERT INTO {_q(link.table)} (T_Id, {_q(link.column)}, {_q(link.other_column)}) '
                'VALUES (?, ?, ?)', (self._next_id, t_id, target_id))
        return True

    def link_capacity(self, cls: dict[str, Any], role: dict[str, Any]) -> str | None:
        """'here', 'there' or 'table' — or None when the store cannot hold the role."""
        link = self._link(cls, role)
        return link.kind if link else None

    def commit(self) -> None:
        self.db.commit()

    def layout(self, qname: str) -> tuple[str, list[tuple[str, str, bool]]]:
        """The table of a class and its attribute columns: (SQL name, attribute name, geometry?)."""
        info = self._classes.get(qname)
        if info is None:
            raise StoreError(f'The working store has no table for the class {qname}')
        return info.table, [(c.sql, name, c.geometry) for name, c in info.columns.items()]

    def writable_attributes(self, qname: str) -> set[str]:
        info = self._classes.get(qname)
        return set(info.columns) if info else set()
