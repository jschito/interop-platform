import { maplibregl } from '../lib/maplibre'
import 'maplibre-gl/dist/maplibre-gl.css'
import { useEffect, useRef } from 'react'

import { osmBaseStyle } from '../lib/map-style'

export type MapPoint = { lng: number; lat: number; label: string }

/**
 * Plots the point results of a SPARQL query on an OpenStreetMap basemap. Used
 * for Wikidata results that carry a P625 coordinate (a `Point(lon lat)` WKT
 * literal); the basemap is the one third-party request a map page makes, and the
 * privacy policy discloses it.
 */
export function SparqlMap({ points }: { points: MapPoint[] }) {
  const container = useRef<HTMLDivElement | null>(null)
  const map = useRef<maplibregl.Map | null>(null)

  useEffect(() => {
    if (!container.current || map.current) return
    map.current = new maplibregl.Map({
      container: container.current,
      style: osmBaseStyle(),
      center: [8.23, 46.8],
      zoom: 6.5,
      // Load tiles with <img> rather than fetch(): the CSP allows external
      // images (img-src https:) but pins connect-src to 'self'. MapLibre only
      // uses an HTMLImageElement when it does not have to read cache headers.
      refreshExpiredTiles: false,
    })
    map.current.addControl(new maplibregl.NavigationControl(), 'top-right')
    return () => {
      map.current?.remove()
      map.current = null
    }
  }, [])

  useEffect(() => {
    const m = map.current
    if (!m) return
    const apply = () => {
      if (m.getLayer('pts')) m.removeLayer('pts')
      if (m.getSource('pts')) m.removeSource('pts')
      m.addSource('pts', {
        type: 'geojson',
        data: {
          type: 'FeatureCollection',
          features: points.map((p) => ({
            type: 'Feature',
            geometry: { type: 'Point', coordinates: [p.lng, p.lat] },
            properties: { label: p.label },
          })),
        },
      })
      m.addLayer({
        id: 'pts',
        type: 'circle',
        source: 'pts',
        paint: {
          'circle-radius': 5,
          'circle-color': '#ffd43b',
          'circle-stroke-color': '#000',
          'circle-stroke-width': 0.5,
        },
      })
      const bounds = new maplibregl.LngLatBounds()
      let any = false
      for (const p of points) {
        bounds.extend([p.lng, p.lat])
        any = true
      }
      if (any) m.fitBounds(bounds, { padding: 48, maxZoom: 12, duration: 0 })
    }
    if (m.isStyleLoaded()) apply()
    else m.once('load', apply)
  }, [points])

  return <div ref={container} style={{ height: 380, borderRadius: 8, overflow: 'hidden' }} />
}

/** WKT `Point(lon lat)` → [lng, lat]. Wikidata stores P625 in this axis order. */
export function parseWktPoint(value: string): [number, number] | null {
  const match = /^\s*Point\(\s*(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)\s*\)\s*$/i.exec(value)
  if (!match) return null
  const lng = Number(match[1])
  const lat = Number(match[2])
  return Number.isFinite(lng) && Number.isFinite(lat) ? [lng, lat] : null
}
