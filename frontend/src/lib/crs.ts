/**
 * The coordinate reference systems the OGC page has to understand.
 *
 * An OGC service answers in whatever CRS it was asked for, and the page has to
 * put the result on a WGS 84 map. There is deliberately **no proj4 dependency**
 * here: the platform ships everything it serves, and four systems cover the
 * whole exercise — Web Mercator (the map's own), WGS 84, the Swiss LV95/LV03
 * grids, and UTM (the German elevation service). The Swiss formulas are
 * swisstopo's published approximations, accurate to about a metre, which is
 * three orders of magnitude better than a pixel on this map.
 *
 * The axis-order question lives here too, because it is the single most common
 * reason an OGC request comes back empty: `EPSG:4326` officially means
 * latitude first, and WMS 1.3.0 and WFS 2.0 honour that, while WMS 1.1.1 and
 * everyday GeoJSON use longitude first.
 */

export type LngLat = [number, number]
/** [west, south, east, north] in degrees. */
export type Bbox84 = [number, number, number, number]

export const EARTH_RADIUS = 6378137
const MAX_MERCATOR_LAT = 85.051129

// ------------------------------------------------------------ Web Mercator

export function lngLatToMercator([lng, lat]: LngLat): [number, number] {
  const clamped = Math.max(-MAX_MERCATOR_LAT, Math.min(MAX_MERCATOR_LAT, lat))
  return [
    (lng * Math.PI * EARTH_RADIUS) / 180,
    EARTH_RADIUS * Math.log(Math.tan(Math.PI / 4 + (clamped * Math.PI) / 360)),
  ]
}

export function mercatorToLngLat([x, y]: [number, number]): LngLat {
  return [
    (x * 180) / (Math.PI * EARTH_RADIUS),
    (2 * Math.atan(Math.exp(y / EARTH_RADIUS)) - Math.PI / 2) * (180 / Math.PI),
  ]
}

/** The XYZ tile a position falls into — the arithmetic behind a WMTS tile URL. */
export function tileIndex(lng: number, lat: number, zoom: number): { x: number; y: number } {
  const n = 2 ** zoom
  const latRad = (lat * Math.PI) / 180
  return {
    x: Math.floor(((lng + 180) / 360) * n),
    y: Math.floor(
      ((1 - Math.log(Math.tan(latRad) + 1 / Math.cos(latRad)) / Math.PI) / 2) * n,
    ),
  }
}

// -------------------------------------------------------------- Swiss grids

/**
 * LV95 (EPSG:2056) → WGS 84, swisstopo's approximate formula.
 * LV03 (EPSG:21781) is the same grid with the false origin removed.
 */
export function lv95ToWgs84(east: number, north: number): LngLat {
  const y = (east - 2600000) / 1000000
  const x = (north - 1200000) / 1000000
  const lambda =
    2.6779094 +
    4.728982 * y +
    0.791484 * y * x +
    0.1306 * y * x * x -
    0.0436 * y * y * y
  const phi =
    16.9023892 +
    3.238272 * x -
    0.270978 * y * y -
    0.002528 * x * x -
    0.0447 * y * y * x -
    0.014 * x * x * x
  return [(lambda * 100) / 36, (phi * 100) / 36]
}

export function lv03ToWgs84(east: number, north: number): LngLat {
  return lv95ToWgs84(east + 2000000, north + 1000000)
}

export function wgs84ToLv95(lng: number, lat: number): [number, number] {
  const phi = (lat * 3600 - 169028.66) / 10000
  const lambda = (lng * 3600 - 26782.5) / 10000
  const east =
    2600072.37 +
    211455.93 * lambda -
    10938.51 * lambda * phi -
    0.36 * lambda * phi * phi -
    44.54 * lambda * lambda * lambda
  const north =
    1200147.07 +
    308807.95 * phi +
    3745.25 * lambda * lambda +
    76.63 * phi * phi -
    194.56 * lambda * lambda * phi +
    119.79 * phi * phi * phi
  return [east, north]
}

// --------------------------------------------------------------------- UTM

/**
 * UTM → WGS 84 (Snyder's series, WGS 84 / GRS 80 ellipsoid).
 * Used for the German elevation coverage, which is published in ETRS89 / UTM 32N.
 */
export function utmToWgs84(
  easting: number,
  northing: number,
  zone: number,
  northernHemisphere = true,
): LngLat {
  const a = 6378137
  const f = 1 / 298.257223563
  const k0 = 0.9996
  const e2 = f * (2 - f)
  const ep2 = e2 / (1 - e2)
  const e1 = (1 - Math.sqrt(1 - e2)) / (1 + Math.sqrt(1 - e2))

  const x = easting - 500000
  const y = northernHemisphere ? northing : northing - 10000000
  const m = y / k0
  const mu = m / (a * (1 - e2 / 4 - (3 * e2 ** 2) / 64 - (5 * e2 ** 3) / 256))
  const phi1 =
    mu +
    ((3 * e1) / 2 - (27 * e1 ** 3) / 32) * Math.sin(2 * mu) +
    ((21 * e1 ** 2) / 16 - (55 * e1 ** 4) / 32) * Math.sin(4 * mu) +
    ((151 * e1 ** 3) / 96) * Math.sin(6 * mu) +
    ((1097 * e1 ** 4) / 512) * Math.sin(8 * mu)

  const sinPhi1 = Math.sin(phi1)
  const cosPhi1 = Math.cos(phi1)
  const tanPhi1 = Math.tan(phi1)
  const c1 = ep2 * cosPhi1 ** 2
  const t1 = tanPhi1 ** 2
  const n1 = a / Math.sqrt(1 - e2 * sinPhi1 ** 2)
  const r1 = (a * (1 - e2)) / (1 - e2 * sinPhi1 ** 2) ** 1.5
  const d = x / (n1 * k0)

  const lat =
    phi1 -
    ((n1 * tanPhi1) / r1) *
      (d ** 2 / 2 -
        ((5 + 3 * t1 + 10 * c1 - 4 * c1 ** 2 - 9 * ep2) * d ** 4) / 24 +
        ((61 + 90 * t1 + 298 * c1 + 45 * t1 ** 2 - 252 * ep2 - 3 * c1 ** 2) * d ** 6) / 720)
  const lng =
    (d -
      ((1 + 2 * t1 + c1) * d ** 3) / 6 +
      ((5 - 2 * c1 + 28 * t1 - 3 * c1 ** 2 + 8 * ep2 + 24 * t1 ** 2) * d ** 5) / 120) /
    cosPhi1

  const lon0 = ((zone - 1) * 6 - 180 + 3) * (Math.PI / 180)
  return [((lon0 + lng) * 180) / Math.PI, (lat * 180) / Math.PI]
}

// ------------------------------------------------- CRS identifiers and boxes

export type CrsInfo = {
  /** What the service was told, verbatim. */
  raw: string
  /** EPSG code, if the identifier names one. */
  code: number | null
  /** True when coordinates in this CRS are ordered latitude/northing first. */
  latFirst: boolean
  /** Can this page turn coordinates in it into WGS 84? */
  supported: boolean
}

/**
 * Understand `EPSG:4326`, `urn:ogc:def:crs:EPSG::4326`, the OGC URI form and
 * `CRS:84` — and decide whether the axes are swapped.
 *
 * The rule is the whole trap in one line: a *short* code like `EPSG:4326` has
 * always been used longitude-first in practice, while the URN and URI forms mean
 * the authority's own order, which for geographic EPSG codes is latitude first.
 * `CRS:84` exists precisely to say "WGS 84, longitude first" unambiguously.
 */
export function parseCrs(raw: string): CrsInfo {
  const text = (raw || '').trim()
  const upper = text.toUpperCase()
  if (!text) return { raw: text, code: null, latFirst: false, supported: false }

  if (upper === 'CRS:84' || upper === 'URN:OGC:DEF:CRS:OGC:1.3:CRS84' || upper.endsWith(':CRS84')) {
    return { raw: text, code: 4326, latFirst: false, supported: true }
  }

  const urn = /^URN:OGC:DEF:CRS:EPSG:[^:]*:(\d+)$/.exec(upper)
  const uri = /^HTTPS?:\/\/WWW\.OPENGIS\.NET\/DEF\/CRS\/EPSG\/[^/]*\/(\d+)$/.exec(upper)
  const short = /^EPSG:(\d+)$/.exec(upper)
  const code = Number(urn?.[1] ?? uri?.[1] ?? short?.[1] ?? NaN)
  if (!Number.isFinite(code)) return { raw: text, code: null, latFirst: false, supported: false }

  // Only geographic systems are ever ordered latitude-first in practice, and only
  // when addressed by their authoritative identifier.
  const geographic = code === 4326 || code === 4258 || code === 4149
  const latFirst = geographic && Boolean(urn || uri)
  return { raw: text, code, latFirst, supported: toWgs84(code) !== null }
}

type Converter = (x: number, y: number) => LngLat

/** The converter for an EPSG code, or null if the page cannot place it. */
export function toWgs84(code: number | null): Converter | null {
  if (code === null) return null
  if (code === 4326 || code === 4258 || code === 4149) return (x, y) => [x, y]
  if (code === 3857 || code === 900913 || code === 102100 || code === 3785) {
    return (x, y) => mercatorToLngLat([x, y])
  }
  if (code === 2056) return lv95ToWgs84
  if (code === 21781) return lv03ToWgs84
  // ETRS89 / UTM zones 28N–38N and WGS 84 / UTM zones 1N–60N.
  if (code >= 25828 && code <= 25838) return (x, y) => utmToWgs84(x, y, code - 25800)
  if (code >= 32601 && code <= 32660) return (x, y) => utmToWgs84(x, y, code - 32600)
  if (code >= 32701 && code <= 32760) return (x, y) => utmToWgs84(x, y, code - 32700, false)
  return null
}

/**
 * A bounding box as a service reads it, turned into map corners.
 *
 * `values` are the four numbers in the request, in the order they were written;
 * `crs` decides what they mean. Returns the corner ring MapLibre wants for an
 * image overlay (top-left, top-right, bottom-right, bottom-left) plus the
 * geographic box, or null if the CRS is one this page cannot place.
 */
export function bboxToCorners(
  values: [number, number, number, number],
  crs: CrsInfo,
): { corners: [LngLat, LngLat, LngLat, LngLat]; bbox84: Bbox84 } | null {
  const convert = toWgs84(crs.code)
  if (!convert) return null
  const [a, b, c, d] = values
  // Latitude-first means the numbers read min-y, min-x, max-y, max-x.
  const [minX, minY, maxX, maxY] = crs.latFirst ? [b, a, d, c] : [a, b, c, d]

  const topLeft = convert(minX, maxY)
  const topRight = convert(maxX, maxY)
  const bottomRight = convert(maxX, minY)
  const bottomLeft = convert(minX, minY)
  const lngs = [topLeft[0], topRight[0], bottomRight[0], bottomLeft[0]]
  const lats = [topLeft[1], topRight[1], bottomRight[1], bottomLeft[1]]
  return {
    corners: [topLeft, topRight, bottomRight, bottomLeft],
    bbox84: [Math.min(...lngs), Math.min(...lats), Math.max(...lngs), Math.max(...lats)],
  }
}
