import {
  Alert,
  Anchor,
  Button,
  Card,
  Code,
  Grid,
  Group,
  ScrollArea,
  Select,
  Stack,
  Table,
  Text,
  Textarea,
  TextInput,
} from '@mantine/core'
import { useMutation } from '@tanstack/react-query'
import { useMemo, useState } from 'react'

import type { Messages } from '../i18n'
import { formatBytes } from '../lib/api'
import { bboxToCorners, parseCrs, type Bbox84, type LngLat } from '../lib/crs'
import { fetchOgc, readableUrl, wmsAxisLatFirst } from '../lib/ogc'
import { useOgcError } from '../lib/ogc-error'
import { useI18n } from '../state/language-context'
import { HintText } from './hint-text'
import { OgcMap } from './ogc-map'

const WMS = 'https://wms.geo.admin.ch/'
const MAP = 'ch.swisstopo.pixelkarte-farbe'
// The same few square kilometres of Zurich, written four different ways.
const LV95 = '2681000,1246000,2685000,1250000'
const LAT_LON = '47.3599,8.5137,47.3959,8.5667'
const LON_LAT = '8.5137,47.3599,8.5667,47.3959'

type PresetKey = keyof Messages['ogc']['builder']['presets']

const PRESETS: { key: PresetKey; url: string }[] = [
  {
    key: 'lv95',
    url: `${WMS}?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=${MAP}&STYLES=&CRS=EPSG:2056&BBOX=${LV95}&WIDTH=600&HEIGHT=600&FORMAT=image/png`,
  },
  {
    key: 'latLon',
    url: `${WMS}?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=${MAP}&STYLES=&CRS=EPSG:4326&BBOX=${LAT_LON}&WIDTH=600&HEIGHT=600&FORMAT=image/png`,
  },
  {
    key: 'lonLat',
    url: `${WMS}?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=${MAP}&STYLES=&CRS=EPSG:4326&BBOX=${LON_LAT}&WIDTH=600&HEIGHT=600&FORMAT=image/png`,
  },
  {
    key: 'oneOneOne',
    url: `${WMS}?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&LAYERS=${MAP}&STYLES=&SRS=EPSG:4326&BBOX=${LON_LAT}&WIDTH=600&HEIGHT=600&FORMAT=image/png`,
  },
  {
    key: 'distorted',
    url: `${WMS}?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=${MAP}&STYLES=&CRS=EPSG:2056&BBOX=${LV95}&WIDTH=900&HEIGHT=300&FORMAT=image/png`,
  },
  {
    key: 'unknownLayer',
    url: `${WMS}?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=ch.does.not.exist&STYLES=&CRS=EPSG:2056&BBOX=${LV95}&WIDTH=600&HEIGHT=600&FORMAT=image/png`,
  },
  {
    key: 'composite',
    url: `${WMS}?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=ch.swisstopo.pixelkarte-grau,ch.babs.kulturgueter&STYLES=,&CRS=EPSG:2056&BBOX=${LV95}&WIDTH=600&HEIGHT=600&FORMAT=image/png`,
  },
]

/**
 * Write a `GetMap` request by hand and watch what the service makes of it.
 *
 * The response is shown twice on purpose: as the picture the browser draws from
 * it, and as the box the *service* understood, drawn on the map. When those two
 * disagree — the axis-order presets — the map jumps to the Horn of Africa while
 * the picture comes back empty, which is the whole lesson in one screen.
 */
export function OgcBuilder() {
  const { t } = useI18n()
  const describeError = useOgcError()
  const [url, setUrl] = useState(PRESETS[0].url)
  const [sent, setSent] = useState<string | null>(PRESETS[0].url)
  const [imageFailed, setImageFailed] = useState(false)
  // Counts the sends. Sending the *same* URL again has to load the image again —
  // otherwise pressing the button twice on a failing request clears the error
  // state without producing a new one, and the diagnosis disappears.
  const [attempt, setAttempt] = useState(0)

  const diagnosis = useMutation({
    mutationFn: async () => fetchOgc(sent ?? ''),
  })

  const parameters = useMemo(() => {
    try {
      return [...new URL(url).searchParams.entries()]
    } catch {
      return []
    }
  }, [url])

  const setParameter = (key: string, value: string) => {
    try {
      const parsed = new URL(url)
      parsed.searchParams.set(key, value)
      setUrl(readableUrl(parsed.toString()))
    } catch {
      /* an unparseable URL is the participant's to fix */
    }
  }

  const placement = useMemo(() => (sent ? readPlacement(sent) : null), [sent])

  const footprint = useMemo<GeoJSON.FeatureCollection | null>(() => {
    if (!placement?.corners) return null
    return {
      type: 'FeatureCollection',
      features: [
        {
          type: 'Feature',
          properties: {},
          geometry: { type: 'Polygon', coordinates: [[...placement.corners, placement.corners[0]]] },
        },
      ],
    }
  }, [placement])

  const apply = () => {
    setImageFailed(false)
    diagnosis.reset()
    setAttempt((n) => n + 1)
    try {
      setSent(readableUrl(new URL(url.trim()).toString()))
    } catch {
      setSent(null)
    }
  }

  return (
    <Grid>
      <Grid.Col span={{ base: 12, lg: 6 }}>
        <Card withBorder>
          <Stack>
            <Text size="sm" c="dimmed" component="div">
              <HintText>{t.ogc.builder.intro}</HintText>
            </Text>
            <Select
              label={t.ogc.builder.preset}
              data={PRESETS.map((preset, index) => ({
                value: String(index),
                label: t.ogc.builder.presets[preset.key],
              }))}
              defaultValue="0"
              onChange={(value) => {
                if (value === null) return
                setUrl(PRESETS[Number(value)].url)
                setImageFailed(false)
                diagnosis.reset()
                setAttempt((n) => n + 1)
                setSent(PRESETS[Number(value)].url)
              }}
            />
            <Textarea
              label={t.ogc.builder.url}
              autosize
              minRows={4}
              maxRows={10}
              value={url}
              onChange={(event) => setUrl(event.currentTarget.value)}
              styles={{ input: { fontFamily: 'var(--mantine-font-family-monospace)', fontSize: 12 } }}
            />
            <Group>
              <Button onClick={apply}>{t.ogc.builder.apply}</Button>
              {sent && (
                <Anchor href={sent} target="_blank" rel="noopener noreferrer" size="sm">
                  {t.ogc.builder.openImage}
                </Anchor>
              )}
            </Group>

            <div>
              <Text size="sm" fw={600} mb={4}>
                {t.ogc.builder.parameters}
              </Text>
              <ScrollArea.Autosize mah={280}>
                <Table fz="xs" verticalSpacing={2}>
                  <Table.Thead>
                    <Table.Tr>
                      <Table.Th>{t.ogc.builder.colParameter}</Table.Th>
                      <Table.Th>{t.ogc.builder.colValue}</Table.Th>
                    </Table.Tr>
                  </Table.Thead>
                  <Table.Tbody>
                    {parameters.map(([key, value]) => (
                      <Table.Tr key={key}>
                        <Table.Td>
                          <Code fz="xs">{key}</Code>
                        </Table.Td>
                        <Table.Td>
                          <TextInput
                            size="xs"
                            value={value}
                            onChange={(event) => setParameter(key, event.currentTarget.value)}
                            styles={{
                              input: { fontFamily: 'var(--mantine-font-family-monospace)', fontSize: 11 },
                            }}
                          />
                        </Table.Td>
                      </Table.Tr>
                    ))}
                  </Table.Tbody>
                </Table>
              </ScrollArea.Autosize>
            </div>
          </Stack>
        </Card>
      </Grid.Col>

      <Grid.Col span={{ base: 12, lg: 6 }}>
        <Stack>
          <Card withBorder>
            <Stack gap="xs">
              <Text size="sm" fw={600}>
                {t.ogc.builder.preview}
              </Text>
              {sent && (
                <img
                  key={`${sent}|${attempt}`}
                  src={sent}
                  alt=""
                  onError={() => setImageFailed(true)}
                  onLoad={() => setImageFailed(false)}
                  style={{
                    maxWidth: '100%',
                    borderRadius: 8,
                    border: '1px solid var(--mantine-color-default-border)',
                    // A transparent GetMap answer is invisible on any background;
                    // the chequerboard makes "the service returned nothing" visible.
                    backgroundColor: '#fff',
                    backgroundImage:
                      'linear-gradient(45deg, #e9ecef 25%, transparent 25%, transparent 75%, #e9ecef 75%), linear-gradient(45deg, #e9ecef 25%, transparent 25%, transparent 75%, #e9ecef 75%)',
                    backgroundSize: '16px 16px',
                    backgroundPosition: '0 0, 8px 8px',
                  }}
                />
              )}
              {imageFailed && (
                <Alert color="orange">
                  <Stack gap="xs">
                    <Text size="sm">{t.ogc.builder.loadFailed}</Text>
                    <Group>
                      <Button
                        size="xs"
                        variant="light"
                        loading={diagnosis.isPending}
                        onClick={() => diagnosis.mutate()}
                      >
                        {diagnosis.isPending ? t.ogc.builder.diagnosing : t.ogc.builder.diagnose}
                      </Button>
                    </Group>
                  </Stack>
                </Alert>
              )}
              {diagnosis.error && <Alert color="red">{describeError(diagnosis.error)}</Alert>}
              {diagnosis.data && (
                <div>
                  <Text size="xs" c="dimmed" mb={4}>
                    {t.ogc.builder.response} · {diagnosis.data.content_type || '—'} ·{' '}
                    {formatBytes(diagnosis.data.size)}
                  </Text>
                  {diagnosis.data.body === null ? (
                    <Text size="sm">
                      {t.ogc.builder.binaryResponse(
                        diagnosis.data.content_type,
                        formatBytes(diagnosis.data.size),
                      )}
                    </Text>
                  ) : (
                    <ScrollArea.Autosize mah={260}>
                      <Code block fz="xs">
                        {diagnosis.data.body.slice(0, 4000)}
                      </Code>
                    </ScrollArea.Autosize>
                  )}
                </div>
              )}
            </Stack>
          </Card>
        </Stack>
      </Grid.Col>

      <Grid.Col span={12}>
        <Card withBorder>
          <Stack gap="xs">
            {placement && !placement.bbox84 && <Alert color="blue" variant="light">{t.ogc.builder.unknownCrs}</Alert>}
            {placement?.bbox84 && (
              <Text size="sm">
                {t.ogc.builder.interpreted(
                  placement.bbox84[0].toFixed(4),
                  placement.bbox84[1].toFixed(4),
                  placement.bbox84[2].toFixed(4),
                  placement.bbox84[3].toFixed(4),
                )}
              </Text>
            )}
            {placement?.latFirst && (
              <Text size="sm" c="dimmed" component="div">
                <HintText>{t.ogc.builder.latFirstNote}</HintText>
              </Text>
            )}
            {placement?.aspect && (
              <Alert color="yellow" variant="light">
                {t.ogc.builder.aspectWarning(placement.aspect)}
              </Alert>
            )}
            <OgcMap features={footprint} fitBounds={placement?.bbox84 ?? null} height={380} />
          </Stack>
        </Card>
      </Grid.Col>
    </Grid>
  )
}

type Placement = {
  corners: [LngLat, LngLat, LngLat, LngLat] | null
  bbox84: Bbox84 | null
  latFirst: boolean
  /** Set when BBOX and WIDTH/HEIGHT disagree about the aspect ratio. */
  aspect: string | null
}

/** Read a GetMap URL the way the service will read it. */
function readPlacement(url: string): Placement | null {
  let parsed: URL
  try {
    parsed = new URL(url)
  } catch {
    return null
  }
  const get = (name: string): string => {
    for (const [key, value] of parsed.searchParams) {
      if (key.toLowerCase() === name) return value
    }
    return ''
  }
  const version = get('version') || '1.3.0'
  const crsRaw = get('crs') || get('srs')
  const numbers = get('bbox')
    .split(',')
    .map((value) => Number(value.trim()))
  if (numbers.length < 4 || !numbers.slice(0, 4).every(Number.isFinite)) return null

  const latFirst = wmsAxisLatFirst(version, crsRaw)
  const crs = { ...parseCrs(crsRaw), latFirst }
  const placed = bboxToCorners([numbers[0], numbers[1], numbers[2], numbers[3]], crs)

  const [minX, minY, maxX, maxY] = latFirst
    ? [numbers[1], numbers[0], numbers[3], numbers[2]]
    : [numbers[0], numbers[1], numbers[2], numbers[3]]
  const width = Number(get('width'))
  const height = Number(get('height'))
  let aspect: string | null = null
  if (width > 0 && height > 0 && maxX !== minX && maxY !== minY) {
    // WMS renders exactly what was asked for: a box of one shape into an image of
    // another comes back stretched, with no warning from the service.
    const ratio = (maxX - minX) / (maxY - minY) / (width / height)
    if (Math.abs(ratio - 1) > 0.02) aspect = ratio.toFixed(2)
  }

  return {
    corners: placed?.corners ?? null,
    bbox84: placed?.bbox84 ?? null,
    latFirst,
    aspect,
  }
}
