"""The ordinary WFS that serves a transformation result.

"Each successful DoTransform creates a new, ordinary WFS instance that serves
the transformed data. The mdWFS needs a model-aware client; the WFS instance it
creates is a plain WFS, and that one any existing client can read."

This module is that plain WFS: GetCapabilities, DescribeFeatureType and
GetFeature (WFS 2.0.0, GML 3.2) over the target working store. Nothing in its
answers mentions UMLT or the source model — which is the point: the consumer of
transformed data needs to know neither.

It is deliberately small. No filter encoding, no transactions, no paging beyond
COUNT/STARTINDEX: enough for a client to list the feature types, read their
schema and fetch the features, which is what the lecture claims of it.

Two encodings of the same result exist side by side and are not the same thing:

  * this WFS answers in GML *simple features*: one flat feature type per class;
  * the download `target.gml` is INTERLIS-GML (eCH-0118), written by ili2db
    from the model's own encoding rules, with baskets and the model's namespace.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any
from xml.sax.saxutils import escape, quoteattr

from shapely.geometry import (
    LineString,
    MultiLineString,
    MultiPoint,
    MultiPolygon,
    Point,
    Polygon,
    mapping as geojson_mapping,
)
from shapely.geometry.base import BaseGeometry

from app.services.umlt.model import GEOMETRY_KINDS
from app.services.umlt.store import Obj, Store


def _plain(value: Any) -> Any:
    """A structure (or a BAG of structures) as plain JSON values; geometry left out."""
    if isinstance(value, Obj):
        return {k: _plain(v) for k, v in value.values.items()
                if v is not None and not isinstance(v, BaseGeometry)}
    if isinstance(value, list):
        return [_plain(v) for v in value]
    return value

WFS_VERSION = '2.0.0'
GML_FORMAT = 'application/gml+xml; version=3.2'
JSON_FORMAT = 'application/json'
DEFAULT_COUNT = 1000
MAX_COUNT = 5000


class WfsError(Exception):
    def __init__(self, code: str, message: str, locator: str | None = None, status: int = 400) -> None:
        super().__init__(message)
        self.code, self.message, self.locator, self.status = code, message, locator, status


def exception_report(error: WfsError) -> str:
    locator = f' locator={quoteattr(error.locator)}' if error.locator else ''
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<ows:ExceptionReport xmlns:ows="http://www.opengis.net/ows/1.1" version="2.0.0">\n'
        f'  <ows:Exception exceptionCode={quoteattr(error.code)}{locator}>\n'
        f'    <ows:ExceptionText>{escape(error.message)}</ows:ExceptionText>\n'
        '  </ows:Exception>\n'
        '</ows:ExceptionReport>\n'
    )


def namespace(model_name: str) -> str:
    return f'http://interop.shackdata.com/mdwfs/{model_name}'


class ResultWfs:
    def __init__(self, store: Store, model: dict[str, Any], *, title: str, endpoint: str,
                 srid: int) -> None:
        self.store = store
        self.model = model
        self.title = title
        self.endpoint = endpoint
        self.srid = srid
        self.ns = namespace(model['name'])
        self.types = {c['name']: c for c in model['classes']
                      if c['kind'] == 'class' and store.has_class(c['qname'])}

    # ------------------------------------------------------------ helpers

    def _srs(self) -> str:
        return f'urn:ogc:def:crs:EPSG::{self.srid}'

    def _type(self, name: str | None) -> dict[str, Any]:
        if not name:
            raise WfsError('MissingParameterValue', 'TYPENAMES is required', 'TYPENAMES')
        local = name.split(':')[-1]
        if local not in self.types:
            raise WfsError('InvalidParameterValue',
                           f'Unknown feature type {name!r}. Offered: {", ".join(self.types)}',
                           'TYPENAMES')
        return self.types[local]

    def _bounds(self) -> tuple[float, float, float, float] | None:
        box: list[float] | None = None
        for cls in self.types.values():
            for obj in self.store.objects(cls['qname']):
                for value in obj.values.values():
                    if isinstance(value, BaseGeometry):
                        b = value.bounds
                        box = list(b) if box is None else [min(box[0], b[0]), min(box[1], b[1]),
                                                            max(box[2], b[2]), max(box[3], b[3])]
        return tuple(box) if box else None  # type: ignore[return-value]

    # -------------------------------------------------------- operations

    def capabilities(self) -> str:
        url = escape(self.endpoint)
        feature_types = []
        for name, cls in self.types.items():
            count = self.store.count(cls['qname'])
            feature_types.append(
                '    <wfs:FeatureType>\n'
                f'      <wfs:Name>app:{name}</wfs:Name>\n'
                f'      <wfs:Title>{escape(name)}</wfs:Title>\n'
                f'      <wfs:Abstract>{escape(cls["qname"])} — {count} objects</wfs:Abstract>\n'
                f'      <wfs:DefaultCRS>{self._srs()}</wfs:DefaultCRS>\n'
                '      <wfs:OutputFormats>\n'
                f'        <wfs:Format>{GML_FORMAT}</wfs:Format>\n'
                f'        <wfs:Format>{JSON_FORMAT}</wfs:Format>\n'
                '      </wfs:OutputFormats>\n'
                '    </wfs:FeatureType>'
            )
        operations = '\n'.join(
            f'    <ows:Operation name="{op}">\n'
            f'      <ows:DCP><ows:HTTP><ows:Get xlink:href="{url}"/></ows:HTTP></ows:DCP>\n'
            '    </ows:Operation>'
            for op in ('GetCapabilities', 'DescribeFeatureType', 'GetFeature')
        )
        return (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<wfs:WFS_Capabilities version="2.0.0"\n'
            '    xmlns:wfs="http://www.opengis.net/wfs/2.0"\n'
            '    xmlns:ows="http://www.opengis.net/ows/1.1"\n'
            '    xmlns:xlink="http://www.w3.org/1999/xlink"\n'
            f'    xmlns:app={quoteattr(self.ns)}>\n'
            '  <ows:ServiceIdentification>\n'
            f'    <ows:Title>{escape(self.title)}</ows:Title>\n'
            f'    <ows:Abstract>Data transformed into the model {escape(self.model["name"])} '
            'by a semantic transformation (UMLT), served as an ordinary WFS.</ows:Abstract>\n'
            '    <ows:ServiceType>WFS</ows:ServiceType>\n'
            '    <ows:ServiceTypeVersion>2.0.0</ows:ServiceTypeVersion>\n'
            '  </ows:ServiceIdentification>\n'
            '  <ows:OperationsMetadata>\n'
            f'{operations}\n'
            '  </ows:OperationsMetadata>\n'
            '  <wfs:FeatureTypeList>\n'
            + '\n'.join(feature_types) + '\n'
            '  </wfs:FeatureTypeList>\n'
            '</wfs:WFS_Capabilities>\n'
        )

    def describe_feature_type(self, type_names: str | None) -> str:
        wanted = ([self._type(n.strip()) for n in type_names.split(',') if n.strip()]
                  if type_names else list(self.types.values()))
        parts = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<xsd:schema xmlns:xsd="http://www.w3.org/2001/XMLSchema"',
            '    xmlns:gml="http://www.opengis.net/gml/3.2"',
            f'    xmlns:app={quoteattr(self.ns)}',
            f'    targetNamespace={quoteattr(self.ns)} elementFormDefault="qualified">',
            '  <xsd:import namespace="http://www.opengis.net/gml/3.2"',
            '      schemaLocation="http://schemas.opengis.net/gml/3.2.1/gml.xsd"/>',
        ]
        for cls in wanted:
            name = cls['name']
            parts.append(f'  <xsd:element name="{name}" type="app:{name}Type" '
                         'substitutionGroup="gml:AbstractFeature"/>')
            parts.append(f'  <xsd:complexType name="{name}Type">')
            parts.append('    <xsd:complexContent><xsd:extension base="gml:AbstractFeatureType">'
                         '<xsd:sequence>')
            for attr in cls['attributes']:
                parts.append('      ' + self._xsd_element(attr))
            for role in cls['roles']:
                if self.store.link_capacity(cls, role) == 'here':
                    low = 1 if role['min'] >= 1 else 0
                    parts.append(f'      <xsd:element name="{role["name"]}" '
                                 f'type="gml:ReferenceType" minOccurs="{low}"/>')
            parts.append('    </xsd:sequence></xsd:extension></xsd:complexContent>')
            parts.append('  </xsd:complexType>')
        parts.append('</xsd:schema>')
        return '\n'.join(parts) + '\n'

    @staticmethod
    def _xsd_element(attr: dict[str, Any]) -> str:
        info = attr['type']
        kind = info.get('kind')
        low = 1 if attr['mandatory'] else 0
        head = f'<xsd:element name="{attr["name"]}" minOccurs="{low}"'
        simple = {
            'numeric': 'xsd:decimal' if info.get('decimals') else 'xsd:integer',
            'boolean': 'xsd:boolean', 'date': 'xsd:date', 'datetime': 'xsd:dateTime',
            'time': 'xsd:time',
            'coord': 'gml:PointPropertyType', 'multicoord': 'gml:MultiPointPropertyType',
            'polyline': 'gml:CurvePropertyType', 'multipolyline': 'gml:MultiCurvePropertyType',
            'surface': 'gml:SurfacePropertyType', 'area': 'gml:SurfacePropertyType',
            'multisurface': 'gml:MultiSurfacePropertyType', 'multiarea': 'gml:MultiSurfacePropertyType',
        }
        if kind in simple:
            return f'{head} type="{simple[kind]}"/>'
        if kind == 'enum':
            values = ''.join(f'<xsd:enumeration value={quoteattr(v)}/>' for v in info.get('values') or [])
            return (f'{head}><xsd:simpleType><xsd:restriction base="xsd:string">{values}'
                    '</xsd:restriction></xsd:simpleType></xsd:element>')
        if kind == 'text' and info.get('max_length'):
            return (f'{head}><xsd:simpleType><xsd:restriction base="xsd:string">'
                    f'<xsd:maxLength value="{info["max_length"]}"/>'
                    '</xsd:restriction></xsd:simpleType></xsd:element>')
        return f'{head} type="xsd:string"/>'

    def _page(self, params: dict[str, str]) -> tuple[dict[str, Any], list[Any], int]:
        cls = self._type(params.get('TYPENAMES') or params.get('TYPENAME'))
        objects = self.store.objects(cls['qname'])
        try:
            count = int(params.get('COUNT') or params.get('MAXFEATURES') or DEFAULT_COUNT)
            start = int(params.get('STARTINDEX') or 0)
        except ValueError:
            raise WfsError('InvalidParameterValue', 'COUNT and STARTINDEX must be numbers', 'COUNT')
        count = max(0, min(count, MAX_COUNT))
        return cls, objects[max(0, start):max(0, start) + count], len(objects)

    def get_feature(self, params: dict[str, str]) -> tuple[str, str]:
        """Returns (body, media type)."""
        cls, page, total = self._page(params)
        fmt = (params.get('OUTPUTFORMAT') or GML_FORMAT).lower()
        hits = (params.get('RESULTTYPE') or 'results').lower() == 'hits'
        if 'json' in fmt:
            return self._geojson(cls, [] if hits else page, total), JSON_FORMAT
        if 'gml' not in fmt and 'xml' not in fmt:
            raise WfsError('InvalidParameterValue',
                           f'OUTPUTFORMAT must be {GML_FORMAT} or {JSON_FORMAT}', 'OUTPUTFORMAT')
        return self._gml(cls, [] if hits else page, total), GML_FORMAT

    # ------------------------------------------------------------ encoding

    def _references(self, cls: dict[str, Any], obj: Any) -> list[tuple[str, str, str]]:
        """(role, target type, target id) for the references stored with this object."""
        out = []
        for role in cls['roles']:
            if self.store.link_capacity(cls, role) != 'here':
                continue
            for partner in self.store.navigate(cls, obj, role):
                out.append((role['name'], role['target'].rsplit('.', 1)[-1], partner.label))
        return out

    def _gml(self, cls: dict[str, Any], objects: list[Any], total: int) -> str:
        stamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        out = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<wfs:FeatureCollection xmlns:wfs="http://www.opengis.net/wfs/2.0"',
            '    xmlns:gml="http://www.opengis.net/gml/3.2"',
            '    xmlns:xlink="http://www.w3.org/1999/xlink"',
            f'    xmlns:app={quoteattr(self.ns)}',
            f'    timeStamp="{stamp}" numberMatched="{total}" numberReturned="{len(objects)}">',
        ]
        name = cls['name']
        for obj in objects:
            fid = f'{name}.{obj.label}'
            out.append(f'  <wfs:member><app:{name} gml:id={quoteattr(fid)}>')
            for attr in cls['attributes']:
                value = obj.values.get(attr['name'])
                if value is None or isinstance(value, (Obj, list)):
                    continue  # structures: not part of a simple feature
                tag = f'app:{attr["name"]}'
                if attr['type'].get('kind') in GEOMETRY_KINDS and isinstance(value, BaseGeometry):
                    gml = self._gml_geometry(value, f'{fid}.{attr["name"]}')
                    out.append(f'    <{tag}>{gml}</{tag}>')
                else:
                    text = ('true' if value else 'false') if attr['type'].get('kind') == 'boolean' \
                        else str(value)
                    out.append(f'    <{tag}>{escape(text)}</{tag}>')
            for role, target, target_id in self._references(cls, obj):
                out.append(f'    <app:{role} xlink:href={quoteattr(f"#{target}.{target_id}")}/>')
            out.append(f'  </app:{name}></wfs:member>')
        out.append('</wfs:FeatureCollection>')
        return '\n'.join(out) + '\n'

    def _gml_geometry(self, geom: BaseGeometry, gid: str) -> str:
        srs = f' srsName="{self._srs()}"'

        def pos(coords: Any) -> str:
            return ' '.join(f'{x:.3f} {y:.3f}' for x, y, *_ in coords)

        def polygon(p: Polygon, pid: str, with_srs: str) -> str:
            rings = (f'<gml:exterior><gml:LinearRing><gml:posList>{pos(p.exterior.coords)}'
                     '</gml:posList></gml:LinearRing></gml:exterior>')
            for ring in p.interiors:
                rings += (f'<gml:interior><gml:LinearRing><gml:posList>{pos(ring.coords)}'
                          '</gml:posList></gml:LinearRing></gml:interior>')
            return f'<gml:Polygon gml:id={quoteattr(pid)}{with_srs}>{rings}</gml:Polygon>'

        def line(ls: LineString, lid: str, with_srs: str) -> str:
            return (f'<gml:LineString gml:id={quoteattr(lid)}{with_srs}>'
                    f'<gml:posList>{pos(ls.coords)}</gml:posList></gml:LineString>')

        def point(pt: Point, pid: str, with_srs: str) -> str:
            return (f'<gml:Point gml:id={quoteattr(pid)}{with_srs}>'
                    f'<gml:pos>{pt.x:.3f} {pt.y:.3f}</gml:pos></gml:Point>')

        if isinstance(geom, Point):
            return point(geom, gid, srs)
        if isinstance(geom, LineString):
            return line(geom, gid, srs)
        if isinstance(geom, Polygon):
            return polygon(geom, gid, srs)
        if isinstance(geom, MultiPolygon):
            members = ''.join(f'<gml:surfaceMember>{polygon(p, f"{gid}.{i}", "")}</gml:surfaceMember>'
                              for i, p in enumerate(geom.geoms))
            return f'<gml:MultiSurface gml:id={quoteattr(gid)}{srs}>{members}</gml:MultiSurface>'
        if isinstance(geom, MultiLineString):
            members = ''.join(f'<gml:curveMember>{line(l, f"{gid}.{i}", "")}</gml:curveMember>'
                              for i, l in enumerate(geom.geoms))
            return f'<gml:MultiCurve gml:id={quoteattr(gid)}{srs}>{members}</gml:MultiCurve>'
        if isinstance(geom, MultiPoint):
            members = ''.join(f'<gml:pointMember>{point(p, f"{gid}.{i}", "")}</gml:pointMember>'
                              for i, p in enumerate(geom.geoms))
            return f'<gml:MultiPoint gml:id={quoteattr(gid)}{srs}>{members}</gml:MultiPoint>'
        return ''

    def _geojson(self, cls: dict[str, Any], objects: list[Any], total: int) -> str:
        """GeoJSON in the dataset's own CRS.

        Strictly, GeoJSON is WGS 84. The coordinates are left as stored and the
        CRS is named, because turning LV95 into WGS 84 needs a projection library
        this service does not carry — the page does it in the browser.
        """
        features = []
        for obj in objects:
            geometry = None
            properties: dict[str, Any] = {}
            for attr in cls['attributes']:
                value = obj.values.get(attr['name'])
                if isinstance(value, BaseGeometry):
                    if geometry is None:
                        geometry = geojson_mapping(value)
                elif value is not None:
                    properties[attr['name']] = _plain(value)
            for role, target, target_id in self._references(cls, obj):
                properties[role] = f'{target}.{target_id}'
            features.append({'type': 'Feature', 'id': f'{cls["name"]}.{obj.label}',
                             'geometry': geometry, 'properties': properties})
        return json.dumps({
            'type': 'FeatureCollection',
            'crs': {'type': 'name', 'properties': {'name': self._srs()}},
            'numberMatched': total, 'numberReturned': len(features),
            'features': features,
        }, default=str)

    # ------------------------------------------------------------ dispatch

    def handle(self, query: dict[str, str]) -> tuple[str, str]:
        """One KVP request -> (body, media type). Parameter names are case-insensitive."""
        params = {k.upper(): v for k, v in query.items()}
        service = (params.get('SERVICE') or '').upper()
        if service != 'WFS':
            raise WfsError('InvalidParameterValue', 'SERVICE must be WFS', 'SERVICE')
        request = (params.get('REQUEST') or '').lower()
        if request == 'getcapabilities':
            return self.capabilities(), 'text/xml'
        if request == 'describefeaturetype':
            return self.describe_feature_type(params.get('TYPENAMES') or params.get('TYPENAME')), \
                'text/xml'
        if request == 'getfeature':
            return self.get_feature(params)
        if not request:
            raise WfsError('MissingParameterValue', 'REQUEST is required', 'REQUEST')
        raise WfsError('OperationNotSupported',
                       f'{params.get("REQUEST")} is not offered by this service '
                       '(GetCapabilities, DescribeFeatureType, GetFeature)', 'REQUEST')
