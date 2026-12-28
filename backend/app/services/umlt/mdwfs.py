"""mdWFS — the service protocol around a semantic transformation.

The model-driven WFS extends the OGC Web Feature Service so that a client can
work with *models* instead of feature types (Donaubauer et al. 2007; Staub 2009,
ch. 5.2.2 and appendix D):

  GetCapabilities       lists the conceptual schemas the service knows: the
                        source schema of its data, and one target schema per
                        transformation that has been carried out
  DescribeFeatureType   with OUTPUTFORMAT=XMI, hands out a conceptual schema
  DoTransform           takes a target schema and mapping rules (UMLT as XMI),
                        carries out the transformation, and answers with the
                        address of a new, ordinary WFS serving the result

The document structures follow the published `mdwfs.xsd` — element names,
namespace, the version number 0.1. Three things differ from the 2009 prototype,
none of them in what a request means:

  * An "mdWFS instance" here is a *set-up*: one source dataset with its model,
    plus the target model. The prototype had one fixed data source per server;
    on a course platform every participant brings their own.
  * `TargetSchema` may reference the target model (xlink:href to its
    DescribeFeatureType address) instead of embedding it as XMI. The
    specification allows "by reference or explicitly", and a table layout is
    derived from the INTERLIS model itself, not from its XMI rendering.
  * DoTransform answers at once and the new WFS becomes available when the
    transformation has run; the prototype blocked until it had.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Any
from urllib.parse import parse_qs, urlencode, urlsplit
from xml.sax.saxutils import escape, quoteattr

from app.services.umlt import xmi
from app.services.umlt.syntax import Mapping, UmltSyntaxError

MDWFS_NS = 'http://www.gis.bv.tum.de/mdwfs'
OWS_NS = 'http://www.opengis.net/ows'
XLINK_NS = 'http://www.w3.org/1999/xlink'
MDWFS_VERSION = '0.1'
ENCODING_RULES = ('ILIGML-2.0', 'GML-3.2-SF')

_M = f'{{{MDWFS_NS}}}'


class MdwfsError(Exception):
    def __init__(self, code: str, message: str, locator: str | None = None, status: int = 400) -> None:
        super().__init__(message)
        self.code, self.message, self.locator, self.status = code, message, locator, status


def exception_report(error: MdwfsError) -> str:
    locator = f' locator={quoteattr(error.locator)}' if error.locator else ''
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<ows:ExceptionReport xmlns:ows="{OWS_NS}" version="{MDWFS_VERSION}">\n'
        f'  <ows:Exception exceptionCode={quoteattr(error.code)}{locator}>\n'
        f'    <ows:ExceptionText>{escape(error.message)}</ows:ExceptionText>\n'
        '  </ows:Exception>\n'
        '</ows:ExceptionReport>\n'
    )


# ------------------------------------------------------------------ addresses


def schema_uri(model: dict[str, Any]) -> str:
    """The identifier of a conceptual schema: where it is issued, and its name."""
    issuer = (model.get('issuer') or '').rstrip('/')
    return f'{issuer}/{model["name"]}' if issuer else f'urn:interlis:model:{model["name"]}'


def describe_url(endpoint: str, model_name: str) -> str:
    return endpoint + '?' + urlencode({'SERVICE': 'MDWFS', 'VERSION': MDWFS_VERSION,
                                       'REQUEST': 'DescribeFeatureType', 'TYPENAME': model_name,
                                       'OUTPUTFORMAT': 'XMI'})


def wfs_capabilities_url(wfs_endpoint: str) -> str:
    return wfs_endpoint + '?' + urlencode({'SERVICE': 'WFS', 'VERSION': '2.0.0',
                                           'REQUEST': 'GetCapabilities'})


# --------------------------------------------------------------- capabilities


def _schema(tag: str, *, name: str, title: str, abstract: str, uri: str, describe: str,
            wfs: str, extra: str = '') -> str:
    return (
        f'    <mdwfs:{tag}>\n'
        f'      <mdwfs:Name>{escape(name)}</mdwfs:Name>\n'
        f'      <mdwfs:Title>{escape(title)}</mdwfs:Title>\n'
        f'      <mdwfs:Abstract>{escape(abstract)}</mdwfs:Abstract>\n'
        f'      <mdwfs:SchemaURI>{escape(uri)}</mdwfs:SchemaURI>\n'
        f'      <mdwfs:WFS_DescribeFeatureType_URL>{escape(describe)}</mdwfs:WFS_DescribeFeatureType_URL>\n'
        f'      <mdwfs:WFS_GetCapabilities_URL>{escape(wfs)}</mdwfs:WFS_GetCapabilities_URL>\n'
        f'{extra}'
        f'    </mdwfs:{tag}>\n'
    )


def target_schema(endpoint: str, source: dict[str, Any], target: dict[str, Any],
                  result: dict[str, Any], *, tag: str = 'TargetSchema') -> str:
    """One published transformation result, as GetCapabilities and DoTransform describe it."""
    extra = (
        f'      <mdwfs:SourceSchemaURI>{escape(schema_uri(source))}</mdwfs:SourceSchemaURI>\n'
        '      <mdwfs:MappingRules>\n'
        f'        <mdwfs:Location>{escape(result["mapping_url"])}</mdwfs:Location>\n'
        '        <mdwfs:Format>XMI</mdwfs:Format>\n'
        '      </mdwfs:MappingRules>\n'
    )
    return _schema(
        tag, name=result['name'], title=result.get('title') or result['name'],
        abstract=result.get('abstract')
        or f'{source["name"]} transformed into {target["name"]} with UMLT',
        uri=schema_uri(target), describe=describe_url(endpoint, target['name']),
        wfs=wfs_capabilities_url(result['wfs_endpoint']), extra=extra,
    )


def capabilities(endpoint: str, source: dict[str, Any], target: dict[str, Any],
                 source_wfs_endpoint: str, results: list[dict[str, Any]]) -> str:
    operations = ''.join(
        f'    <ows:Operation name="{name}">\n'
        f'      <ows:DCP><ows:HTTP><ows:{verb} xlink:href={quoteattr(endpoint)}/></ows:HTTP></ows:DCP>\n'
        '    </ows:Operation>\n'
        for name, verb in (('GetCapabilities', 'Get'), ('DescribeFeatureType', 'Get'),
                           ('DoTransform', 'Post'))
    )
    source_entry = _schema(
        'SourceSchema', name=source['name'], title=source['name'],
        abstract='The conceptual schema of the data source this service is coupled to.',
        uri=schema_uri(source), describe=describe_url(endpoint, source['name']),
        wfs=wfs_capabilities_url(source_wfs_endpoint),
    )
    target_entries = ''.join(target_schema(endpoint, source, target, r) for r in results)
    rules = ''.join(f'      <ows:Value>{rule}</ows:Value>\n' for rule in ENCODING_RULES)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<mdwfs:MDWFS_Capabilities version="{MDWFS_VERSION}"\n'
        f'    xmlns:mdwfs="{MDWFS_NS}"\n'
        f'    xmlns:ows="{OWS_NS}"\n'
        f'    xmlns:xlink="{XLINK_NS}">\n'
        '  <ows:ServiceIdentification>\n'
        '    <ows:Title>Model-driven WFS with semantic transformation (mdWFS-ST)</ows:Title>\n'
        f'    <ows:Abstract>Source schema {escape(source["name"])}; transformations into '
        f'{escape(target["name"])} are defined in UMLT and requested with DoTransform.</ows:Abstract>\n'
        '    <ows:ServiceType>MDWFS</ows:ServiceType>\n'
        f'    <ows:ServiceTypeVersion>{MDWFS_VERSION}</ows:ServiceTypeVersion>\n'
        '  </ows:ServiceIdentification>\n'
        '  <ows:OperationsMetadata>\n'
        f'{operations}'
        '    <ows:Parameter name="EncodingRules">\n'
        f'{rules}'
        '    </ows:Parameter>\n'
        '  </ows:OperationsMetadata>\n'
        '  <mdwfs:SchemaList>\n'
        f'{source_entry}{target_entries}'
        '  </mdwfs:SchemaList>\n'
        '</mdwfs:MDWFS_Capabilities>\n'
    )


# ---------------------------------------------------------------- DoTransform


def do_transform_request(endpoint: str, source: dict[str, Any], target: dict[str, Any],
                         mapping_xmi: str, *, name: str, title: str | None = None) -> str:
    """The request document a client sends. Built here so that the page shows,
    and then sends, exactly what the service is going to parse."""
    body = mapping_xmi.split('?>', 1)[-1].strip() if mapping_xmi.lstrip().startswith('<?xml') \
        else mapping_xmi.strip()
    indented = '\n'.join('    ' + line for line in body.splitlines())
    title_xml = f'  <mdwfs:Title>{escape(title)}</mdwfs:Title>\n' if title else ''
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<mdwfs:DoTransform service="MDWFS" version="{MDWFS_VERSION}" PublishResult="true"\n'
        f'    EncodingRules="{ENCODING_RULES[0]}"\n'
        f'    xmlns:mdwfs="{MDWFS_NS}"\n'
        f'    xmlns:xlink="{XLINK_NS}">\n'
        f'  <mdwfs:SourceSchemaURI>{escape(schema_uri(source))}</mdwfs:SourceSchemaURI>\n'
        f'  <mdwfs:TargetSchema xlink:href={quoteattr(describe_url(endpoint, target["name"]))}/>\n'
        '  <mdwfs:MappingRules>\n'
        f'{indented}\n'
        '  </mdwfs:MappingRules>\n'
        f'  <mdwfs:Name>{escape(name)}</mdwfs:Name>\n'
        f'{title_xml}'
        '</mdwfs:DoTransform>\n'
    )


def parse_do_transform(document: str | bytes, source: dict[str, Any],
                       target: dict[str, Any]) -> tuple[Mapping, dict[str, Any]]:
    """A DoTransform request -> (mapping rules, description of the requested result)."""
    try:
        root = xmi.safe_fromstring(document)
    except UmltSyntaxError as exc:
        raise MdwfsError('InvalidRequest', exc.message)
    if root.tag != f'{_M}DoTransform':
        raise MdwfsError('OperationNotSupported',
                         'A POST to this service must be an mdwfs:DoTransform document', 'request')
    service = (root.get('service') or 'MDWFS').upper()
    if service != 'MDWFS':
        raise MdwfsError('InvalidParameterValue', 'service must be MDWFS', 'service')

    source_uri = (root.findtext(f'{_M}SourceSchemaURI') or '').strip()
    if not source_uri:
        raise MdwfsError('MissingParameterValue', 'SourceSchemaURI is required', 'SourceSchemaURI')
    if source_uri not in (schema_uri(source), source['name']):
        raise MdwfsError(
            'InvalidParameterValue',
            f'This service is coupled to the source schema {schema_uri(source)}, '
            f'not to {source_uri}', 'SourceSchemaURI')

    target_el = root.find(f'{_M}TargetSchema')
    if target_el is None:
        raise MdwfsError('MissingParameterValue', 'TargetSchema is required', 'TargetSchema')
    href = target_el.get(f'{{{XLINK_NS}}}href')
    if href:
        wanted = (parse_qs(urlsplit(href).query).get('TYPENAME') or [''])[0] or href
        if wanted not in (target['name'], schema_uri(target)):
            raise MdwfsError(
                'InvalidParameterValue',
                f'The target schema of this set-up is {target["name"]}, not {wanted}',
                'TargetSchema')
    elif len(target_el) == 0:
        raise MdwfsError('MissingParameterValue',
                         'TargetSchema must reference the target model (xlink:href) or embed it',
                         'TargetSchema')

    rules = root.find(f'{_M}MappingRules')
    if rules is None or len(rules) == 0:
        raise MdwfsError('MissingParameterValue',
                         'MappingRules with the UMLT transformation model as XMI is required',
                         'MappingRules')
    try:
        mapping = xmi.from_element(rules)
    except UmltSyntaxError as exc:
        raise MdwfsError('InvalidParameterValue', f'MappingRules: {exc.message}', 'MappingRules')

    name = (root.findtext(f'{_M}Name') or '').strip() or mapping.name
    return mapping, {
        'name': name[:80],
        'title': ((root.findtext(f'{_M}Title') or '').strip() or None),
        'abstract': ((root.findtext(f'{_M}Abstract') or '').strip() or None),
        'publish': (root.get('PublishResult') or 'true').lower() != 'false',
    }


def do_transform_response(endpoint: str, source: dict[str, Any], target: dict[str, Any],
                          result: dict[str, Any]) -> str:
    body = target_schema(endpoint, source, target, result, tag='DoTransformResponse')
    # The response element is the document root here, so it carries the namespaces.
    body = body.replace(
        '    <mdwfs:DoTransformResponse>',
        f'<mdwfs:DoTransformResponse xmlns:mdwfs="{MDWFS_NS}" handle={quoteattr(result["id"])}>',
        1,
    ).replace('    </mdwfs:DoTransformResponse>', '</mdwfs:DoTransformResponse>')
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + body


def is_well_formed(document: str) -> bool:
    try:
        ET.fromstring(document)
        return True
    except ET.ParseError:
        return False
