import { maplibregl } from '../lib/maplibre'
import 'maplibre-gl/dist/maplibre-gl.css'
import { useEffect, useRef } from 'react'

import type { Bbox84, LngLat } from '../lib/crs'
import { lngLatToMercator } from '../lib/crs'
import { osmBaseStyle } from '../lib/map-style'

/** A WMS or WMTS layer drawn as tiles over the basemap. */
export type RasterOverlay = {
  id: string
  tiles: string
  tileSize?: number
  minzoom?: number
  maxzoom?: number
}

export type MapView = {
  bounds: Bbox84
  /** The same box in Web Mercator metres: what a GetMap request carries. */
  bbox3857: [number, number, number, number]
  zoom: number
  center: LngLat
  width: number
  height: number
}

export type MapClick = { lngLat: LngLat; point: { x: number; y: number }; view: MapView }

type Props = {
  raster?: RasterOverlay | null
  features?: GeoJSON.FeatureCollection | null
  opacity?: number
  height?: number
  fitBounds?: Bbox84 | null
  onView?: (view: MapView) => void
  onClick?: (click: MapClick) => void
  cursor?: string
}

const FEATURE_LAYERS = ['features-fill', 'features-line', 'features-point']

/**
 * The map for the OGC page: an OpenStreetMap base with one service layer on top.
 *
 * It reports its own view on every move, because that is what the exercise reads
 * off it — the BBOX, WIDTH and HEIGHT of the request the browser has just made,
 * and the pixel a GetFeatureInfo click refers to. Rotation is disabled for the
 * same reason: a WMS request is an axis-aligned box, so a rotated view could not
 * be described by one.
 */
export function OgcMap({
  raster,
  features,
  opacity = 1,
  height = 520,
  fitBounds,
  onView,
  onClick,
  cursor,
}: Props) {
  const container = useRef<HTMLDivElement | null>(null)
  const map = useRef<maplibregl.Map | null>(null)
  const handlers = useRef({ onView, onClick })
  const appliedRaster = useRef<string | null>(null)
  const appliedFit = useRef<string | null>(null)
  const ready = useRef(false)

  // Keep the callbacks fresh without re-creating the map. Writing a ref during
  // render is not allowed, so it happens after every render instead.
  useEffect(() => {
    handlers.current = { onView, onClick }
  })

  useEffect(() => {
    if (!container.current || map.current) return
    const created = new maplibregl.Map({
      container: container.current,
      style: osmBaseStyle(),
      center: [8.23, 46.8],
      zoom: 6.5,
      // Raster tiles have to be loaded as <img>, not with fetch(): the CSP pins
      // connect-src to 'self' and allows external images only. MapLibre uses an
      // HTMLImageElement exactly when it does not need to read cache headers.
      refreshExpiredTiles: false,
    })
    created.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right')
    created.addControl(new maplibregl.ScaleControl({ maxWidth: 120, unit: 'metric' }))
    created.dragRotate.disable()
    created.touchZoomRotate.disableRotation()

    const report = () => handlers.current.onView?.(readView(created))
    created.on('load', () => {
      ready.current = true
      report()
    })
    created.on('moveend', report)
    created.on('click', (event) => {
      handlers.current.onClick?.({
        lngLat: [event.lngLat.lng, event.lngLat.lat],
        point: { x: event.point.x, y: event.point.y },
        view: readView(created),
      })
    })

    map.current = created
    return () => {
      created.remove()
      map.current = null
      appliedRaster.current = null
      ready.current = false
    }
  }, [])

  // --- the service layer -------------------------------------------------
  useEffect(() => {
    const m = map.current
    if (!m) return
    const key = raster ? `${raster.id}|${raster.tiles}` : null
    whenReady(m, ready, () => {
      if (appliedRaster.current === key) return
      removeLayerAndSource(m, 'overlay-raster')
      appliedRaster.current = key
      if (!raster) return
      m.addSource('overlay-raster', {
        type: 'raster',
        tiles: [raster.tiles],
        tileSize: raster.tileSize ?? 256,
        minzoom: raster.minzoom ?? 0,
        maxzoom: raster.maxzoom ?? 22,
      })
      m.addLayer({
        id: 'overlay-raster',
        type: 'raster',
        source: 'overlay-raster',
        paint: { 'raster-opacity': opacity },
      })
      orderLayers(m)
    })
    // `raster` is memoised by the page, so this runs when the layer changes,
    // not on every render; the key check above makes a repeat a no-op anyway.
  }, [raster, opacity])

  useEffect(() => {
    const m = map.current
    if (!m) return
    whenReady(m, ready, () => {
      if (m.getLayer('overlay-raster')) m.setPaintProperty('overlay-raster', 'raster-opacity', opacity)
    })
  }, [opacity])

  // --- vector features (WFS) ---------------------------------------------
  useEffect(() => {
    const m = map.current
    if (!m) return
    whenReady(m, ready, () => {
      for (const id of ['features-fill', 'features-line', 'features-point']) {
        if (m.getLayer(id)) m.removeLayer(id)
      }
      if (m.getSource('features')) m.removeSource('features')
      if (!features) return
      m.addSource('features', { type: 'geojson', data: features })
      m.addLayer({
        id: 'features-fill',
        type: 'fill',
        source: 'features',
        filter: ['in', '$type', 'Polygon'],
        paint: { 'fill-color': '#f76707', 'fill-opacity': 0.3 },
      })
      m.addLayer({
        id: 'features-line',
        type: 'line',
        source: 'features',
        filter: ['in', '$type', 'LineString', 'Polygon'],
        paint: { 'line-color': '#e8590c', 'line-width': 1.6 },
      })
      m.addLayer({
        id: 'features-point',
        type: 'circle',
        source: 'features',
        filter: ['==', '$type', 'Point'],
        paint: {
          'circle-radius': 5,
          'circle-color': '#f76707',
          'circle-stroke-color': '#fff',
          'circle-stroke-width': 1,
        },
      })
    })
  }, [features])

  useEffect(() => {
    const m = map.current
    if (!m || !fitBounds) return
    const key = fitBounds.join(',')
    if (appliedFit.current === key) return
    appliedFit.current = key
    const [w, s, e, n] = fitBounds
    if (![w, s, e, n].every(Number.isFinite) || w === e || s === n) return
    m.fitBounds(
      [
        [w, s],
        [e, n],
      ],
      { padding: 40, maxZoom: 17, duration: 600 },
    )
  }, [fitBounds])

  useEffect(() => {
    const canvas = map.current?.getCanvas()
    if (canvas) canvas.style.cursor = cursor ?? ''
  }, [cursor])

  return <div ref={container} style={{ height, borderRadius: 8, overflow: 'hidden' }} />
}

function whenReady(m: maplibregl.Map, ready: { current: boolean }, apply: () => void): void {
  // Not isStyleLoaded(): that is also false while any source is still loading,
  // and 'load' fires only once — so an update made while the previous layer's
  // tiles were in flight would wait for an event that never comes again, which
  // is exactly what happens when a participant picks the next layer.
  if (ready.current) apply()
  else m.once('load', apply)
}

function removeLayerAndSource(m: maplibregl.Map, id: string): void {
  if (m.getLayer(id)) m.removeLayer(id)
  if (m.getSource(id)) m.removeSource(id)
}

/** Keep feature layers above the raster overlay, whatever order they arrived in. */
function orderLayers(m: maplibregl.Map): void {
  for (const id of FEATURE_LAYERS) {
    if (m.getLayer(id)) m.moveLayer(id)
  }
}

function readView(m: maplibregl.Map): MapView {
  const bounds = m.getBounds()
  const canvas = m.getCanvas()
  const sw = lngLatToMercator([bounds.getWest(), bounds.getSouth()])
  const ne = lngLatToMercator([bounds.getEast(), bounds.getNorth()])
  const center = m.getCenter()
  return {
    bounds: [bounds.getWest(), bounds.getSouth(), bounds.getEast(), bounds.getNorth()],
    bbox3857: [sw[0], sw[1], ne[0], ne[1]],
    zoom: m.getZoom(),
    center: [center.lng, center.lat],
    // CSS pixels: the same unit the click event reports, so I/J and WIDTH/HEIGHT
    // in a GetFeatureInfo request refer to the same image.
    width: canvas.clientWidth,
    height: canvas.clientHeight,
  }
}
