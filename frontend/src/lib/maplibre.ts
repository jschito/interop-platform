/**
 * MapLibre GL, with its worker served from our own origin.
 *
 * From 6.x, maplibre-gl derives its worker's address from `import.meta.url` with a
 * computed file name, which a bundler cannot follow: after `vite build` the worker
 * would be missing and the map would stay empty. Importing the worker with `?url`
 * makes Vite emit it as an asset of our own (under /assets/, allowed by the CSP's
 * script-src 'self'); `setWorkerUrl` tells MapLibre where it is.
 * Every map component imports MapLibre from here, never from 'maplibre-gl' directly.
 */
import * as maplibregl from 'maplibre-gl'
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url'

maplibregl.setWorkerUrl(workerUrl)

export { maplibregl }
