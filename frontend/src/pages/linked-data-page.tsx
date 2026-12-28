import {
  Alert,
  Anchor,
  Badge,
  Button,
  Card,
  Group,
  ScrollArea,
  Select,
  Stack,
  Table,
  Tabs,
  Text,
  Textarea,
  Title,
} from '@mantine/core'
import { useMutation } from '@tanstack/react-query'
import { useMemo, useState } from 'react'

import { HintText } from '../components/hint-text'
import { parseWktPoint, SparqlMap, type MapPoint } from '../components/sparql-map'
import { api, errorMessage, type SparqlResults, type SparqlTerm } from '../lib/api'
import { useI18n } from '../state/language-context'

/**
 * Linked Open Data (Exercise Series O). Two ways to experience RDF as an
 * interoperability tool:
 *  - "Wikidata": run SPARQL against a real public knowledge graph. The query is
 *    proxied through our API, so the browser makes no third-party request and the
 *    site's CSP / privacy promise stays intact. Geo results (P625) are mapped.
 *  - "Own data": paste Turtle and query it in-process — the O.2/O.4 half, turning
 *    an INTERLIS model into RDF and querying or aligning vocabularies.
 *  - "Knowledge graph" and "Triple store": the platform's own graph of the federal
 *    KGS and ISOS inventories (ARCHITECTURE §5.5), once virtual (Ontop over PostGIS)
 *    and once materialised (Fuseki). Same examples on both, so the difference is
 *    the response time, not the answer.
 */
export function LinkedDataPage() {
  const { t } = useI18n()
  return (
    <Stack>
      <Title order={2}>{t.linked.title}</Title>
      <Text c="dimmed" size="sm" component="div">
        <HintText>{t.linked.intro}</HintText>
      </Text>

      <Tabs defaultValue="wikidata">
        <Tabs.List>
          <Tabs.Tab value="wikidata">{t.linked.tabWikidata}</Tabs.Tab>
          <Tabs.Tab value="own">{t.linked.tabOwn}</Tabs.Tab>
          <Tabs.Tab value="graph">{t.linked.tabGraph}</Tabs.Tab>
          <Tabs.Tab value="store">{t.linked.tabStore}</Tabs.Tab>
        </Tabs.List>
        <Tabs.Panel value="wikidata" pt="md">
          <WikidataTab />
        </Tabs.Panel>
        <Tabs.Panel value="own" pt="md">
          <OwnDataTab />
        </Tabs.Panel>
        <Tabs.Panel value="graph" pt="md">
          <GraphTab endpoint="/sparql/kg" intro={t.linked.graphIntro} />
        </Tabs.Panel>
        <Tabs.Panel value="store" pt="md">
          <GraphTab endpoint="/sparql/triplestore" intro={t.linked.storeIntro} />
        </Tabs.Panel>
      </Tabs>
    </Stack>
  )
}

// --------------------------------------------------------------- Wikidata

const WIKIDATA_EXAMPLES: { label: string; query: string }[] = [
  {
    label: '1 · Gemeinden > 100 000 Einwohner',
    query: `SELECT ?municipality ?municipalityLabel ?population
WHERE {
  ?municipality wdt:P31 wd:Q70208 ;
                wdt:P1082 ?population .
  FILTER (?population > 100000)
  SERVICE wikibase:label { bd:serviceParam wikibase:language "de,en" . }
}
ORDER BY DESC(?population)`,
  },
  {
    label: '2 · > 50 000, mit Koordinaten (P625)',
    query: `SELECT ?municipality ?municipalityLabel ?population ?coord
WHERE {
  ?municipality wdt:P31 wd:Q70208 ;
                wdt:P1082 ?population ;
                wdt:P625 ?coord .
  FILTER (?population > 50000)
  SERVICE wikibase:label { bd:serviceParam wikibase:language "de,en" . }
}
ORDER BY DESC(?population)`,
  },
  {
    label: '3 · > 20 000 im Umkreis 25 km um die ETH',
    query: `SELECT ?municipality ?municipalityLabel ?population ?coord
WHERE {
  SERVICE wikibase:around {
    ?municipality wdt:P625 ?coord .
    bd:serviceParam wikibase:center "Point(8.5481 47.3763)"^^geo:wktLiteral ;
                    wikibase:radius "25" .
  }
  ?municipality wdt:P31 wd:Q70208 ;
                wdt:P1082 ?population .
  FILTER (?population > 20000)
  SERVICE wikibase:label { bd:serviceParam wikibase:language "de,en" . }
}
ORDER BY DESC(?population)`,
  },
  {
    label: '4 · … zusätzlich mit Distanz zur ETH',
    query: `SELECT ?municipality ?municipalityLabel ?population ?coord ?distKm
WHERE {
  SERVICE wikibase:around {
    ?municipality wdt:P625 ?coord .
    bd:serviceParam wikibase:center "Point(8.5481 47.3763)"^^geo:wktLiteral ;
                    wikibase:radius "25" ;
                    wikibase:distance ?distKm .
  }
  ?municipality wdt:P31 wd:Q70208 ;
                wdt:P1082 ?population .
  FILTER (?population > 20000)
  SERVICE wikibase:label { bd:serviceParam wikibase:language "de,en" . }
}
ORDER BY ASC(?distKm)`,
  },
]

function WikidataTab() {
  const { t } = useI18n()
  const [query, setQuery] = useState(WIKIDATA_EXAMPLES[0].query)

  const run = useMutation({
    mutationFn: async () =>
      (await api.post<SparqlResults>('/sparql/wikidata', { query })).data,
  })

  return (
    <Stack>
      <Card withBorder>
        <Stack>
          <Group justify="space-between" align="flex-end" wrap="wrap">
            <Select
              label={t.linked.example}
              data={WIKIDATA_EXAMPLES.map((e, i) => ({ value: String(i), label: e.label }))}
              defaultValue="0"
              onChange={(v) => v !== null && setQuery(WIKIDATA_EXAMPLES[Number(v)].query)}
              w={340}
            />
            <Anchor href="https://query.wikidata.org" target="_blank" rel="noopener noreferrer" size="sm">
              {t.linked.openWikidata}
            </Anchor>
          </Group>
          <Textarea
            label={t.linked.sparql}
            description={t.linked.wikidataHint}
            autosize
            minRows={8}
            value={query}
            onChange={(e) => setQuery(e.currentTarget.value)}
            styles={{ input: { fontFamily: 'var(--mantine-font-family-monospace)', fontSize: 13 } }}
          />
          <Group>
            <Button loading={run.isPending} onClick={() => run.mutate()}>
              {t.linked.run}
            </Button>
            <Text size="xs" c="dimmed">
              {t.linked.serverNote}
            </Text>
          </Group>
          {run.error && <Alert color="red">{errorMessage(run.error)}</Alert>}
        </Stack>
      </Card>

      {run.data && <ResultView results={run.data} />}
    </Stack>
  )
}

// -------------------------------------------------------------- own data

const TURTLE_EXAMPLE = `@prefix rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix ili:  <http://www.gis.ethz.ch/ilitown#> .

# --- Ilitown as an ontology (Exercise O.2) ---
ili:LandCover  a owl:Class ; rdfs:label "LandCover" .
ili:Building   a owl:Class ; rdfs:label "Building" .
ili:LandCoverType a owl:Class .
ili:Type      a owl:ObjectProperty ; rdfs:domain ili:LandCover ; rdfs:range ili:LandCoverType .
ili:Footprint a owl:ObjectProperty ; rdfs:domain ili:Building ; rdfs:range ili:LandCover .

ili:building a ili:LandCoverType ; skos:prefLabel "building" .
ili:street   a ili:LandCoverType ; skos:prefLabel "street" .
ili:wood     a ili:LandCoverType ; skos:prefLabel "wood" .

# --- two instances (Exercise O.2, task 3) ---
ili:lc701 a ili:LandCover ; ili:Type ili:wood .
ili:lc706 a ili:LandCover ; ili:Type ili:building .
ili:b801  a ili:Building  ; ili:Footprint ili:lc706 .`

const SPARQL_EXAMPLE = `PREFIX ili:  <http://www.gis.ethz.ch/ilitown#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>

SELECT ?building ?landcover ?coverLabel
WHERE {
  ?building  a ili:Building ;
             ili:Footprint ?landcover .
  ?landcover ili:Type ?type .
  ?type skos:prefLabel ?coverLabel .
}`

function OwnDataTab() {
  const { t } = useI18n()
  const [turtle, setTurtle] = useState(TURTLE_EXAMPLE)
  const [query, setQuery] = useState(SPARQL_EXAMPLE)

  const run = useMutation({
    mutationFn: async () =>
      (await api.post<SparqlResults>('/sparql/local', { turtle, query })).data,
  })

  return (
    <Stack>
      <Card withBorder>
        <Stack>
          <Text size="sm" c="dimmed">
            {t.linked.ownIntro}
          </Text>
          <Textarea
            label={t.linked.turtle}
            autosize
            minRows={10}
            maxRows={20}
            value={turtle}
            onChange={(e) => setTurtle(e.currentTarget.value)}
            styles={{ input: { fontFamily: 'var(--mantine-font-family-monospace)', fontSize: 13 } }}
          />
          <Textarea
            label={t.linked.sparql}
            autosize
            minRows={6}
            value={query}
            onChange={(e) => setQuery(e.currentTarget.value)}
            styles={{ input: { fontFamily: 'var(--mantine-font-family-monospace)', fontSize: 13 } }}
          />
          <Group>
            <Button loading={run.isPending} onClick={() => run.mutate()}>
              {t.linked.run}
            </Button>
          </Group>
          {run.error && <Alert color="red">{errorMessage(run.error)}</Alert>}
        </Stack>
      </Card>

      {run.data && <ResultView results={run.data} />}
    </Stack>
  )
}

// -------------------------------------------------- the platform's graph

const GRAPH_EXAMPLES: { label: string; query: string }[] = [
  {
    label: '1 · KGS-Objekte in Uster (Karte)',
    query: `SELECT ?object ?label ?wkt
WHERE {
  ?object a kg:CulturalProperty ;
          kg:municipalityName "Uster" ;
          rdfs:label ?label ;
          geo:hasDefaultGeometry/geo:asWKT ?wkt .
}
ORDER BY ?label`,
  },
  {
    label: '2 · Objektarten (SKOS-Begriffe) zählen',
    query: `SELECT ?type ?typeLabel (COUNT(?object) AS ?objects)
WHERE {
  ?object kg:objectType ?type .
  ?type skos:prefLabel ?typeLabel .
  FILTER (lang(?typeLabel) = "de")
}
GROUP BY ?type ?typeLabel
ORDER BY DESC(?objects)`,
  },
  {
    label: '3 · Begriff + Raum: Sakralbauten bis 2 km um die ETH',
    query: `SELECT ?object ?label ?wkt ?distance
WHERE {
  ?type skos:prefLabel "Sakralbauten"@de .
  ?object kg:objectType ?type ;
          rdfs:label ?label ;
          geo:hasDefaultGeometry/geo:asWKT ?wkt .
  BIND (geof:distance(?wkt, "POINT(8.5481 47.3763)"^^geo:wktLiteral, uom:metre) AS ?distance)
  FILTER (?distance < 2000)
}
ORDER BY ?distance`,
  },
  {
    label: '4 · Räumlicher Join: KGS-Objekte in ISOS-Perimetern',
    query: `SELECT ?site ?siteLabel (COUNT(?object) AS ?objects)
WHERE {
  ?site a kg:ExtendedSettlementSite ;
        rdfs:label ?siteLabel ;
        kg:perimeter/geo:asWKT ?perimeter .
  ?object a kg:NationalCulturalProperty ;
          geo:hasDefaultGeometry/geo:asWKT ?point .
  FILTER (lang(?siteLabel) = "de")
  FILTER (geof:sfWithin(?point, ?perimeter))
}
GROUP BY ?site ?siteLabel
ORDER BY DESC(?objects)`,
  },
  {
    label: '5 · Linked Data: Kantone von ld.admin.ch',
    query: `SELECT ?canton ?abbreviation (COUNT(?object) AS ?objects)
WHERE {
  ?object a kg:CulturalProperty ;
          kg:canton ?canton .
  ?canton skos:notation ?abbreviation .
}
GROUP BY ?canton ?abbreviation
ORDER BY DESC(?objects)`,
  },
  {
    label: '6 · ISOS-Ortsbilder nach Siedlungskategorie',
    query: `SELECT ?category ?categoryLabel (COUNT(?site) AS ?sites)
WHERE {
  ?site a kg:SettlementSite ;
        kg:settlementCategory ?category .
  ?category skos:prefLabel ?categoryLabel .
  FILTER (lang(?categoryLabel) = "fr")
}
GROUP BY ?category ?categoryLabel
ORDER BY DESC(?sites)`,
  },
  {
    label: '7 · Reasoning: Wie viele geo:Feature gibt es?',
    query: `# Keine Tabelle sagt „Feature“. Die Ontologie sagt: KGS-Objekte und
# ISOS-Ortsbilder sind Unterklassen von geo:Feature — das genügt.
SELECT (COUNT(?feature) AS ?features)
WHERE {
  ?feature a geo:Feature .
}`,
  },
]

function GraphTab({ endpoint, intro }: { endpoint: string; intro: string }) {
  const { t } = useI18n()
  const [query, setQuery] = useState(GRAPH_EXAMPLES[0].query)

  const run = useMutation({
    mutationFn: async () => {
      const started = performance.now()
      const data = (await api.post<SparqlResults>(endpoint, { query })).data
      return { data, ms: Math.round(performance.now() - started) }
    },
  })

  return (
    <Stack>
      <Card withBorder>
        <Stack>
          <Text size="sm" c="dimmed" component="div">
            <HintText>{intro}</HintText>
          </Text>
          <Select
            label={t.linked.graphExample}
            data={GRAPH_EXAMPLES.map((e, i) => ({ value: String(i), label: e.label }))}
            defaultValue="0"
            onChange={(v) => v !== null && setQuery(GRAPH_EXAMPLES[Number(v)].query)}
            w={420}
          />
          <Textarea
            label={t.linked.sparql}
            description={t.linked.graphPrefixes}
            autosize
            minRows={8}
            value={query}
            onChange={(e) => setQuery(e.currentTarget.value)}
            styles={{ input: { fontFamily: 'var(--mantine-font-family-monospace)', fontSize: 13 } }}
          />
          <Group>
            <Button loading={run.isPending} onClick={() => run.mutate()}>
              {t.linked.run}
            </Button>
            {run.data && (
              <Text size="xs" c="dimmed">
                {t.linked.answeredIn(run.data.ms)}
              </Text>
            )}
          </Group>
          {run.error && <Alert color="red">{errorMessage(run.error)}</Alert>}
        </Stack>
      </Card>

      {run.data && <ResultView results={run.data.data} />}
    </Stack>
  )
}

// ---------------------------------------------------------------- results

function ResultView({ results }: { results: SparqlResults }) {
  const { t } = useI18n()
  const vars = results.head?.vars ?? []
  const bindings = results.results?.bindings ?? []

  // Any column whose values are WKT points becomes a map.
  const points = useMemo<MapPoint[]>(() => {
    const labelVar = vars.find((v) => v.toLowerCase().endsWith('label')) ?? vars[0]
    const out: MapPoint[] = []
    for (const row of bindings) {
      for (const v of vars) {
        const term = row[v]
        if (!term) continue
        const point = parseWktPoint(term.value)
        if (point) {
          out.push({ lng: point[0], lat: point[1], label: row[labelVar]?.value ?? '' })
          break
        }
      }
    }
    return out
  }, [results])

  if (results.boolean !== undefined) {
    return (
      <Alert color={results.boolean ? 'teal' : 'gray'}>{t.linked.result(results.boolean)}</Alert>
    )
  }

  if (bindings.length === 0) {
    return <Alert color="blue" variant="light">{t.linked.noHits}</Alert>
  }

  return (
    <Stack>
      <Group gap="xs">
        <Badge variant="light">{t.linked.rows(bindings.length)}</Badge>
        {results.truncated && <Badge color="yellow" variant="light">{t.linked.truncated}</Badge>}
        {points.length > 0 && <Badge color="teal" variant="light">{t.linked.withCoord(points.length)}</Badge>}
      </Group>

      {points.length > 0 && (
        <Card withBorder>
          <SparqlMap points={points} />
          <Text size="xs" c="dimmed" mt="xs">
            {t.linked.noBasemap}
          </Text>
        </Card>
      )}

      <Card withBorder>
        <ScrollArea>
          <Table striped withTableBorder stickyHeader fz="xs">
            <Table.Thead>
              <Table.Tr>
                {vars.map((v) => (
                  <Table.Th key={v}>{v}</Table.Th>
                ))}
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {bindings.map((row, i) => (
                <Table.Tr key={i}>
                  {vars.map((v) => (
                    <Table.Td key={v}>
                      <Cell term={row[v]} />
                    </Table.Td>
                  ))}
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </ScrollArea>
      </Card>
    </Stack>
  )
}

// IRIs of the platform's graph name things; they are not web pages (yet), so they
// are shown short and unlinked rather than as links into the app's 404 page.
const OWN_GRAPH_BASE = 'https://interop.shackdata.com/kg/'

function Cell({ term }: { term: SparqlTerm | undefined }) {
  if (!term) return <Text c="dimmed">—</Text>
  if (term.type === 'uri' && term.value.startsWith(OWN_GRAPH_BASE)) {
    return (
      <Text span ff="monospace" fz="xs">
        {'res:' + term.value.slice(OWN_GRAPH_BASE.length)}
      </Text>
    )
  }
  if (term.type === 'uri') {
    return (
      <Anchor href={term.value} target="_blank" rel="noopener noreferrer">
        {term.value.replace(/^https?:\/\/www\.wikidata\.org\/entity\//, 'wd:')}
      </Anchor>
    )
  }
  return <>{term.value}</>
}
