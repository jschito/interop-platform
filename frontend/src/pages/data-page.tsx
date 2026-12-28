import {
  Alert,
  Badge,
  Button,
  Card,
  Code,
  Group,
  ScrollArea,
  Stack,
  Table,
  Tabs,
  Text,
  Textarea,
  Title,
} from '@mantine/core'
import { useMutation, useQuery } from '@tanstack/react-query'
import { maplibregl } from '../lib/maplibre'
import 'maplibre-gl/dist/maplibre-gl.css'
import { useEffect, useRef, useState } from 'react'

import { api, errorMessage, type Layer } from '../lib/api'
import { osmBaseStyle } from '../lib/map-style'
import { useI18n } from '../state/language-context'

type TableData = { columns: string[]; rows: Record<string, unknown>[] }

export function DataPage() {
  const { t } = useI18n()
  const [selected, setSelected] = useState<Layer | null>(null)

  const { data: layers } = useQuery({
    queryKey: ['layers'],
    queryFn: async () => (await api.get<Layer[]>('/data/layers')).data,
  })

  return (
    <Stack>
      <Title order={2}>{t.data.title}</Title>
      <Text c="dimmed" size="sm">
        {t.data.intro}
      </Text>

      <Group align="flex-start" wrap="nowrap" gap="md">
        <Card withBorder w={320} style={{ flexShrink: 0 }}>
          <Title order={5} mb="xs">
            {t.data.layers}
          </Title>
          <ScrollArea h={520}>
            <Stack gap={4}>
              {(layers ?? []).map((layer) => (
                <Button
                  key={`${layer.schema_name}.${layer.table_name}.${layer.geometry_column ?? ''}`}
                  variant={
                    selected?.table_name === layer.table_name &&
                    selected?.schema_name === layer.schema_name &&
                    selected?.geometry_column === layer.geometry_column
                      ? 'light'
                      : 'subtle'
                  }
                  justify="space-between"
                  rightSection={
                    layer.geometry_column ? (
                      <Badge size="xs" variant="light">
                        {layer.geometry_type ?? 'geom'}
                      </Badge>
                    ) : null
                  }
                  onClick={() => setSelected(layer)}
                  size="compact-sm"
                  fullWidth
                >
                  <Text size="xs" truncate>
                    {layer.schema_name}.{layer.table_name}
                    {layer.geometry_column ? ` · ${layer.geometry_column}` : ''}
                  </Text>
                </Button>
              ))}
              {layers && layers.length === 0 && (
                <Text size="sm" c="dimmed">
                  {t.data.noTables}
                </Text>
              )}
            </Stack>
          </ScrollArea>
        </Card>

        <Card withBorder style={{ flex: 1, minWidth: 0 }}>
          {!selected ? (
            <Text c="dimmed">{t.data.pickLayer}</Text>
          ) : (
            <Tabs defaultValue={selected.geometry_column ? 'map' : 'rows'}>
              <Tabs.List>
                <Tabs.Tab value="map" disabled={!selected.geometry_column}>
                  {t.data.tabMap}
                </Tabs.Tab>
                <Tabs.Tab value="rows">{t.data.tabRows}</Tabs.Tab>
                <Tabs.Tab value="sql">{t.data.tabSql}</Tabs.Tab>
              </Tabs.List>

              <Tabs.Panel value="map" pt="md">
                <MapView layer={selected} />
              </Tabs.Panel>
              <Tabs.Panel value="rows" pt="md">
                <RowsView layer={selected} />
              </Tabs.Panel>
              <Tabs.Panel value="sql" pt="md">
                <SqlView layer={selected} />
              </Tabs.Panel>
            </Tabs>
          )}
        </Card>
      </Group>
    </Stack>
  )
}

function MapView({ layer }: { layer: Layer }) {
  const { t } = useI18n()
  const container = useRef<HTMLDivElement | null>(null)
  const map = useRef<maplibregl.Map | null>(null)

  const { data, isLoading, error } = useQuery({
    queryKey: ['geojson', layer.schema_name, layer.table_name, layer.geometry_column],
    queryFn: async () =>
      (
        await api.get<GeoJSON.FeatureCollection>(
          `/data/layers/${layer.schema_name}/${layer.table_name}/geojson`,
          { params: { limit: 5000, geometry_column: layer.geometry_column } },
        )
      ).data,
  })

  useEffect(() => {
    if (!container.current || map.current) return
    // OpenStreetMap basemap. This is a third-party tile fetch — the privacy policy
    // discloses it; a map without a basemap was hard to place in context.
    map.current = new maplibregl.Map({
      container: container.current,
      style: osmBaseStyle(),
      center: [8.23, 46.8],
      zoom: 6.5,
      // Tiles must load as <img>: the CSP allows external images but pins
      // connect-src to 'self', and MapLibre otherwise fetches them with fetch()
      // in order to read their cache headers.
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
    if (!m || !data) return

    const apply = () => {
      for (const id of ['features-fill', 'features-line', 'features-point']) {
        if (m.getLayer(id)) m.removeLayer(id)
      }
      if (m.getSource('features')) m.removeSource('features')

      m.addSource('features', { type: 'geojson', data })
      m.addLayer({
        id: 'features-fill',
        type: 'fill',
        source: 'features',
        filter: ['in', '$type', 'Polygon'],
        paint: { 'fill-color': '#4dabf7', 'fill-opacity': 0.35 },
      })
      m.addLayer({
        id: 'features-line',
        type: 'line',
        source: 'features',
        filter: ['in', '$type', 'LineString', 'Polygon'],
        paint: { 'line-color': '#74c0fc', 'line-width': 1.2 },
      })
      m.addLayer({
        id: 'features-point',
        type: 'circle',
        source: 'features',
        filter: ['==', '$type', 'Point'],
        paint: {
          'circle-radius': 4,
          'circle-color': '#ffd43b',
          'circle-stroke-color': '#000',
          'circle-stroke-width': 0.5,
        },
      })

      const bounds = new maplibregl.LngLatBounds()
      let any = false
      for (const feature of data.features ?? []) {
        eachCoordinate(feature.geometry, ([lng, lat]) => {
          bounds.extend([lng, lat])
          any = true
        })
      }
      if (any) m.fitBounds(bounds, { padding: 40, maxZoom: 15, duration: 0 })
    }

    if (m.isStyleLoaded()) apply()
    else m.once('load', apply)
  }, [data])

  return (
    <Stack gap="xs">
      {error && <Alert color="red">{errorMessage(error)}</Alert>}
      <div ref={container} style={{ height: 460, borderRadius: 8, overflow: 'hidden' }} />
      <Text size="xs" c="dimmed">
        {isLoading
          ? t.data.loadingGeometries
          : t.data.featureCount(String(data?.features?.length ?? 0))}{' '}
        {t.data.noBasemap}
      </Text>
    </Stack>
  )
}

function eachCoordinate(geometry: GeoJSON.Geometry | null, fn: (c: number[]) => void) {
  if (!geometry) return
  if (geometry.type === 'GeometryCollection') {
    geometry.geometries.forEach((g) => eachCoordinate(g, fn))
    return
  }
  const walk = (coords: unknown): void => {
    if (Array.isArray(coords) && typeof coords[0] === 'number') {
      fn(coords as number[])
      return
    }
    if (Array.isArray(coords)) coords.forEach(walk)
  }
  walk((geometry as { coordinates?: unknown }).coordinates)
}

function RowsView({ layer }: { layer: Layer }) {
  const { data, error } = useQuery({
    queryKey: ['rows', layer.schema_name, layer.table_name],
    queryFn: async () =>
      (
        await api.get<TableData>(
          `/data/layers/${layer.schema_name}/${layer.table_name}/rows`,
          { params: { limit: 200 } },
        )
      ).data,
  })

  if (error) return <Alert color="red">{errorMessage(error)}</Alert>
  return <ResultTable data={data} />
}

function SqlView({ layer }: { layer: Layer }) {
  const { t } = useI18n()
  const [sql, setSql] = useState(
    `SELECT * FROM ${layer.schema_name}.${layer.table_name} LIMIT 50;`,
  )
  const run = useMutation({
    mutationFn: async () =>
      (await api.post<TableData & { row_count: number; truncated: boolean }>('/data/query', {
        sql,
        max_rows: 500,
      })).data,
  })

  return (
    <Stack>
      <Textarea
        label={t.data.sqlLabel}
        description={t.data.sqlDescription}
        autosize
        minRows={4}
        value={sql}
        onChange={(e) => setSql(e.currentTarget.value)}
        styles={{ input: { fontFamily: 'var(--mantine-font-family-monospace)' } }}
      />
      <Group>
        <Button loading={run.isPending} onClick={() => run.mutate()}>
          {t.data.run}
        </Button>
        {run.data && (
          <Text size="sm" c="dimmed">
            {t.data.rowCount(String(run.data.row_count), run.data.truncated)}
          </Text>
        )}
      </Group>
      {run.error && <Alert color="red">{errorMessage(run.error)}</Alert>}
      <ResultTable data={run.data} />
    </Stack>
  )
}

function ResultTable({ data }: { data: TableData | undefined }) {
  const { t } = useI18n()
  if (!data) return null
  if (data.columns.length === 0) return <Text c="dimmed">{t.data.noRows}</Text>
  return (
    <ScrollArea h={360}>
      <Table striped withTableBorder stickyHeader fz="xs">
        <Table.Thead>
          <Table.Tr>
            {data.columns.map((c) => (
              <Table.Th key={c}>{c}</Table.Th>
            ))}
          </Table.Tr>
        </Table.Thead>
        <Table.Tbody>
          {data.rows.map((row, i) => (
            <Table.Tr key={i}>
              {data.columns.map((c) => (
                <Table.Td key={c}>
                  <Code fz="xs">{formatCell(row[c])}</Code>
                </Table.Td>
              ))}
            </Table.Tr>
          ))}
        </Table.Tbody>
      </Table>
    </ScrollArea>
  )
}

function formatCell(value: unknown): string {
  if (value === null || value === undefined) return 'NULL'
  const text = typeof value === 'object' ? JSON.stringify(value) : String(value)
  return text.length > 120 ? `${text.slice(0, 120)}…` : text
}
