/**
 * OGC web services, client side: read a capabilities document, build a request.
 *
 * The page is meant to make the *grammar* of these services visible, so nothing
 * here hides it. Every function returns a URL the participant can read, copy and
 * open — there is no client library in between, and the parsing below is plain
 * DOM work against the capabilities XML.
 *
 * Two practical notes:
 *
 * - Parsing is **namespace-agnostic** (`localName` everywhere). Real services
 *   differ in prefixes and in which namespace they declare, and a page that
 *   refuses a service over a prefix would teach the wrong lesson.
 * - `DOMParser` does not resolve external entities, so parsing a foreign XML
 *   document in the browser cannot fetch anything. Text from a service is only
 *   ever rendered as text, never as markup.
 */

import { api } from './api'
import type { Bbox84 } from './crs'

export type ServiceKind = 'WMS' | 'WMTS' | 'WFS' | 'WCS'

/** What the server-side proxy hands back; see backend/app/services/ogc.py. */
export type OgcEnvelope = {
  url: string
  status: number
  content_type: string
  size: number
  /** null when the response was binary — then only type and size are known. */
  body: string | null
  cached: boolean
  elapsed_ms: number
}

export async function fetchOgc(url: string): Promise<OgcEnvelope> {
  return (await api.post<OgcEnvelope>('/ogc/fetch', { url })).data
}

export async function fetchAllowedHosts(): Promise<string[]> {
  return (await api.get<{ hosts: string[] }>('/ogc/hosts')).data.hosts
}

// ------------------------------------------------------------------- URLs

export type Params = Record<string, string | string[] | undefined>

/**
 * Add KVP parameters to a service URL, replacing any the base already carries.
 *
 * OGC parameter names are case-insensitive, so a base that already says
 * `?service=wms` must not end up with both spellings. Values are encoded, except
 * that MapLibre's `{bbox-epsg-3857}` placeholder has to survive verbatim.
 */
export function buildUrl(base: string, params: Params): string {
  const url = new URL(base)
  const lower = new Set(
    Object.keys(params)
      .filter((k) => params[k] !== undefined)
      .map((k) => k.toLowerCase()),
  )
  for (const existing of [...url.searchParams.keys()]) {
    if (lower.has(existing.toLowerCase())) url.searchParams.delete(existing)
  }
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined) continue
    for (const one of Array.isArray(value) ? value : [value]) url.searchParams.append(key, one)
  }
  return readableUrl(url.toString())
}

/**
 * Undo the encoding of characters a query string is allowed to carry anyway.
 *
 * `URLSearchParams` escapes `:` `/` `,` `(` `)` — which turns `CRS=EPSG:3857`
 * into `CRS=EPSG%3A3857`. Every service accepts both, and on this page the URL
 * is the thing being taught, so it is shown the way it is written by hand.
 * MapLibre's `{bbox-epsg-3857}` placeholder has to survive verbatim as well.
 */
export function readableUrl(url: string): string {
  return url
    .replace(/%7B/gi, '{')
    .replace(/%7D/gi, '}')
    .replace(/%3A/gi, ':')
    .replace(/%2F/gi, '/')
    .replace(/%2C/gi, ',')
    .replace(/%28/gi, '(')
    .replace(/%29/gi, ')')
}

/** Normalise what a participant typed, so the proxy sees a clean URL. */
export function normaliseUrl(raw: string): string {
  return new URL(raw.trim()).toString()
}

export function capabilitiesUrl(kind: ServiceKind, base: string, lang?: string): string {
  const language = lang ? { lang } : {}
  if (kind === 'WMTS') {
    // A RESTful WMTS publishes its capabilities as a document; only fall back to
    // KVP when the service is addressed by an endpoint.
    if (/\.xml($|\?)/i.test(base)) return buildUrl(base, { ...language })
    return buildUrl(base, { SERVICE: 'WMTS', REQUEST: 'GetCapabilities', VERSION: '1.0.0', ...language })
  }
  const version = kind === 'WMS' ? '1.3.0' : kind === 'WFS' ? '2.0.0' : '2.0.1'
  return buildUrl(base, { SERVICE: kind, REQUEST: 'GetCapabilities', VERSION: version, ...language })
}

// ------------------------------------------------------------- XML helpers

export function parseXml(text: string): Document {
  const doc = new DOMParser().parseFromString(text, 'application/xml')
  const failure = doc.getElementsByTagName('parsererror')[0]
  if (failure) throw new Error(failure.textContent?.trim().slice(0, 300) || 'XML parse error')
  return doc
}

function kids(el: Element | Document, name: string): Element[] {
  const parent = el instanceof Document ? el.documentElement : el
  if (!parent) return []
  return [...parent.children].filter((child) => child.localName === name)
}

function kid(el: Element | Document, name: string): Element | null {
  return kids(el, name)[0] ?? null
}

function textOf(el: Element | null | undefined): string {
  return (el?.textContent ?? '').trim()
}

function kidText(el: Element | Document, name: string): string {
  return textOf(kid(el, name))
}

function deep(el: Element | Document, name: string): Element[] {
  const root = el instanceof Document ? el : el.ownerDocument ? el : el
  return [...(root as Element | Document as Element).getElementsByTagNameNS('*', name)]
}

function href(el: Element | null): string {
  if (!el) return ''
  return (
    el.getAttributeNS('http://www.w3.org/1999/xlink', 'href') || el.getAttribute('xlink:href') || el.getAttribute('href') || ''
  )
}

/**
 * The exception report a service answers with instead of a document.
 *
 * WMS 1.3.0 uses `ServiceExceptionReport`, OWS-based services (WFS 2.0, WCS 2.0,
 * WMTS) use `ows:ExceptionReport`. Both matter: reading the error is half of
 * what this page is for.
 */
export function serviceExceptionText(doc: Document): string | null {
  const root = doc.documentElement?.localName ?? ''
  if (root !== 'ServiceExceptionReport' && root !== 'ExceptionReport') return null
  const parts = [...deep(doc, 'ServiceException'), ...deep(doc, 'ExceptionText')].map((el) =>
    textOf(el),
  )
  const codes = [...deep(doc, 'ServiceException'), ...deep(doc, 'Exception')]
    .map((el) => el.getAttribute('code') || el.getAttribute('exceptionCode') || '')
    .filter(Boolean)
  const message = parts.filter(Boolean).join('\n') || 'Unknown service exception'
  return codes.length ? `${codes.join(', ')}: ${message}` : message
}

// -------------------------------------------------------------- data model

export type WmsStyle = { name: string; title: string; legendUrl: string | null }

export type OgcDimension = { name: string; default: string; values: string[] }

export type WmsLayer = {
  name: string
  title: string
  abstract: string
  queryable: boolean
  depth: number
  crs: string[]
  styles: WmsStyle[]
  bbox84: Bbox84 | null
  dimensions: OgcDimension[]
}

export type WmsCapabilities = {
  kind: 'WMS'
  version: string
  title: string
  abstract: string
  provider: string
  fees: string
  accessConstraints: string
  getMapFormats: string[]
  infoFormats: string[]
  crs: string[]
  getMapUrl: string
  getFeatureInfoUrl: string
  layers: WmsLayer[]
}

export type WmtsLayer = {
  identifier: string
  title: string
  abstract: string
  formats: string[]
  styles: { identifier: string; isDefault: boolean }[]
  tileMatrixSets: string[]
  resourceUrls: { format: string; template: string }[]
  dimensions: OgcDimension[]
  bbox84: Bbox84 | null
}

export type TileMatrixSet = { identifier: string; crs: string; matrixIds: string[] }

export type WmtsCapabilities = {
  kind: 'WMTS'
  version: string
  title: string
  abstract: string
  provider: string
  layers: WmtsLayer[]
  tileMatrixSets: Record<string, TileMatrixSet>
  getTileUrl: string | null
}

export type WfsFeatureType = {
  name: string
  title: string
  abstract: string
  defaultCrs: string
  otherCrs: string[]
  bbox84: Bbox84 | null
}

export type WfsCapabilities = {
  kind: 'WFS'
  version: string
  title: string
  abstract: string
  provider: string
  outputFormats: string[]
  featureTypes: WfsFeatureType[]
  getFeatureUrl: string
}

export type WcsCoverage = { id: string; subtype: string; bbox84: Bbox84 | null }

export type WcsCapabilities = {
  kind: 'WCS'
  version: string
  title: string
  abstract: string
  provider: string
  formats: string[]
  coverages: WcsCoverage[]
}

export type Capabilities =
  | WmsCapabilities
  | WmtsCapabilities
  | WfsCapabilities
  | WcsCapabilities

/** One entry in the layer list, whatever the service calls its things. */
export type LayerEntry = { id: string; title: string; abstract: string; depth: number; note: string }

export function layerEntries(caps: Capabilities): LayerEntry[] {
  if (caps.kind === 'WMS') {
    return caps.layers.map((l) => ({
      id: l.name,
      title: l.title || l.name,
      abstract: l.abstract,
      depth: l.depth,
      note: l.queryable ? 'GetFeatureInfo' : '',
    }))
  }
  if (caps.kind === 'WMTS') {
    return caps.layers.map((l) => ({
      id: l.identifier,
      title: l.title || l.identifier,
      abstract: l.abstract,
      depth: 0,
      note: l.dimensions.map((d) => d.name).join(', '),
    }))
  }
  if (caps.kind === 'WFS') {
    return caps.featureTypes.map((f) => ({
      id: f.name,
      title: f.title || f.name,
      abstract: f.abstract,
      depth: 0,
      note: f.defaultCrs,
    }))
  }
  return caps.coverages.map((c) => ({
    id: c.id,
    title: c.id,
    abstract: c.subtype,
    depth: 0,
    note: c.subtype,
  }))
}

// ----------------------------------------------------------------- parsing

export function parseCapabilities(
  kind: ServiceKind,
  text: string,
  endpoint = '',
): Capabilities {
  const doc = parseXml(text)
  const exception = serviceExceptionText(doc)
  if (exception) throw new Error(exception)
  // A service may publish no operation URL at all, or a relative one. Falling
  // back to the address the document itself came from keeps every later request
  // buildable — otherwise an empty base throws while the page is rendering.
  const fallback = withoutQuery(endpoint)
  if (kind === 'WMS') return parseWms(doc, fallback)
  if (kind === 'WMTS') return parseWmts(doc, fallback)
  if (kind === 'WFS') return parseWfs(doc, fallback)
  return parseWcs(doc)
}

function withoutQuery(url: string): string {
  try {
    const parsed = new URL(url)
    parsed.search = ''
    return parsed.toString()
  } catch {
    return ''
  }
}

/** An operation URL as an absolute one, or the endpoint it came from. */
function absolute(url: string, fallback: string): string {
  if (!url) return fallback
  try {
    return new URL(url, fallback || undefined).toString()
  } catch {
    return fallback
  }
}

function owsProvider(doc: Document): string {
  return (
    textOf(deep(doc, 'ProviderName')[0]) ||
    textOf(deep(doc, 'ContactOrganization')[0]) ||
    textOf(deep(doc, 'IndividualName')[0]) ||
    ''
  )
}

function owsTitle(doc: Document): { title: string; abstract: string } {
  const id = deep(doc, 'ServiceIdentification')[0] ?? deep(doc, 'Service')[0] ?? null
  if (!id) return { title: '', abstract: '' }
  return { title: kidText(id, 'Title'), abstract: kidText(id, 'Abstract') }
}

function operationUrl(doc: Document, name: string): string {
  const op = deep(doc, 'Operation').find((el) => el.getAttribute('name') === name)
  if (op) {
    const get = deep(op, 'Get')[0]
    if (get) return href(get)
  }
  // WMS keeps its operation URLs inside Capability/Request/<name>.
  const request = deep(doc, 'Request')[0]
  const specific = request ? kid(request, name) : null
  if (specific) {
    const online = deep(specific, 'OnlineResource')[0]
    if (online) return href(online)
  }
  return ''
}

function parseWms(doc: Document, fallback = ''): WmsCapabilities {
  const root = doc.documentElement
  const version = root.getAttribute('version') || '1.3.0'
  const service = kid(root, 'Service')
  const capability = kid(root, 'Capability')
  const request = capability ? kid(capability, 'Request') : null
  const getMap = request ? kid(request, 'GetMap') : null
  const getInfo = request ? kid(request, 'GetFeatureInfo') : null

  const layers: WmsLayer[] = []
  const rootLayer = capability ? kid(capability, 'Layer') : null
  if (rootLayer) walkWmsLayer(rootLayer, { crs: [], bbox: null, dimensions: [] }, 0, layers)

  return {
    kind: 'WMS',
    version,
    title: service ? kidText(service, 'Title') : '',
    abstract: service ? kidText(service, 'Abstract') : '',
    provider: owsProvider(doc),
    fees: service ? kidText(service, 'Fees') : '',
    accessConstraints: service ? kidText(service, 'AccessConstraints') : '',
    getMapFormats: getMap ? kids(getMap, 'Format').map(textOf) : [],
    infoFormats: getInfo ? kids(getInfo, 'Format').map(textOf) : [],
    crs: rootLayer ? [...kids(rootLayer, 'CRS'), ...kids(rootLayer, 'SRS')].map(textOf) : [],
    getMapUrl: absolute(operationUrl(doc, 'GetMap'), fallback),
    getFeatureInfoUrl: absolute(operationUrl(doc, 'GetFeatureInfo'), fallback),
    layers,
  }
}

type WmsInherited = { crs: string[]; bbox: Bbox84 | null; dimensions: OgcDimension[] }

function walkWmsLayer(el: Element, inherited: WmsInherited, depth: number, out: WmsLayer[]): void {
  // WMS layers inherit CRS, bounding box and dimensions from their parent, and
  // a nested layer is free to state only what it changes.
  const crs = [...inherited.crs, ...[...kids(el, 'CRS'), ...kids(el, 'SRS')].map(textOf)]
  const bbox = wmsGeographicBbox(el) ?? inherited.bbox
  const dimensions = [...inherited.dimensions, ...wmsDimensions(el)]
  const name = kidText(el, 'Name')

  if (name) {
    out.push({
      name,
      title: kidText(el, 'Title'),
      abstract: kidText(el, 'Abstract'),
      queryable: el.getAttribute('queryable') === '1',
      depth,
      crs: [...new Set(crs)],
      styles: kids(el, 'Style').map((style) => ({
        name: kidText(style, 'Name'),
        title: kidText(style, 'Title'),
        legendUrl: href(deep(kid(style, 'LegendURL') ?? style, 'OnlineResource')[0] ?? null) || null,
      })),
      bbox84: bbox,
      dimensions,
    })
  }
  for (const child of kids(el, 'Layer')) {
    walkWmsLayer(child, { crs, bbox, dimensions }, depth + (name ? 1 : 0), out)
  }
}

function wmsGeographicBbox(el: Element): Bbox84 | null {
  const ex = kid(el, 'EX_GeographicBoundingBox')
  if (ex) {
    const box: Bbox84 = [
      Number(kidText(ex, 'westBoundLongitude')),
      Number(kidText(ex, 'southBoundLatitude')),
      Number(kidText(ex, 'eastBoundLongitude')),
      Number(kidText(ex, 'northBoundLatitude')),
    ]
    return box.every(Number.isFinite) ? box : null
  }
  // WMS 1.1.1
  const latLon = kid(el, 'LatLonBoundingBox')
  if (latLon) {
    const box: Bbox84 = [
      Number(latLon.getAttribute('minx')),
      Number(latLon.getAttribute('miny')),
      Number(latLon.getAttribute('maxx')),
      Number(latLon.getAttribute('maxy')),
    ]
    return box.every(Number.isFinite) ? box : null
  }
  return null
}

function wmsDimensions(el: Element): OgcDimension[] {
  return kids(el, 'Dimension')
    .filter((d) => d.getAttribute('name'))
    .map((d) => ({
      name: d.getAttribute('name') || '',
      default: d.getAttribute('default') || '',
      values: textOf(d)
        .split(',')
        .map((v) => v.trim())
        .filter(Boolean)
        .slice(0, 200),
    }))
}

function parseWmts(doc: Document, fallback = ''): WmtsCapabilities {
  const { title, abstract } = owsTitle(doc)
  const contents = deep(doc, 'Contents')[0] ?? null
  const layers: WmtsLayer[] = contents
    ? kids(contents, 'Layer').map((el) => {
        const bboxEl = kid(el, 'WGS84BoundingBox')
        const lower = bboxEl ? kidText(bboxEl, 'LowerCorner').split(/\s+/).map(Number) : []
        const upper = bboxEl ? kidText(bboxEl, 'UpperCorner').split(/\s+/).map(Number) : []
        return {
          identifier: kidText(el, 'Identifier'),
          title: kidText(el, 'Title'),
          abstract: kidText(el, 'Abstract'),
          formats: kids(el, 'Format').map(textOf),
          styles: kids(el, 'Style').map((s) => ({
            identifier: kidText(s, 'Identifier'),
            isDefault: s.getAttribute('isDefault') === 'true',
          })),
          tileMatrixSets: kids(el, 'TileMatrixSetLink').map((l) => kidText(l, 'TileMatrixSet')),
          resourceUrls: kids(el, 'ResourceURL')
            .filter((r) => (r.getAttribute('resourceType') || 'tile') === 'tile')
            .map((r) => ({
              format: r.getAttribute('format') || '',
              template: r.getAttribute('template') || '',
            })),
          dimensions: kids(el, 'Dimension').map((d) => ({
            name: kidText(d, 'Identifier'),
            default: kidText(d, 'Default'),
            values: kids(d, 'Value').map(textOf).slice(0, 200),
          })),
          bbox84:
            lower.length === 2 && upper.length === 2 && [...lower, ...upper].every(Number.isFinite)
              ? [lower[0], lower[1], upper[0], upper[1]]
              : null,
        }
      })
    : []

  const tileMatrixSets: Record<string, TileMatrixSet> = {}
  for (const set of contents ? kids(contents, 'TileMatrixSet') : []) {
    const identifier = kidText(set, 'Identifier')
    if (!identifier) continue
    tileMatrixSets[identifier] = {
      identifier,
      crs: kidText(set, 'SupportedCRS'),
      matrixIds: kids(set, 'TileMatrix').map((m) => kidText(m, 'Identifier')),
    }
  }

  return {
    kind: 'WMTS',
    version: doc.documentElement.getAttribute('version') || '1.0.0',
    title,
    abstract,
    provider: owsProvider(doc),
    layers,
    tileMatrixSets,
    getTileUrl: absolute(operationUrl(doc, 'GetTile'), fallback) || null,
  }
}

function allowedValues(doc: Document, operation: string, parameter: string): string[] {
  const op = deep(doc, 'Operation').find((el) => el.getAttribute('name') === operation)
  const scope: Element | Document = op ?? doc
  const param = deep(scope, 'Parameter').find(
    (el) => (el.getAttribute('name') || '').toLowerCase() === parameter.toLowerCase(),
  )
  if (!param) return []
  return deep(param, 'Value').map(textOf).filter(Boolean)
}

function parseWfs(doc: Document, fallback = ''): WfsCapabilities {
  const { title, abstract } = owsTitle(doc)
  const list = deep(doc, 'FeatureTypeList')[0] ?? null
  const featureTypes: WfsFeatureType[] = list
    ? kids(list, 'FeatureType').map((el) => {
        const bboxEl = kid(el, 'WGS84BoundingBox')
        const lower = bboxEl ? kidText(bboxEl, 'LowerCorner').split(/\s+/).map(Number) : []
        const upper = bboxEl ? kidText(bboxEl, 'UpperCorner').split(/\s+/).map(Number) : []
        return {
          name: kidText(el, 'Name'),
          title: kidText(el, 'Title'),
          abstract: kidText(el, 'Abstract'),
          defaultCrs: kidText(el, 'DefaultCRS') || kidText(el, 'DefaultSRS'),
          otherCrs: [...kids(el, 'OtherCRS'), ...kids(el, 'OtherSRS')].map(textOf),
          bbox84:
            lower.length === 2 && upper.length === 2 && [...lower, ...upper].every(Number.isFinite)
              ? [lower[0], lower[1], upper[0], upper[1]]
              : null,
        }
      })
    : []

  return {
    kind: 'WFS',
    version: doc.documentElement.getAttribute('version') || '2.0.0',
    title,
    abstract,
    provider: owsProvider(doc),
    outputFormats: [...new Set(allowedValues(doc, 'GetFeature', 'outputFormat'))],
    featureTypes,
    getFeatureUrl: absolute(operationUrl(doc, 'GetFeature'), fallback),
  }
}

function parseWcs(doc: Document): WcsCapabilities {
  const { title, abstract } = owsTitle(doc)
  return {
    kind: 'WCS',
    version: doc.documentElement.getAttribute('version') || '2.0.1',
    title,
    abstract,
    provider: owsProvider(doc),
    formats: deep(doc, 'formatSupported').map(textOf).filter(Boolean),
    coverages: deep(doc, 'CoverageSummary').map((el) => {
      const bboxEl = kid(el, 'WGS84BoundingBox')
      const lower = bboxEl ? kidText(bboxEl, 'LowerCorner').split(/\s+/).map(Number) : []
      const upper = bboxEl ? kidText(bboxEl, 'UpperCorner').split(/\s+/).map(Number) : []
      return {
        id: kidText(el, 'CoverageId'),
        subtype: kidText(el, 'CoverageSubtype'),
        bbox84:
          lower.length === 2 && upper.length === 2 && [...lower, ...upper].every(Number.isFinite)
            ? [lower[0], lower[1], upper[0], upper[1]]
            : null,
      }
    }),
  }
}

// --------------------------------------------------------- WMS request URLs

const CRS_PARAM = (version: string) => (version.startsWith('1.3') ? 'CRS' : 'SRS')

export function preferredFormat(formats: string[], wanted: string[]): string {
  for (const want of wanted) {
    const hit = formats.find((f) => f.toLowerCase() === want)
    if (hit) return hit
  }
  for (const want of wanted) {
    const hit = formats.find((f) => f.toLowerCase().includes(want))
    if (hit) return hit
  }
  return formats[0] ?? ''
}

export function wmsImageFormat(caps: WmsCapabilities): string {
  return preferredFormat(caps.getMapFormats, ['image/png', 'image/jpeg'])
}

export function wmsInfoFormat(caps: WmsCapabilities): string {
  return preferredFormat(caps.infoFormats, ['application/json', 'text/plain', 'text/html'])
}

/**
 * The tile template MapLibre requests while panning.
 *
 * `{bbox-epsg-3857}` is MapLibre's placeholder: it asks for a normal WMS GetMap
 * per 256-pixel tile. That is the honest picture of what a WMS-in-a-web-map is —
 * one HTTP request and one rendered image per tile, every time the view changes.
 */
export function wmsTileTemplate(
  caps: WmsCapabilities,
  layer: string,
  options: { style?: string; format?: string } = {},
): string {
  return buildUrl(caps.getMapUrl, {
    SERVICE: 'WMS',
    VERSION: caps.version,
    REQUEST: 'GetMap',
    LAYERS: layer,
    STYLES: options.style ?? '',
    [CRS_PARAM(caps.version)]: 'EPSG:3857',
    BBOX: '{bbox-epsg-3857}',
    WIDTH: '256',
    HEIGHT: '256',
    FORMAT: options.format ?? wmsImageFormat(caps),
    TRANSPARENT: 'TRUE',
  })
}

/** The same request for one concrete view — what the page shows as "the request". */
export function wmsGetMapUrl(
  caps: WmsCapabilities,
  layer: string,
  view: { bbox3857: [number, number, number, number]; width: number; height: number },
  options: { style?: string; format?: string } = {},
): string {
  return buildUrl(caps.getMapUrl, {
    SERVICE: 'WMS',
    VERSION: caps.version,
    REQUEST: 'GetMap',
    LAYERS: layer,
    STYLES: options.style ?? '',
    [CRS_PARAM(caps.version)]: 'EPSG:3857',
    BBOX: view.bbox3857.map((n) => n.toFixed(2)).join(','),
    WIDTH: String(Math.round(view.width)),
    HEIGHT: String(Math.round(view.height)),
    FORMAT: options.format ?? wmsImageFormat(caps),
    TRANSPARENT: 'TRUE',
  })
}

export function wmsGetFeatureInfoUrl(
  caps: WmsCapabilities,
  layer: string,
  view: {
    bbox3857: [number, number, number, number]
    width: number
    height: number
    i: number
    j: number
  },
  options: { infoFormat?: string; featureCount?: number } = {},
): string {
  const oneThree = caps.version.startsWith('1.3')
  return buildUrl(caps.getFeatureInfoUrl || caps.getMapUrl, {
    SERVICE: 'WMS',
    VERSION: caps.version,
    REQUEST: 'GetFeatureInfo',
    LAYERS: layer,
    QUERY_LAYERS: layer,
    STYLES: '',
    [CRS_PARAM(caps.version)]: 'EPSG:3857',
    BBOX: view.bbox3857.map((n) => n.toFixed(2)).join(','),
    WIDTH: String(Math.round(view.width)),
    HEIGHT: String(Math.round(view.height)),
    // 1.3.0 renamed the pixel coordinates from X/Y to I/J.
    [oneThree ? 'I' : 'X']: String(Math.round(view.i)),
    [oneThree ? 'J' : 'Y']: String(Math.round(view.j)),
    INFO_FORMAT: options.infoFormat ?? wmsInfoFormat(caps),
    FEATURE_COUNT: String(options.featureCount ?? 10),
  })
}

/**
 * Does this WMS read its bounding box latitude-first?
 *
 * The rule that catches everyone: **the version decides, not the spelling**. In
 * WMS 1.1.1 `SRS=EPSG:4326` is longitude-first; in 1.3.0 `CRS=EPSG:4326` follows
 * the EPSG definition, which puts latitude first. The same four numbers
 * therefore mean two different boxes depending on one digit in `VERSION`.
 */
export function wmsAxisLatFirst(version: string, crs: string): boolean {
  if (!version.startsWith('1.3')) return false
  const code = Number(/(\d+)\s*$/.exec(crs.trim())?.[1] ?? NaN)
  if (/CRS:?84/i.test(crs)) return false
  // Only *geographic* systems are ever latitude-first. Projected ones — LV95
  // (2056), LV03 (21781), Web Mercator, UTM — are easting-first in their EPSG
  // definition too, which is one reason working in LV95 avoids the whole trap.
  return code === 4326 || code === 4258 || code === 4149
}

// -------------------------------------------------------- WMTS request URLs

export type WmtsTiles = {
  template: string
  tileMatrixSet: string
  minzoom: number
  maxzoom: number
  /** What the tile-matrix identifiers look like, e.g. "" or "EPSG:3857:". */
  matrixPrefix: string
}

/** Is this tile-matrix set the Web-Mercator grid MapLibre can draw? */
function isWebMercator(crs: string): boolean {
  return /3857|900913|102100/.test(crs)
}

/**
 * Turn a WMTS layer into XYZ tiles, or return null with the reason.
 *
 * A WMTS is tied to its tile-matrix sets: swisstopo publishes both an LV95 grid
 * and a Web-Mercator one, and only the latter fits a Web-Mercator map. That
 * restriction is the point — a WMTS trades the WMS's freedom of CRS for speed.
 */
export function wmtsTiles(
  caps: WmtsCapabilities,
  layer: WmtsLayer,
  options: { format?: string; style?: string; dimensions?: Record<string, string> } = {},
): { tiles: WmtsTiles } | { error: 'no-mercator-grid' | 'no-template' } {
  const setId = layer.tileMatrixSets.find((id) => isWebMercator(caps.tileMatrixSets[id]?.crs ?? ''))
  if (!setId) return { error: 'no-mercator-grid' }
  const set = caps.tileMatrixSets[setId]

  // Identifiers are usually "0".."19", sometimes "EPSG:3857:0"...; the numeric
  // tail is the zoom level, the rest is a constant prefix.
  const numbers: number[] = []
  let matrixPrefix = ''
  for (const id of set.matrixIds) {
    const match = /^(.*?)(\d+)$/.exec(id)
    if (!match) return { error: 'no-mercator-grid' }
    matrixPrefix = match[1]
    numbers.push(Number(match[2]))
  }
  if (!numbers.length) return { error: 'no-mercator-grid' }

  const style = options.style ?? layer.styles.find((s) => s.isDefault)?.identifier ?? layer.styles[0]?.identifier ?? 'default'
  const format = options.format ?? preferredFormat(layer.formats, ['image/png', 'image/jpeg'])
  const resource = layer.resourceUrls.find((r) => r.format === format) ?? layer.resourceUrls[0]

  let template: string
  if (resource?.template) {
    template = resource.template
  } else if (caps.getTileUrl) {
    template = buildUrl(caps.getTileUrl, {
      SERVICE: 'WMTS',
      VERSION: '1.0.0',
      REQUEST: 'GetTile',
      LAYER: layer.identifier,
      STYLE: style,
      FORMAT: format,
      TILEMATRIXSET: setId,
      TILEMATRIX: '{TileMatrix}',
      TILEROW: '{TileRow}',
      TILECOL: '{TileCol}',
      ...Object.fromEntries(layer.dimensions.map((d) => [d.name, `{${d.name}}`])),
    })
  } else {
    return { error: 'no-template' }
  }

  const replacements: Record<string, string> = {
    tilematrixset: setId,
    style: style,
    tilematrix: `${matrixPrefix}{z}`,
    tilecol: '{x}',
    tilerow: '{y}',
  }
  for (const dimension of layer.dimensions) {
    replacements[dimension.name.toLowerCase()] =
      options.dimensions?.[dimension.name] ?? dimension.default ?? dimension.values[0] ?? ''
  }
  const filled = template.replace(/\{([^{}]+)\}/g, (whole, key: string) => {
    const value = replacements[key.toLowerCase()]
    return value === undefined ? whole : value
  })

  return {
    tiles: {
      template: filled,
      tileMatrixSet: setId,
      minzoom: Math.min(...numbers),
      maxzoom: Math.max(...numbers),
      matrixPrefix,
    },
  }
}

export function wmtsSampleTileUrl(tiles: WmtsTiles, z: number, x: number, y: number): string {
  return tiles.template
    .replace('{z}', String(z))
    .replace('{x}', String(x))
    .replace('{y}', String(y))
}

// --------------------------------------------------------- WFS request URLs

export function wfsJsonFormat(caps: WfsCapabilities): string | null {
  const json = caps.outputFormats.filter((f) => /json/i.test(f))
  // "application/json; subtype=geojson" is the precise one where it exists.
  return json.find((f) => /geojson/i.test(f)) ?? json[0] ?? null
}

export function wfsDescribeUrl(caps: WfsCapabilities, typeName: string): string {
  const two = caps.version.startsWith('2.')
  return buildUrl(caps.getFeatureUrl, {
    SERVICE: 'WFS',
    VERSION: caps.version,
    REQUEST: 'DescribeFeatureType',
    [two ? 'TYPENAMES' : 'TYPENAME']: typeName,
  })
}

/**
 * A GetFeature request for the current map extent.
 *
 * Two axis-order decisions are visible in here, and both are deliberate:
 *
 * - `BBOX` carries its CRS as `urn:ogc:def:crs:EPSG::4326`, the authoritative
 *   form, which means **latitude first**. Writing the same numbers in lon/lat
 *   order returns zero features from a conforming server — which is what
 *   `swapAxes` exists to demonstrate.
 * - `SRSNAME=EPSG:4326` (the short form) is what makes MapServer deliver GeoJSON
 *   in the longitude-first order GeoJSON requires.
 */
export function wfsGetFeatureUrl(
  caps: WfsCapabilities,
  typeName: string,
  options: {
    bbox84?: Bbox84
    count?: number
    outputFormat?: string | null
    swapAxes?: boolean
    srsName?: string
  } = {},
): string {
  const two = caps.version.startsWith('2.')
  const bboxCrs = 'urn:ogc:def:crs:EPSG::4326'
  let bbox: string | undefined
  if (options.bbox84) {
    const [w, s, e, n] = options.bbox84
    const ordered = options.swapAxes ? [w, s, e, n] : [s, w, n, e]
    bbox = `${ordered.map((v) => v.toFixed(6)).join(',')},${bboxCrs}`
  }
  return buildUrl(caps.getFeatureUrl, {
    SERVICE: 'WFS',
    VERSION: caps.version,
    REQUEST: 'GetFeature',
    [two ? 'TYPENAMES' : 'TYPENAME']: typeName,
    [two ? 'COUNT' : 'MAXFEATURES']: String(options.count ?? 200),
    SRSNAME: options.srsName ?? 'EPSG:4326',
    OUTPUTFORMAT: options.outputFormat ?? undefined,
    BBOX: bbox,
  })
}

export type FeatureTypeField = { name: string; type: string; optional: boolean }

/** The attributes an XML schema declares — a WFS's answer to "what is in there?". */
export function parseDescribeFeatureType(text: string): FeatureTypeField[] {
  const doc = parseXml(text)
  const fields: FeatureTypeField[] = []
  for (const element of deep(doc, 'element')) {
    const name = element.getAttribute('name')
    const type = element.getAttribute('type')
    // The top-level element is the feature type itself; its members sit in a
    // sequence inside the complex type.
    if (!name || !type || element.parentElement?.localName !== 'sequence') continue
    fields.push({
      name,
      type: type.replace(/^[a-zA-Z0-9]+:/, ''),
      optional: element.getAttribute('minOccurs') === '0',
    })
  }
  return fields
}

/**
 * Did the service deliver latitude first although GeoJSON says longitude first?
 *
 * Some servers do, and a page that silently drew the result in the wrong place
 * would be teaching a falsehood. Checking against the box that was requested is
 * reliable enough: the coordinates either fall inside it, or they fall inside it
 * when swapped, or neither.
 */
export function detectSwappedCoordinates(
  geojson: { features?: { geometry?: unknown }[] },
  bbox84: Bbox84,
): boolean {
  const first = firstCoordinate(geojson)
  if (!first) return false
  const [w, s, e, n] = bbox84
  const inside = (x: number, y: number) =>
    x >= w - 0.5 && x <= e + 0.5 && y >= s - 0.5 && y <= n + 0.5
  return !inside(first[0], first[1]) && inside(first[1], first[0])
}

function firstCoordinate(geojson: {
  features?: { geometry?: unknown }[]
}): [number, number] | null {
  for (const feature of geojson.features ?? []) {
    let value: unknown = (feature?.geometry as { coordinates?: unknown } | null)?.coordinates
    while (Array.isArray(value) && Array.isArray(value[0])) value = value[0]
    if (Array.isArray(value) && typeof value[0] === 'number' && typeof value[1] === 'number') {
      return [value[0], value[1]]
    }
  }
  return null
}

/** Swap every coordinate pair in place — used when the check above says so. */
export function swapGeoJsonCoordinates<T>(geojson: T): T {
  const swap = (value: unknown): unknown => {
    if (!Array.isArray(value)) return value
    if (typeof value[0] === 'number' && typeof value[1] === 'number') {
      return [value[1], value[0], ...value.slice(2)]
    }
    return value.map(swap)
  }
  const clone = JSON.parse(JSON.stringify(geojson)) as {
    features?: { geometry?: { coordinates?: unknown } | null }[]
  }
  for (const feature of clone.features ?? []) {
    if (feature?.geometry?.coordinates) feature.geometry.coordinates = swap(feature.geometry.coordinates)
  }
  return clone as T
}

// --------------------------------------------------------- WCS request URLs

export function wcsDescribeUrl(base: string, coverageId: string, version = '2.0.1'): string {
  return buildUrl(base, {
    SERVICE: 'WCS',
    VERSION: version,
    REQUEST: 'DescribeCoverage',
    COVERAGEID: coverageId,
  })
}

export function wcsGetCoverageUrl(
  base: string,
  coverageId: string,
  options: { format: string; subsets: { axis: string; min: number; max: number }[]; version?: string },
): string {
  return buildUrl(base, {
    SERVICE: 'WCS',
    VERSION: options.version ?? '2.0.1',
    REQUEST: 'GetCoverage',
    COVERAGEID: coverageId,
    FORMAT: options.format,
    // Repeated parameters: one SUBSET per axis, which is how WCS 2.0 slices.
    SUBSET: options.subsets.map((s) => `${s.axis}(${Math.round(s.min)},${Math.round(s.max)})`),
  })
}

export type CoverageDescription = {
  crs: string
  epsg: number | null
  axisLabels: string[]
  lower: [number, number]
  upper: [number, number]
  gridSize: [number, number]
  resolution: [number, number]
  fields: { name: string; uom: string }[]
}

export function parseCoverageDescription(text: string): CoverageDescription | null {
  const doc = parseXml(text)
  const exception = serviceExceptionText(doc)
  if (exception) throw new Error(exception)
  const envelope = deep(doc, 'Envelope')[0] ?? deep(doc, 'EnvelopeWithTimePeriod')[0]
  if (!envelope) return null
  const lower = kidText(envelope, 'lowerCorner').split(/\s+/).map(Number)
  const upper = kidText(envelope, 'upperCorner').split(/\s+/).map(Number)
  const crs = envelope.getAttribute('srsName') || ''
  const gridEnvelope = deep(doc, 'GridEnvelope')[0]
  const high = gridEnvelope ? kidText(gridEnvelope, 'high').split(/\s+/).map(Number) : []
  const low = gridEnvelope ? kidText(gridEnvelope, 'low').split(/\s+/).map(Number) : []
  const offsets = deep(doc, 'offsetVector').map((el) => textOf(el).split(/\s+/).map(Number))

  return {
    crs,
    epsg: Number(/(\d+)\s*$/.exec(crs)?.[1] ?? NaN) || null,
    axisLabels: (envelope.getAttribute('axisLabels') || '').split(/\s+/).filter(Boolean),
    lower: [lower[0], lower[1]],
    upper: [upper[0], upper[1]],
    // A grid envelope need not start at 0 0, even though every coverage in the
    // exercise does.
    gridSize: [(high[0] ?? 0) - (low[0] ?? 0) + 1, (high[1] ?? 0) - (low[1] ?? 0) + 1],
    resolution: [Math.abs(offsets[0]?.[0] ?? 0), Math.abs(offsets[1]?.[1] ?? 0)],
    fields: deep(doc, 'field').map((f) => ({
      name: f.getAttribute('name') || '',
      uom: deep(f, 'uom')[0]?.getAttribute('code') || '',
    })),
  }
}

export type CoverageGrid = {
  rows: number[][]
  columns: number
  min: number
  max: number
  mean: number
  /** Grid envelope in the coverage CRS, if the service stated one. */
  bounds: { minX: number; minY: number; maxX: number; maxY: number } | null
  epsg: number | null
}

/**
 * The plain-text form of a coverage: a header, then the numbers themselves.
 *
 * This is the whole point of WCS next to WMS. A WMS hands out a picture somebody
 * else coloured; here the response *is* the measurement, and any portrayal is
 * the client's own decision.
 */
export function parseCoverageGrid(text: string): CoverageGrid | null {
  const boundsMatch = /Grid bounds:[^[]*\[\(([-\d.eE+]+),\s*([-\d.eE+]+)\),\s*\(([-\d.eE+]+),\s*([-\d.eE+]+)\)\]/.exec(
    text,
  )
  const epsgMatches = [...text.matchAll(/AUTHORITY\s*\[\s*"EPSG"\s*,\s*"?(\d+)"?\s*\]/g)]
  const rows: number[][] = []
  let inBand = false
  for (const line of text.split(/\r?\n/)) {
    const trimmed = line.trim()
    if (/^Band\s+\d+\s*:/.test(trimmed)) {
      // Only the first band: the elevation model has exactly one.
      if (inBand) break
      inBand = true
      continue
    }
    if (!inBand || !trimmed) continue
    if (!/^[-\d]/.test(trimmed)) break
    const values = trimmed.split(/\s+/).map(Number)
    if (values.some((v) => !Number.isFinite(v))) break
    rows.push(values)
  }
  if (!rows.length) return null

  let min = Infinity
  let max = -Infinity
  let sum = 0
  let count = 0
  for (const row of rows) {
    for (const value of row) {
      if (value < min) min = value
      if (value > max) max = value
      sum += value
      count += 1
    }
  }

  return {
    rows,
    columns: Math.max(...rows.map((r) => r.length)),
    min,
    max,
    mean: count ? sum / count : 0,
    bounds: boundsMatch
      ? {
          minX: Number(boundsMatch[1]),
          minY: Number(boundsMatch[2]),
          maxX: Number(boundsMatch[3]),
          maxY: Number(boundsMatch[4]),
        }
      : null,
    // The last authority in the WKT is the projected system itself.
    epsg: epsgMatches.length ? Number(epsgMatches[epsgMatches.length - 1][1]) : null,
  }
}
