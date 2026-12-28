import {
  Alert,
  Anchor,
  Badge,
  Button,
  Card,
  Code,
  Grid,
  Group,
  NumberInput,
  ScrollArea,
  Select,
  SimpleGrid,
  Slider,
  Stack,
  Switch,
  Table,
  Tabs,
  Text,
  TextInput,
  Title,
  UnstyledButton,
} from '@mantine/core'
import { useMutation } from '@tanstack/react-query'
import { useEffect, useMemo, useState, type ReactNode } from 'react'

import { HintText } from '../components/hint-text'
import { OgcBuilder } from '../components/ogc-builder'
import { OgcMap, type MapClick, type MapView } from '../components/ogc-map'
import { WcsGrid } from '../components/wcs-grid'
import type { Messages } from '../i18n'
import { formatBytes } from '../lib/api'
import { tileIndex, toWgs84, type Bbox84 } from '../lib/crs'
import * as ogc from '../lib/ogc'
import { useOgcError } from '../lib/ogc-error'
import { useI18n } from '../state/language-context'

/**
 * OGC web services — the module for interoperability through interfaces.
 *
 * Everything on this page is a real request to a real service, shown as the URL
 * it is. The two tabs are the two halves of the idea: a service *describes
 * itself* (GetCapabilities, then use what it offers), and a request is *just a
 * URL* (change a parameter, see what comes back — including when it is wrong).
 *
 * Which requests go through the API and which are made by the browser is a
 * deliberate split, documented in backend/app/services/ogc.py: pictures are
 * loaded by the browser, documents by the server.
 */
export function OgcPage() {
  const { t } = useI18n()
  return (
    <Stack>
      <Title order={2}>{t.ogc.title}</Title>
      <Text c="dimmed" size="sm" component="div">
        <HintText>{t.ogc.intro}</HintText>
      </Text>
      <ServiceFamily />
      <Tabs defaultValue="explore" keepMounted={false}>
        <Tabs.List>
          <Tabs.Tab value="explore">{t.ogc.tabExplore}</Tabs.Tab>
          <Tabs.Tab value="builder">{t.ogc.tabBuilder}</Tabs.Tab>
        </Tabs.List>
        <Tabs.Panel value="explore" pt="md">
          <ExploreTab />
        </Tabs.Panel>
        <Tabs.Panel value="builder" pt="md">
          <OgcBuilder />
        </Tabs.Panel>
      </Tabs>
    </Stack>
  )
}

function ServiceFamily() {
  const { t } = useI18n()
  const cards = [t.ogc.family.wms, t.ogc.family.wmts, t.ogc.family.wfs, t.ogc.family.wcs]
  return (
    <Card withBorder>
      <SimpleGrid cols={{ base: 1, sm: 2, lg: 4 }} spacing="lg">
        {cards.map((card) => (
          <div key={card.title}>
            <Text fw={600} size="sm" mb={4}>
              {card.title}
            </Text>
            <Text size="sm" c="dimmed" component="div">
              <HintText>{card.text}</HintText>
            </Text>
          </div>
        ))}
      </SimpleGrid>
      <Text size="xs" c="dimmed" mt="md" component="div">
        <HintText>{t.ogc.grammar}</HintText>
      </Text>
    </Card>
  )
}

// ------------------------------------------------------------- the services

type Curated = {
  key: keyof Messages['ogc']['services']
  kind: ogc.ServiceKind
  base: string
  /** Pre-selected layer: the one the exercise starts from. */
  suggested?: string
  /** The service translates its titles when asked with `lang`. */
  lang?: boolean
}

const SERVICES: Curated[] = [
  { key: 'chWms', kind: 'WMS', base: 'https://wms.geo.admin.ch/', suggested: 'ch.babs.kulturgueter', lang: true },
  {
    key: 'chWmts',
    kind: 'WMTS',
    base: 'https://wmts.geo.admin.ch/EPSG/3857/1.0.0/WMTSCapabilities.xml',
    suggested: 'ch.swisstopo.pixelkarte-farbe',
    lang: true,
  },
  { key: 'avWms', kind: 'WMS', base: 'https://geodienste.ch/db/av_0/deu', suggested: 'LCSF' },
  {
    key: 'zhWfs',
    kind: 'WFS',
    base: 'https://maps.zh.ch/wfs/OGDZHWFS',
    suggested: 'ms:ogd-0368_giszhpub_arv_kaz_denkmalschutzobjekte_p',
  },
  { key: 'avWfs', kind: 'WFS', base: 'https://geodienste.ch/db/av_0/deu', suggested: 'ms:LCSF' },
  {
    key: 'bkgWcs',
    kind: 'WCS',
    base: 'https://sgx.geodatenzentrum.de/wcs_dgm200_inspire',
    suggested: 'dgm200_inspire__EL.GridCoverage',
  },
  { key: 'osmWms', kind: 'WMS', base: 'https://ows.terrestris.de/osm/service', suggested: 'OSM-WMS' },
]

const KINDS: ogc.ServiceKind[] = ['WMS', 'WMTS', 'WFS', 'WCS']

type Subset = { axis: string; min: number; max: number }
/** A stable empty object, so the memos below do not see a new one each render. */
const NO_DIMENSIONS: Record<string, string> = {}

/**
 * Picks the service; everything downstream lives in {@link ServiceExplorer}.
 *
 * The split exists so the explorer can be remounted by key when the service
 * changes: selection, results, scroll positions and in-flight state then reset
 * by construction, with no list of things to remember to clear.
 */
function ExploreTab() {
  const { t } = useI18n()
  const [serviceKey, setServiceKey] = useState<string>(SERVICES[0].key)
  const [ownUrl, setOwnUrl] = useState('')
  const [ownKind, setOwnKind] = useState<ogc.ServiceKind>('WMS')
  const [hosts, setHosts] = useState<string[]>([])

  const service = SERVICES.find((entry) => entry.key === serviceKey) ?? null
  const kind = service?.kind ?? ownKind
  const base = service?.base ?? ownUrl.trim()

  useEffect(() => {
    ogc.fetchAllowedHosts().then(setHosts).catch(() => setHosts([]))
  }, [])

  // Rendered by the explorer inside its first card, but owned here: typing a URL
  // must not remount the explorer, or the field would lose focus on every key.
  const picker = (
    <>
      <Select
        label={t.ogc.service}
        data={[
          ...SERVICES.map((entry) => ({
            value: entry.key,
            label: t.ogc.services[entry.key].label,
          })),
          { value: 'own', label: t.ogc.serviceOwn },
        ]}
        value={serviceKey}
        onChange={(value) => value && setServiceKey(value)}
      />
      {service ? (
        <Text size="xs" c="dimmed">
          {t.ogc.services[service.key].text}
        </Text>
      ) : (
        <>
          <Group grow align="flex-end">
            <TextInput
              label={t.ogc.ownUrl}
              placeholder="https://…"
              value={ownUrl}
              onChange={(event) => setOwnUrl(event.currentTarget.value)}
            />
            <Select
              label={t.ogc.ownKind}
              data={KINDS}
              value={ownKind}
              onChange={(value) => value && setOwnKind(value as ogc.ServiceKind)}
              maw={120}
            />
          </Group>
          <Text size="xs" c="dimmed">
            {t.ogc.allowedHosts(hosts.join(', '))}
          </Text>
        </>
      )}
    </>
  )

  // The language is deliberately not part of the key: Exercise W.2 asks the
  // student to switch it and fetch again, so the document already on screen has
  // to survive the switch until they press the button.
  return (
    <ServiceExplorer
      key={`${serviceKey}|${ownKind}`}
      picker={picker}
      service={service}
      kind={kind}
      base={base}
    />
  )
}

function ServiceExplorer({
  picker,
  service,
  kind,
  base,
}: {
  picker: ReactNode
  service: Curated | null
  kind: ogc.ServiceKind
  base: string
}) {
  const { t, lang } = useI18n()
  const describeError = useOgcError()

  const [picked, setPicked] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [showXml, setShowXml] = useState(false)
  const [opacity, setOpacity] = useState(0.85)
  const [count, setCount] = useState(200)
  const [swapAxes, setSwapAxes] = useState(false)
  const [view, setView] = useState<MapView | null>(null)
  // Everything below is scoped to the layer it was chosen for, so a change of
  // layer needs no reset: what belongs to another layer is simply not read.
  const [styleEdit, setStyleEdit] = useState<{ layerId: string; value: string } | null>(null)
  const [dimensionEdit, setDimensionEdit] = useState<{
    layerId: string
    values: Record<string, string>
  } | null>(null)
  const [subsetEdit, setSubsetEdit] = useState<{ layerId: string; subsets: Subset[] } | null>(null)
  const [manualFit, setManualFit] = useState<{ layerId: string; bbox: Bbox84 } | null>(null)

  const capabilitiesUrl = useMemo(() => {
    if (!base) return ''
    try {
      return ogc.capabilitiesUrl(kind, base, service?.lang ? lang : undefined)
    } catch {
      return ''
    }
  }, [base, kind, service, lang])

  const capabilities = useMutation({
    mutationFn: async () => {
      const envelope = await ogc.fetchOgc(capabilitiesUrl)
      if (envelope.body === null) {
        throw new Error(t.ogc.errors.notADocument(envelope.content_type || '—'))
      }
      // The envelope's URL is where the document actually came from, which is
      // the right fallback for a service that publishes no operation URL.
      return { base, envelope, parsed: ogc.parseCapabilities(kind, envelope.body, envelope.url) }
    },
  })
  // A document belongs to the address it was fetched from: editing the URL of a
  // self-entered service drops it without an effect having to clear anything.
  const caps = capabilities.data?.base === base ? capabilities.data : null
  const parsed = caps?.parsed ?? null

  const entries = useMemo(() => (parsed ? ogc.layerEntries(parsed) : []), [parsed])
  const suggestedId = useMemo(
    () => entries.find((entry) => entry.id === service?.suggested)?.id ?? null,
    [entries, service],
  )
  // Derived, not assigned in an effect: the exercise's layer is preselected, an
  // explicit pick wins, and a pick that the current document does not contain
  // falls back instead of pointing at nothing.
  const selectedId = picked && entries.some((entry) => entry.id === picked) ? picked : suggestedId

  const filtered = useMemo(() => {
    const needle = search.trim().toLowerCase()
    if (!needle) return entries
    return entries.filter(
      (entry) =>
        entry.id.toLowerCase().includes(needle) || entry.title.toLowerCase().includes(needle),
    )
  }, [entries, search])

  const wms = parsed?.kind === 'WMS' ? parsed : null
  const wmts = parsed?.kind === 'WMTS' ? parsed : null
  const wfs = parsed?.kind === 'WFS' ? parsed : null
  const wcs = parsed?.kind === 'WCS' ? parsed : null

  const wmsLayer = wms && selectedId ? wms.layers.find((l) => l.name === selectedId) ?? null : null
  const wmtsLayer =
    wmts && selectedId ? wmts.layers.find((l) => l.identifier === selectedId) ?? null : null
  const wfsType =
    wfs && selectedId ? wfs.featureTypes.find((f) => f.name === selectedId) ?? null : null

  const style = styleEdit?.layerId === selectedId ? styleEdit.value : ''
  const dimensions = dimensionEdit?.layerId === selectedId ? dimensionEdit.values : NO_DIMENSIONS

  const wmtsTiles = useMemo(
    () => (wmts && wmtsLayer ? ogc.wmtsTiles(wmts, wmtsLayer, { dimensions }) : null),
    [wmts, wmtsLayer, dimensions],
  )

  const raster = useMemo(() => {
    if (wms && wmsLayer) {
      return {
        id: `${wmsLayer.name}|${style}`,
        tiles: ogc.wmsTileTemplate(wms, wmsLayer.name, { style }),
      }
    }
    if (wmtsTiles && 'tiles' in wmtsTiles) {
      return {
        id: `${selectedId}|${JSON.stringify(dimensions)}`,
        tiles: wmtsTiles.tiles.template,
        minzoom: wmtsTiles.tiles.minzoom,
        maxzoom: wmtsTiles.tiles.maxzoom,
      }
    }
    return null
  }, [wms, wmsLayer, style, wmtsTiles, selectedId, dimensions])

  // --- GetFeatureInfo ----------------------------------------------------
  const info = useMutation({
    mutationFn: async (click: MapClick) => {
      if (!wms || !wmsLayer) return null
      const url = ogc.wmsGetFeatureInfoUrl(wms, wmsLayer.name, {
        bbox3857: click.view.bbox3857,
        width: click.view.width,
        height: click.view.height,
        i: click.point.x,
        j: click.point.y,
      })
      return { layerId: wmsLayer.name, url, envelope: await ogc.fetchOgc(url) }
    },
  })
  const infoData = info.data?.layerId === selectedId ? info.data : null

  // --- WFS ---------------------------------------------------------------
  const describeType = useMutation({
    mutationFn: async () => {
      if (!wfs || !selectedId) return null
      const url = ogc.wfsDescribeUrl(wfs, selectedId)
      const envelope = await ogc.fetchOgc(url)
      if (envelope.body === null) throw new Error(t.ogc.errors.notADocument(envelope.content_type))
      return { layerId: selectedId, url, fields: ogc.parseDescribeFeatureType(envelope.body) }
    },
  })
  const describeTypeData = describeType.data?.layerId === selectedId ? describeType.data : null

  const features = useMutation({
    mutationFn: async () => {
      if (!wfs || !selectedId || !view) return null
      const outputFormat = ogc.wfsJsonFormat(wfs)
      if (!outputFormat) throw new Error(t.ogc.noJsonOutput)
      const url = ogc.wfsGetFeatureUrl(wfs, selectedId, {
        bbox84: view.bounds,
        count,
        outputFormat,
        swapAxes,
      })
      const envelope = await ogc.fetchOgc(url)
      if (envelope.body === null) throw new Error(t.ogc.errors.notADocument(envelope.content_type))
      let collection: GeoJSON.FeatureCollection
      try {
        collection = JSON.parse(envelope.body) as GeoJSON.FeatureCollection
      } catch {
        // Not JSON: a conforming service reports its complaint as an XML exception.
        const exception = ogc.serviceExceptionText(ogc.parseXml(envelope.body))
        throw new Error(exception ?? t.ogc.errors.badXml)
      }
      // Valid JSON is not necessarily a feature collection — services report
      // errors as JSON too. Catching it here rather than in the render keeps a
      // surprising answer from taking the whole page down.
      if (!Array.isArray(collection?.features)) {
        throw new Error(t.ogc.errors.notFeatures)
      }
      const swapped = ogc.detectSwappedCoordinates(collection, view.bounds)
      return {
        layerId: selectedId,
        url,
        swapped,
        collection: swapped ? ogc.swapGeoJsonCoordinates(collection) : collection,
      }
    },
  })
  const featuresData = features.data?.layerId === selectedId ? features.data : null

  // --- WCS ---------------------------------------------------------------
  const describeCoverage = useMutation({
    mutationFn: async () => {
      if (!wcs || !selectedId) return null
      const url = ogc.wcsDescribeUrl(base, selectedId, wcs.version)
      const envelope = await ogc.fetchOgc(url)
      if (envelope.body === null) throw new Error(t.ogc.errors.notADocument(envelope.content_type))
      return { layerId: selectedId, url, description: ogc.parseCoverageDescription(envelope.body) }
    },
  })
  const description =
    describeCoverage.data?.layerId === selectedId ? describeCoverage.data.description : null

  // A 20 km window in the middle of the coverage: small enough to come back in a
  // moment, large enough to show relief. Derived from the description, so it
  // appears with it and an edit simply takes precedence.
  const defaultSubsets = useMemo<Subset[]>(() => {
    if (!description) return []
    const half = 10000
    const centre: [number, number] = [
      (description.lower[0] + description.upper[0]) / 2,
      (description.lower[1] + description.upper[1]) / 2,
    ]
    return [
      { axis: description.axisLabels[0] ?? 'E', min: centre[0] - half, max: centre[0] + half },
      { axis: description.axisLabels[1] ?? 'N', min: centre[1] - half, max: centre[1] + half },
    ]
  }, [description])
  const subsets = subsetEdit?.layerId === selectedId ? subsetEdit.subsets : defaultSubsets

  const coverage = useMutation({
    mutationFn: async () => {
      if (!wcs || !selectedId || subsets.length < 2) return null
      const url = ogc.wcsGetCoverageUrl(base, selectedId, {
        format: 'text/plain',
        subsets,
        version: wcs.version,
      })
      const envelope = await ogc.fetchOgc(url)
      if (envelope.body === null) throw new Error(t.ogc.errors.notADocument(envelope.content_type))
      const grid = ogc.parseCoverageGrid(envelope.body)
      if (!grid) {
        const exception = ogc.serviceExceptionText(ogc.parseXml(envelope.body))
        throw new Error(exception ?? t.ogc.errors.badXml)
      }
      return { layerId: selectedId, url, grid }
    },
  })
  const coverageData = coverage.data?.layerId === selectedId ? coverage.data : null

  const coverageFootprint = useMemo(() => {
    const convert = toWgs84(description?.epsg ?? null)
    if (!convert || subsets.length < 2) return null
    const [x, y] = subsets
    const ring = [
      convert(x.min, y.max),
      convert(x.max, y.max),
      convert(x.max, y.min),
      convert(x.min, y.min),
    ]
    const bbox: Bbox84 = [
      Math.min(...ring.map((p) => p[0])),
      Math.min(...ring.map((p) => p[1])),
      Math.max(...ring.map((p) => p[0])),
      Math.max(...ring.map((p) => p[1])),
    ]
    const collection: GeoJSON.FeatureCollection = {
      type: 'FeatureCollection',
      features: [
        {
          type: 'Feature',
          properties: {},
          geometry: { type: 'Polygon', coordinates: [[...ring, ring[0]]] },
        },
      ],
    }
    return { collection, bbox }
  }, [description, subsets])

  const selectedBbox = wmsLayer?.bbox84 ?? wmtsLayer?.bbox84 ?? wfsType?.bbox84 ?? null
  // The coverage window follows its subsets unless the participant has zoomed
  // to a layer's own extent — again derived rather than pushed by an effect.
  const fitBounds =
    manualFit?.layerId === selectedId ? manualFit.bbox : coverageFootprint?.bbox ?? null
  const mapFeatures = featuresData?.collection ?? coverageFootprint?.collection ?? null

  return (
    <Grid>
      <Grid.Col span={{ base: 12, lg: 5 }}>
        <Stack>
          {/* ---------------------------------------------------- step 1 */}
          <Card withBorder>
            <Stack gap="sm">
              <Text fw={600}>{t.ogc.step1}</Text>
              {picker}
              {capabilitiesUrl && (
                <UrlBlock label={t.ogc.request} url={capabilitiesUrl} openLabel={t.ogc.openRaw} />
              )}
              <Group>
                <Button
                  onClick={() => capabilities.mutate()}
                  loading={capabilities.isPending}
                  disabled={!capabilitiesUrl}
                >
                  {t.ogc.send}
                </Button>
              </Group>
              <Text size="xs" c="dimmed">
                {t.ogc.proxyNote}
              </Text>
              {capabilities.error && <Alert color="red">{describeError(capabilities.error)}</Alert>}
            </Stack>
          </Card>

          {/* ---------------------------------------------------- step 2 */}
          {parsed && caps && (
            <Card withBorder>
              <Stack gap="sm">
                <Group justify="space-between" align="flex-start">
                  <Text fw={600}>{t.ogc.step2}</Text>
                  <Group gap={6}>
                    <Badge variant="light">
                      {t.ogc.fetched(
                        formatBytes(caps.envelope.size),
                        caps.envelope.elapsed_ms,
                      )}
                    </Badge>
                    {caps.envelope.cached && (
                      <Badge variant="light" color="gray">
                        {t.ogc.cached}
                      </Badge>
                    )}
                  </Group>
                </Group>

                <div>
                  <Text fw={600} size="sm">
                    {parsed.title || '—'}
                  </Text>
                  {parsed.abstract && (
                    <Text size="xs" c="dimmed" lineClamp={4}>
                      {parsed.abstract}
                    </Text>
                  )}
                </div>

                <Table fz="xs" verticalSpacing={2} withRowBorders={false}>
                  <Table.Tbody>
                    <MetaRow label={t.ogc.meta.version} value={parsed.version} />
                    <MetaRow label={t.ogc.meta.provider} value={parsed.provider} />
                    <MetaRow label={t.ogc.meta.layers} value={String(entries.length)} />
                    {parsed.kind === 'WMS' && (
                      <>
                        <MetaRow label={t.ogc.meta.formats} value={parsed.getMapFormats.join(', ')} />
                        <MetaRow label={t.ogc.meta.infoFormats} value={parsed.infoFormats.join(', ')} />
                        <MetaRow label={t.ogc.meta.crs} value={parsed.crs.join(', ')} />
                        <MetaRow label={t.ogc.meta.fees} value={parsed.accessConstraints || parsed.fees} />
                      </>
                    )}
                    {parsed.kind === 'WFS' && (
                      <MetaRow label={t.ogc.meta.outputFormats} value={parsed.outputFormats.join(', ')} />
                    )}
                    {parsed.kind === 'WCS' && (
                      <MetaRow label={t.ogc.meta.formats} value={parsed.formats.join(', ')} />
                    )}
                  </Table.Tbody>
                </Table>

                <Group justify="space-between">
                  <Anchor component="button" type="button" size="xs" onClick={() => setShowXml((v) => !v)}>
                    {showXml ? t.ogc.hideXml : t.ogc.showXml}
                  </Anchor>
                </Group>
                {showXml && caps.envelope.body && (
                  <div>
                    <ScrollArea.Autosize mah={320}>
                      <Code block fz={10}>
                        {caps.envelope.body.split('\n').slice(0, 400).join('\n')}
                      </Code>
                    </ScrollArea.Autosize>
                    <Text size="xs" c="dimmed" mt={4}>
                      {t.ogc.xmlTruncated(400)}
                    </Text>
                  </div>
                )}

                <TextInput
                  label={t.ogc.search}
                  value={search}
                  onChange={(event) => setSearch(event.currentTarget.value)}
                />
                <Text size="xs" c="dimmed">
                  {t.ogc.shown(Math.min(filtered.length, 200), entries.length)}
                </Text>
                <ScrollArea h={220}>
                  <Stack gap={2}>
                    {filtered.slice(0, 200).map((entry, index) => (
                      <UnstyledButton
                        // A WMS may publish the same layer name in two branches of
                        // its tree — geo.admin.ch does — so the name alone is not
                        // a unique key.
                        key={`${entry.id}|${index}`}
                        onClick={() => setPicked(entry.id)}
                        style={{
                          padding: '3px 8px',
                          paddingLeft: 8 + entry.depth * 10,
                          borderRadius: 6,
                          background:
                            selectedId === entry.id ? 'var(--mantine-color-blue-light)' : undefined,
                        }}
                      >
                        <Text size="xs" fw={selectedId === entry.id ? 600 : 400} lineClamp={1}>
                          {entry.title}
                        </Text>
                        <Text size="xs" c="dimmed" lineClamp={1} ff="monospace" fz={10}>
                          {entry.id}
                        </Text>
                      </UnstyledButton>
                    ))}
                  </Stack>
                </ScrollArea>
              </Stack>
            </Card>
          )}

          {/* ---------------------------------------------------- step 3 */}
          {parsed && (
            <Card withBorder>
              <Stack gap="sm">
                <Text fw={600}>{t.ogc.step3}</Text>
                {!selectedId && <Text size="sm" c="dimmed">{t.ogc.pickLayer}</Text>}

                {selectedId && (
                  <Table fz="xs" verticalSpacing={2} withRowBorders={false}>
                    <Table.Tbody>
                      <MetaRow label={t.ogc.identifier} value={selectedId} mono />
                      {wfsType && <MetaRow label={t.ogc.meta.crs} value={wfsType.defaultCrs} mono />}
                    </Table.Tbody>
                  </Table>
                )}

                {selectedBbox && selectedId && (
                  <Group>
                    <Button
                      size="xs"
                      variant="light"
                      onClick={() => setManualFit({ layerId: selectedId, bbox: selectedBbox })}
                    >
                      {t.ogc.zoomToLayer}
                    </Button>
                  </Group>
                )}

                {/* WMS ------------------------------------------------- */}
                {wms && wmsLayer && (
                  <>
                    {wmsLayer.styles.length > 1 && (
                      <Select
                        label={t.ogc.style}
                        data={wmsLayer.styles.map((s) => ({ value: s.name, label: s.title || s.name }))}
                        value={style}
                        onChange={(value) =>
                          setStyleEdit({ layerId: wmsLayer.name, value: value ?? '' })
                        }
                      />
                    )}
                    <div>
                      <Text size="xs" mb={4}>
                        {t.ogc.opacity}
                      </Text>
                      <Slider
                        value={opacity}
                        onChange={setOpacity}
                        min={0.1}
                        max={1}
                        step={0.05}
                        label={(value) => `${Math.round(value * 100)}%`}
                      />
                    </div>
                    {wmsLayer.styles[0]?.legendUrl && (
                      <div>
                        <Text size="xs" mb={4}>
                          {t.ogc.legend}
                        </Text>
                        <img
                          src={wmsLayer.styles[0].legendUrl}
                          alt=""
                          style={{ maxWidth: '100%', background: '#fff', borderRadius: 4 }}
                        />
                      </div>
                    )}
                    <Text size="xs" c="dimmed" component="div">
                      <HintText>
                        {wmsLayer.queryable ? t.ogc.queryableHint : t.ogc.notQueryable}
                      </HintText>
                    </Text>
                    {info.isPending && <Text size="xs">{t.ogc.infoPending}</Text>}
                    {info.error && <Alert color="red">{describeError(info.error)}</Alert>}
                    {infoData && (
                      <div>
                        <UrlBlock
                          label={t.ogc.infoResult}
                          url={infoData.url}
                          openLabel={t.ogc.openRaw}
                        />
                        <InfoResult envelope={infoData.envelope} />
                      </div>
                    )}
                  </>
                )}

                {/* WMTS ------------------------------------------------ */}
                {wmts && wmtsLayer && (
                  <>
                    {wmtsLayer.dimensions.map((dimension) => (
                      <Select
                        key={dimension.name}
                        label={t.ogc.dimensionLabel(dimension.name)}
                        data={dimension.values.length ? dimension.values : [dimension.default]}
                        value={dimensions[dimension.name] ?? dimension.default}
                        onChange={(value) =>
                          value &&
                          setDimensionEdit({
                            layerId: wmtsLayer.identifier,
                            values: { ...dimensions, [dimension.name]: value },
                          })
                        }
                      />
                    ))}
                    {wmtsTiles && 'error' in wmtsTiles && (
                      <Alert color="blue" variant="light">
                        {t.ogc.wmtsNoGrid}
                      </Alert>
                    )}
                    {wmtsTiles && 'tiles' in wmtsTiles && (
                      <>
                        <div>
                          <Text size="xs" mb={4}>
                            {t.ogc.opacity}
                          </Text>
                          <Slider
                            value={opacity}
                            onChange={setOpacity}
                            min={0.1}
                            max={1}
                            step={0.05}
                            label={(value) => `${Math.round(value * 100)}%`}
                          />
                        </div>
                        <UrlBlock
                          label={t.ogc.tileTemplate}
                          url={wmtsTiles.tiles.template}
                          openLabel=""
                        />
                        {view && <TileMath tiles={wmtsTiles.tiles} view={view} />}
                      </>
                    )}
                  </>
                )}

                {/* WFS ------------------------------------------------- */}
                {wfs && selectedId && (
                  <>
                    <Group>
                      <Button
                        size="xs"
                        variant="light"
                        loading={describeType.isPending}
                        onClick={() => describeType.mutate()}
                      >
                        {t.ogc.describe}
                      </Button>
                    </Group>
                    {describeType.error && <Alert color="red">{describeError(describeType.error)}</Alert>}
                    {describeTypeData && (
                      <div>
                        <UrlBlock
                          label={t.ogc.attributes}
                          url={describeTypeData.url}
                          openLabel={t.ogc.openRaw}
                        />
                        <ScrollArea.Autosize mah={220}>
                          <Table fz="xs" verticalSpacing={2}>
                            <Table.Thead>
                              <Table.Tr>
                                <Table.Th>{t.ogc.colAttribute}</Table.Th>
                                <Table.Th>{t.ogc.colType}</Table.Th>
                                <Table.Th>{t.ogc.colOptional}</Table.Th>
                              </Table.Tr>
                            </Table.Thead>
                            <Table.Tbody>
                              {describeTypeData.fields.map((field) => (
                                <Table.Tr key={field.name}>
                                  <Table.Td>
                                    <Code fz={10}>{field.name}</Code>
                                  </Table.Td>
                                  <Table.Td>{field.type}</Table.Td>
                                  <Table.Td>{field.optional ? '✓' : ''}</Table.Td>
                                </Table.Tr>
                              ))}
                            </Table.Tbody>
                          </Table>
                        </ScrollArea.Autosize>
                      </div>
                    )}

                    <Group align="flex-end">
                      <NumberInput
                        label={t.ogc.maxFeatures}
                        value={count}
                        onChange={(value) => setCount(Number(value) || 200)}
                        min={1}
                        max={2000}
                        w={110}
                      />
                      <Button
                        size="sm"
                        loading={features.isPending}
                        disabled={!view}
                        onClick={() => features.mutate()}
                      >
                        {t.ogc.loadFeatures}
                      </Button>
                    </Group>
                    <Switch
                      size="xs"
                      checked={swapAxes}
                      onChange={(event) => setSwapAxes(event.currentTarget.checked)}
                      label={t.ogc.swapAxes}
                    />
                    <Text size="xs" c="dimmed" component="div">
                      <HintText>{t.ogc.swapAxesHint}</HintText>
                    </Text>
                    {features.error && <Alert color="red">{describeError(features.error)}</Alert>}
                    {featuresData && (
                      <Stack gap="xs">
                        <UrlBlock
                          label={t.ogc.loadFeatures}
                          url={featuresData.url}
                          openLabel={t.ogc.openRaw}
                        />
                        {featuresData.swapped && (
                          <Alert color="yellow" variant="light">
                            {t.ogc.swapDetected}
                          </Alert>
                        )}
                        {featuresData.collection.features.length === 0 ? (
                          <Alert color="blue" variant="light">
                            {t.ogc.featuresEmpty}
                          </Alert>
                        ) : (
                          <>
                            <Group gap="xs">
                              <Badge variant="light">
                                {t.ogc.featureCount(featuresData.collection.features.length)}
                              </Badge>
                              <Anchor
                                component="button"
                                type="button"
                                size="xs"
                                onClick={() =>
                                  downloadJson(featuresData.collection, t.ogc.geojsonFileName)
                                }
                              >
                                {t.ogc.downloadGeojson}
                              </Anchor>
                            </Group>
                            <FeatureTable collection={featuresData.collection} />
                          </>
                        )}
                      </Stack>
                    )}
                  </>
                )}

                {/* WCS ------------------------------------------------- */}
                {wcs && selectedId && (
                  <>
                    <Group>
                      <Button
                        size="xs"
                        variant="light"
                        loading={describeCoverage.isPending}
                        onClick={() => describeCoverage.mutate()}
                      >
                        {t.ogc.describeCoverage}
                      </Button>
                    </Group>
                    {describeCoverage.error && (
                      <Alert color="red">{describeError(describeCoverage.error)}</Alert>
                    )}
                    {description && (
                      <Table fz="xs" verticalSpacing={2} withRowBorders={false}>
                        <Table.Tbody>
                          <MetaRow label={t.ogc.coverageCrs} value={description.crs} mono />
                          <MetaRow
                            label={t.ogc.coverageGrid}
                            value={`${description.gridSize[0]} × ${description.gridSize[1]}`}
                          />
                          <MetaRow
                            label={t.ogc.coverageResolution}
                            value={`${description.resolution[0]} × ${description.resolution[1]}`}
                          />
                          <MetaRow
                            label={t.ogc.coverageExtent}
                            value={`${description.lower.join(', ')} … ${description.upper.join(', ')}`}
                          />
                        </Table.Tbody>
                      </Table>
                    )}
                    {subsets.length === 2 && (
                      <>
                        <Text size="xs">{t.ogc.subset}</Text>
                        {subsets.map((subset, index) => (
                          <Group key={subset.axis} grow>
                            <NumberInput
                              label={`${subset.axis} min`}
                              value={subset.min}
                              onChange={(value) =>
                                setSubsetEdit({
                                  layerId: selectedId,
                                  subsets: subsets.map((entry, i) =>
                                    i === index ? { ...entry, min: Number(value) || 0 } : entry,
                                  ),
                                })
                              }
                            />
                            <NumberInput
                              label={`${subset.axis} max`}
                              value={subset.max}
                              onChange={(value) =>
                                setSubsetEdit({
                                  layerId: selectedId,
                                  subsets: subsets.map((entry, i) =>
                                    i === index ? { ...entry, max: Number(value) || 0 } : entry,
                                  ),
                                })
                              }
                            />
                          </Group>
                        ))}
                        <Group>
                          <Button
                            size="sm"
                            loading={coverage.isPending}
                            onClick={() => coverage.mutate()}
                          >
                            {t.ogc.getCoverage}
                          </Button>
                          <Anchor
                            href={ogc.wcsGetCoverageUrl(base, selectedId, {
                              format: 'image/tiff',
                              subsets,
                              version: wcs.version,
                            })}
                            target="_blank"
                            rel="noopener noreferrer"
                            size="xs"
                          >
                            {t.ogc.downloadTiff}
                          </Anchor>
                        </Group>
                      </>
                    )}
                    {coverage.error && <Alert color="red">{describeError(coverage.error)}</Alert>}
                    {coverageData && (
                      <Stack gap="xs">
                        <UrlBlock
                          label={t.ogc.getCoverage}
                          url={coverageData.url}
                          openLabel={t.ogc.openRaw}
                        />
                        <Group gap="xs">
                          <Badge variant="light">
                            {t.ogc.coverageValues(
                              coverageData.grid.rows.length,
                              coverageData.grid.columns,
                            )}
                          </Badge>
                          <Text size="xs" c="dimmed">
                            {t.ogc.coverageStats(
                              coverageData.grid.min.toFixed(1),
                              coverageData.grid.max.toFixed(1),
                              coverageData.grid.mean.toFixed(1),
                            )}
                          </Text>
                        </Group>
                        <WcsGrid grid={coverageData.grid} valueLabel={t.ogc.coverageValueAt} />
                        <Text size="xs" c="dimmed" component="div">
                          <HintText>{t.ogc.coverageHint}</HintText>
                        </Text>
                      </Stack>
                    )}
                  </>
                )}
              </Stack>
            </Card>
          )}
        </Stack>
      </Grid.Col>

      {/* ------------------------------------------------------------ map */}
      <Grid.Col span={{ base: 12, lg: 7 }}>
        <Stack style={{ position: 'sticky', top: 12 }}>
          <Card withBorder p="xs">
            <OgcMap
              raster={raster}
              features={mapFeatures}
              opacity={opacity}
              fitBounds={fitBounds}
              onView={setView}
              onClick={(click) => {
                if (wmsLayer?.queryable) info.mutate(click)
              }}
              cursor={wmsLayer?.queryable ? 'crosshair' : undefined}
              height={520}
            />
          </Card>
          {raster && view && wms && wmsLayer && (
            <Card withBorder>
              <UrlBlock
                label={t.ogc.currentRequest}
                url={ogc.wmsGetMapUrl(wms, wmsLayer.name, {
                  bbox3857: view.bbox3857,
                  width: view.width,
                  height: view.height,
                })}
                openLabel={t.ogc.openRaw}
              />
            </Card>
          )}
        </Stack>
      </Grid.Col>
    </Grid>
  )
}

// ------------------------------------------------------------ small pieces

function MetaRow({ label, value, mono }: { label: string; value: string; mono?: boolean }) {
  if (!value) return null
  return (
    <Table.Tr>
      <Table.Td w={140} c="dimmed">
        {label}
      </Table.Td>
      <Table.Td style={mono ? { fontFamily: 'var(--mantine-font-family-monospace)' } : undefined}>
        {value}
      </Table.Td>
    </Table.Tr>
  )
}

function UrlBlock({ label, url, openLabel }: { label: string; url: string; openLabel: string }) {
  return (
    <div>
      <Group justify="space-between" gap="xs" wrap="nowrap" mb={2}>
        <Text size="xs" fw={600}>
          {label}
        </Text>
        {openLabel && (
          <Anchor href={url} target="_blank" rel="noopener noreferrer" size="xs" style={{ whiteSpace: 'nowrap' }}>
            {openLabel}
          </Anchor>
        )}
      </Group>
      <Code block fz={10} style={{ whiteSpace: 'pre-wrap', wordBreak: 'break-all' }}>
        {url}
      </Code>
    </div>
  )
}

/** Which tile the map centre falls into — the arithmetic behind the template. */
function TileMath({ tiles, view }: { tiles: ogc.WmtsTiles; view: MapView }) {
  const { t } = useI18n()
  const zoom = Math.min(Math.max(Math.round(view.zoom), tiles.minzoom), tiles.maxzoom)
  const { x, y } = tileIndex(view.center[0], view.center[1], zoom)
  return (
    <div>
      <Text size="xs" c="dimmed" mb={2}>
        {t.ogc.tileMath(zoom, x, y)}
      </Text>
      <Anchor
        href={ogc.wmtsSampleTileUrl(tiles, zoom, x, y)}
        target="_blank"
        rel="noopener noreferrer"
        size="xs"
      >
        {t.ogc.openTile}
      </Anchor>
    </div>
  )
}

function InfoResult({ envelope }: { envelope: ogc.OgcEnvelope }) {
  const { t } = useI18n()
  const body = envelope.body ?? ''
  let properties: Record<string, unknown>[] | null = null
  try {
    const parsed = JSON.parse(body) as { features?: { properties?: Record<string, unknown> }[] }
    if (Array.isArray(parsed.features)) {
      properties = parsed.features.map((feature) => feature.properties ?? {})
    }
  } catch {
    // Not JSON — the service answered in GML, plain text or HTML.
  }

  if (properties && properties.length === 0) {
    return (
      <Alert color="blue" variant="light" mt="xs">
        {t.ogc.infoEmpty}
      </Alert>
    )
  }
  if (properties) {
    return (
      <ScrollArea.Autosize mah={240} mt="xs">
        <Table fz="xs" verticalSpacing={2} striped>
          <Table.Tbody>
            {Object.entries(properties[0]).map(([key, value]) => (
              <Table.Tr key={key}>
                <Table.Td c="dimmed">{key}</Table.Td>
                <Table.Td>{formatCell(value)}</Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      </ScrollArea.Autosize>
    )
  }
  return (
    <ScrollArea.Autosize mah={240} mt="xs">
      {/* Never rendered as markup: a service's answer is data, not HTML. */}
      <Code block fz={10}>
        {body.slice(0, 4000)}
      </Code>
    </ScrollArea.Autosize>
  )
}

function FeatureTable({ collection }: { collection: GeoJSON.FeatureCollection }) {
  const { t } = useI18n()
  const rows = useMemo(() => collection.features.slice(0, 25), [collection])
  const columns = useMemo(() => {
    const names = new Set<string>()
    for (const feature of rows) {
      for (const key of Object.keys(feature.properties ?? {})) names.add(key)
      if (names.size > 8) break
    }
    return [...names].slice(0, 8)
  }, [rows])

  return (
    <div>
      <Text size="xs" fw={600} mb={2}>
        {t.ogc.attributeTable}
      </Text>
      <ScrollArea.Autosize mah={260}>
        <Table fz="xs" verticalSpacing={2} striped withTableBorder>
          <Table.Thead>
            <Table.Tr>
              {columns.map((column) => (
                <Table.Th key={column}>{column}</Table.Th>
              ))}
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {rows.map((feature, index) => (
              <Table.Tr key={feature.id ?? index}>
                {columns.map((column) => (
                  <Table.Td key={column}>
                    {formatCell((feature.properties ?? {})[column])}
                  </Table.Td>
                ))}
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      </ScrollArea.Autosize>
    </div>
  )
}

function formatCell(value: unknown): string {
  if (value === null || value === undefined) return '—'
  if (typeof value === 'object') return JSON.stringify(value).slice(0, 120)
  return String(value).slice(0, 120)
}

function downloadJson(data: unknown, fileName: string): void {
  if (!data) return
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(data, null, 2)], { type: 'application/geo+json' }),
  )
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = fileName
  // Some browsers ignore a click on an anchor that is not in the document, and
  // revoking the URL in the same tick can cancel the download.
  document.body.append(anchor)
  anchor.click()
  anchor.remove()
  setTimeout(() => URL.revokeObjectURL(url), 10_000)
}
