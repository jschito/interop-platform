import {
  Alert,
  Badge,
  Button,
  Card,
  FileInput,
  Group,
  Pagination,
  SegmentedControl,
  Select,
  Stack,
  Table,
  Text,
  TextInput,
  Title,
} from '@mantine/core'
import { IconDownload, IconX } from '@tabler/icons-react'
import Papa from 'papaparse'
import { useMemo, useState } from 'react'

import { HintText } from '../components/hint-text'
import { SimpleChart } from '../components/simple-chart'
import {
  buildSeries,
  filterRows,
  formatNumber,
  inferColumns,
  sortRows,
  type Aggregation,
  type Column,
  type CsvRow,
  type SortState,
} from '../lib/csv'
import { useI18n } from '../state/language-context'

const PAGE_SIZE = 50
// Caps chosen for legibility, not for the browser's sake: past this many marks
// a chart stops being readable long before it stops being fast.
const MAX_POINTS = { line: 500, bar: 60 } as const

/**
 * CSV inspection: table with per-column filters, and a chart of any two columns.
 *
 * CSV is the lowest common denominator of data exchange — the format everything
 * can write and nothing describes. Putting it beside the INTERLIS tools is the
 * point: the same attributes, with no model, no types and no constraints, and a
 * reader who has to guess. The type inference in the column headers is exactly
 * the guessing a receiving system has to do.
 *
 * The file is parsed **in the browser**. Nothing is uploaded, so nothing is
 * stored, and no retention or consent question arises.
 */
export function CsvPage() {
  const { t, locale } = useI18n()
  const [fileName, setFileName] = useState<string | null>(null)
  const [rows, setRows] = useState<CsvRow[]>([])
  const [columns, setColumns] = useState<Column[]>([])
  const [parseErrors, setParseErrors] = useState<string[]>([])
  const [filters, setFilters] = useState<Record<string, string>>({})
  const [sort, setSort] = useState<SortState>(null)
  const [page, setPage] = useState(1)

  const [xKey, setXKey] = useState<string | null>(null)
  const [yKey, setYKey] = useState<string | null>(null)
  const [chartType, setChartType] = useState<'line' | 'bar'>('bar')
  const [aggregation, setAggregation] = useState<Aggregation>('sum')

  function handleFile(file: File | null) {
    setFileName(file?.name ?? null)
    if (!file) return
    Papa.parse<CsvRow>(file, {
      header: true,
      skipEmptyLines: 'greedy',
      // Let papaparse work out the separator: Swiss exports use ; as often as ,
      // and getting this wrong yields one very wide column.
      complete: (result) => {
        const headers = result.meta.fields ?? []
        const parsed = result.data.filter((r) => r && typeof r === 'object')
        const cols = inferColumns(parsed, headers)
        setRows(parsed)
        setColumns(cols)
        setFilters({})
        setSort(null)
        setPage(1)
        // Only the first few parse problems are worth showing; a badly
        // delimited file produces one per line.
        setParseErrors(result.errors.slice(0, 5).map((e) => t.csv.parseLine(e.row ?? 0, e.message)))

        const firstText = cols.find((c) => c.type === 'text')
        const firstNumber = cols.find((c) => c.type === 'number')
        setXKey(firstText?.name ?? cols[0]?.name ?? null)
        setYKey(firstNumber?.name ?? null)
        setAggregation(firstText ? 'sum' : 'none')
      },
      error: (error: Error) => setParseErrors([error.message]),
    })
  }

  const filtered = useMemo(() => filterRows(rows, filters), [rows, filters])
  const sorted = useMemo(() => sortRows(filtered, sort, columns), [filtered, sort, columns])
  const pageRows = useMemo(
    () => sorted.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE),
    [sorted, page],
  )
  const pageCount = Math.max(1, Math.ceil(sorted.length / PAGE_SIZE))

  const series = useMemo(
    () =>
      buildSeries(sorted, xKey ?? '', yKey ?? '', aggregation, MAX_POINTS[chartType]),
    [sorted, xKey, yKey, aggregation, chartType],
  )

  const numericColumns = columns.filter((c) => c.type === 'number')
  const activeFilters = Object.entries(filters).filter(([, v]) => v.trim() !== '')

  function downloadFiltered() {
    const csv = Papa.unparse(sorted, { columns: columns.map((c) => c.name) })
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }))
    const a = document.createElement('a')
    a.href = url
    a.download = `${t.csv.downloadPrefix}${fileName ?? t.csv.defaultFileName}`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <Stack>
      <Title order={2}>{t.csv.title}</Title>
      <Text c="dimmed" size="sm" component="div">
        <HintText>{t.csv.intro}</HintText>
      </Text>

      <Card withBorder>
        <Stack>
          <FileInput
            label={t.csv.file}
            description={t.csv.fileDescription}
            placeholder={t.common.chooseFile}
            accept=".csv,.txt,text/csv"
            onChange={handleFile}
          />
          {fileName && rows.length > 0 && (
            <Group gap="xs">
              <Badge variant="light">{t.csv.rows(rows.length.toLocaleString(locale))}</Badge>
              <Badge variant="light">{t.csv.columns(columns.length)}</Badge>
              <Badge variant="light" color="teal">
                {t.csv.numeric(numericColumns.length)}
              </Badge>
              {activeFilters.length > 0 && (
                <Badge variant="light" color="blue">
                  {t.csv.afterFilter(sorted.length.toLocaleString(locale))}
                </Badge>
              )}
            </Group>
          )}
          {parseErrors.length > 0 && (
            <Alert color="yellow" title={t.csv.parseProblem}>
              <Stack gap={2}>
                {parseErrors.map((e, i) => (
                  <Text key={i} size="xs">
                    {e}
                  </Text>
                ))}
              </Stack>
            </Alert>
          )}
        </Stack>
      </Card>

      {rows.length > 0 && (
        <>
          <Card withBorder>
            <Group justify="space-between" mb="sm" align="flex-end">
              <div>
                <Title order={4}>{t.csv.chart}</Title>
                <Text size="sm" c="dimmed">
                  {t.csv.chartHint}
                </Text>
              </div>
              <Group gap="sm">
                <Select
                  label={t.csv.xAxis}
                  data={columns.map((c) => c.name)}
                  value={xKey}
                  onChange={setXKey}
                  searchable
                  w={170}
                />
                <Select
                  label={t.csv.yAxis}
                  description={aggregation === 'count' ? t.csv.yNotNeeded : undefined}
                  data={numericColumns.map((c) => c.name)}
                  value={yKey}
                  onChange={setYKey}
                  disabled={aggregation === 'count'}
                  searchable
                  w={170}
                />
                <Select
                  label={t.csv.aggregation}
                  data={[
                    { value: 'none', label: t.csv.aggNone },
                    { value: 'sum', label: t.csv.aggSum },
                    { value: 'mean', label: t.csv.aggMean },
                    { value: 'count', label: t.csv.aggCount },
                  ]}
                  value={aggregation}
                  onChange={(v) => setAggregation((v as Aggregation) ?? 'none')}
                  w={190}
                />
                <SegmentedControl
                  value={chartType}
                  onChange={(v) => setChartType(v as 'line' | 'bar')}
                  data={[
                    { value: 'bar', label: t.csv.bar },
                    { value: 'line', label: t.csv.line },
                  ]}
                />
              </Group>
            </Group>

            {series.omitted > 0 && (
              <Alert color="blue" variant="light" mb="sm">
                {t.csv.truncated(
                  series.points.length,
                  (series.points.length + series.omitted).toLocaleString(locale),
                )}
              </Alert>
            )}
            {series.skipped > 0 && (
              <Text size="xs" c="dimmed" mb="xs">
                {t.csv.skipped(series.skipped.toLocaleString(locale))}
              </Text>
            )}

            <SimpleChart
              points={series.points}
              type={chartType}
              xLabel={xKey ?? ''}
              yLabel={
                aggregation === 'count'
                  ? t.csv.countLabel
                  : `${yKey ?? ''}${aggregation === 'sum' ? t.csv.sumSuffix : aggregation === 'mean' ? t.csv.meanSuffix : ''}`
              }
            />
          </Card>

          <Card withBorder>
            <Group justify="space-between" mb="sm">
              <Title order={4}>{t.csv.table}</Title>
              <Group gap="xs">
                {activeFilters.length > 0 && (
                  <Button
                    size="xs"
                    variant="subtle"
                    leftSection={<IconX size={14} />}
                    onClick={() => {
                      setFilters({})
                      setPage(1)
                    }}
                  >
                    {t.csv.resetFilters}
                  </Button>
                )}
                <Button
                  size="xs"
                  variant="default"
                  leftSection={<IconDownload size={14} />}
                  onClick={downloadFiltered}
                >
                  {t.csv.downloadFiltered}
                </Button>
              </Group>
            </Group>

            <div style={{ overflowX: 'auto' }}>
              <Table striped highlightOnHover fz="xs" miw={600}>
                <Table.Thead>
                  <Table.Tr>
                    {columns.map((col) => (
                      <Table.Th key={col.name} style={{ minWidth: 140 }}>
                        <Group
                          gap={4}
                          wrap="nowrap"
                          style={{ cursor: 'pointer' }}
                          onClick={() =>
                            setSort((s) =>
                              s?.key === col.name && s.direction === 'asc'
                                ? { key: col.name, direction: 'desc' }
                                : { key: col.name, direction: 'asc' },
                            )
                          }
                        >
                          <Text size="xs" fw={600}>
                            {col.name}
                          </Text>
                          <Text size="xs" c="dimmed">
                            {sort?.key === col.name ? (sort.direction === 'asc' ? '▲' : '▼') : ''}
                          </Text>
                          <Badge
                            size="xs"
                            variant="light"
                            color={col.type === 'number' ? 'teal' : 'gray'}
                          >
                            {col.type === 'number' ? '123' : 'abc'}
                          </Badge>
                        </Group>
                        <TextInput
                          size="xs"
                          mt={4}
                          placeholder={t.csv.filterPlaceholder}
                          value={filters[col.name] ?? ''}
                          onChange={(e) => {
                            setFilters((f) => ({ ...f, [col.name]: e.currentTarget.value }))
                            setPage(1)
                          }}
                        />
                      </Table.Th>
                    ))}
                  </Table.Tr>
                </Table.Thead>
                <Table.Tbody>
                  {pageRows.map((row, i) => (
                    <Table.Tr key={i}>
                      {columns.map((col) => (
                        <Table.Td
                          key={col.name}
                          style={
                            col.type === 'number'
                              ? { textAlign: 'right', fontVariantNumeric: 'tabular-nums' }
                              : undefined
                          }
                        >
                          {col.type === 'number' && typeof row[col.name] === 'number'
                            ? formatNumber(row[col.name] as number)
                            : String(row[col.name] ?? '')}
                        </Table.Td>
                      ))}
                    </Table.Tr>
                  ))}
                </Table.Tbody>
              </Table>
            </div>

            {sorted.length === 0 ? (
              <Text size="sm" c="dimmed" mt="sm">
                {t.csv.noMatch}
              </Text>
            ) : (
              <Group justify="space-between" mt="sm">
                <Text size="xs" c="dimmed">
                  {t.csv.range(
                    (page - 1) * PAGE_SIZE + 1,
                    Math.min(page * PAGE_SIZE, sorted.length),
                    sorted.length.toLocaleString(locale),
                  )}
                </Text>
                {pageCount > 1 && (
                  <Pagination value={page} onChange={setPage} total={pageCount} size="sm" />
                )}
              </Group>
            )}
          </Card>
        </>
      )}
    </Stack>
  )
}
