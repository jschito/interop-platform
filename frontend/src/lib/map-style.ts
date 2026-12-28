import type { StyleSpecification } from 'maplibre-gl'

/**
 * OpenStreetMap raster basemap for the MapLibre maps.
 *
 * This is a **third-party request**: the browser fetches tiles from
 * openstreetmap.org. It is a deliberate departure from the platform's original
 * "no third-party requests" stance — a map without a basemap is hard to read,
 * and the privacy policy now discloses the tile fetch. Attribution is required by
 * the OSM licence and is shown by MapLibre's attribution control from the
 * `attribution` field below.
 */
export const OSM_ATTRIBUTION =
  '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a> contributors'

export function osmBaseStyle(): StyleSpecification {
  return {
    version: 8,
    sources: {
      osm: {
        type: 'raster',
        tiles: [
          'https://a.tile.openstreetmap.org/{z}/{x}/{y}.png',
          'https://b.tile.openstreetmap.org/{z}/{x}/{y}.png',
          'https://c.tile.openstreetmap.org/{z}/{x}/{y}.png',
        ],
        tileSize: 256,
        maxzoom: 19,
        attribution: OSM_ATTRIBUTION,
      },
    },
    layers: [{ id: 'osm', type: 'raster', source: 'osm' }],
  }
}
