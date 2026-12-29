import {
  Alert,
  Button,
  Card,
  Group,
  Select,
  Stack,
  Stepper,
  Text,
  TextInput,
  Title,
} from '@mantine/core'
import { useMutation, useQuery } from '@tanstack/react-query'
import { useState } from 'react'

import { FederalDataNotice } from '../components/federal-data'
import { JobPanel } from '../components/job-panel'
import {
  api,
  errorMessage,
  type Job,
  type Material,
  type SeatCredentials,
} from '../lib/api'
import { useI18n } from '../state/language-context'

/**
 * ili2pg, as the three steps of the old import_data_to_schema.bat:
 * schema import → catalogue → inventory. Splitting them keeps the failure obvious
 * when a model does not compile, which is the usual case in class.
 */
export function InterlisPage() {
  const { t } = useI18n()
  const [step, setStep] = useState(0)
  const [schema, setSchema] = useState<string | null>(null)
  const [model, setModel] = useState('KGS_PBC_V2_2')
  const [dataset, setDataset] = useState('KGS_Katalog')
  const [materialKey, setMaterialKey] = useState<string | null>(null)
  const [jobId, setJobId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const { data: seats } = useQuery({
    queryKey: ['seats', 'mine'],
    queryFn: async () => (await api.get<SeatCredentials[]>('/seats/mine')).data,
  })
  const { data: materials } = useQuery({
    queryKey: ['materials'],
    queryFn: async () => (await api.get<Material[]>('/materials')).data,
  })

  const schemas = seats?.[0]?.schemas ?? []
  const transferFiles = (materials ?? []).filter((m) => m.kind === 'xtf' || m.kind === 'xml')

  const run = useMutation({
    mutationFn: async (kind: 'schema' | 'import') => {
      if (kind === 'schema') {
        return (
          await api.post<Job>('/jobs/ili2pg/schema', {
            model,
            target_schema: schema,
            srs_code: 2056,
          })
        ).data
      }
      return (
        await api.post<Job>('/jobs/ili2pg/import', {
          target_schema: schema,
          dataset,
          material_key: materialKey,
        })
      ).data
    },
    onSuccess: (job) => {
      setJobId(job.id)
      setError(null)
    },
    onError: (err) => setError(errorMessage(err)),
  })

  return (
    <Stack>
      <Title order={2}>{t.interlis.title}</Title>
      <Text c="dimmed" size="sm">
        {t.interlis.intro}
      </Text>

      <FederalDataNotice />

      <Card withBorder>
        <Select
          label={t.common.targetSchema}
          description={t.interlis.schemaDescription}
          data={schemas}
          value={schema}
          onChange={setSchema}
          placeholder={schemas.length ? t.common.chooseSchema : t.common.claimSeatFirst}
        />
      </Card>

      <Stepper active={step} onStepClick={setStep}>
        <Stepper.Step label={t.interlis.step1} description={t.interlis.step1Description}>
          <Card withBorder mt="md">
            <Stack>
              <TextInput
                label={t.interlis.model}
                description={t.interlis.modelExample}
                value={model}
                onChange={(e) => setModel(e.currentTarget.value)}
              />
              <Group>
                <Button
                  disabled={!schema || !model}
                  loading={run.isPending}
                  onClick={() => run.mutate('schema')}
                >
                  {t.interlis.startSchemaImport}
                </Button>
              </Group>
            </Stack>
          </Card>
        </Stepper.Step>

        <Stepper.Step label={t.interlis.step2} description={t.interlis.step2Description}>
          <Card withBorder mt="md">
            <Stack>
              <Select
                label={t.interlis.transferFile}
                data={transferFiles.map((m) => ({ value: m.key, label: m.name }))}
                value={materialKey}
                onChange={setMaterialKey}
                searchable
              />
              <TextInput
                label={t.interlis.dataset}
                description={t.interlis.datasetExample}
                value={dataset}
                onChange={(e) => setDataset(e.currentTarget.value)}
              />
              <Group>
                <Button
                  disabled={!schema || !materialKey || !dataset}
                  loading={run.isPending}
                  onClick={() => run.mutate('import')}
                >
                  {t.interlis.importData}
                </Button>
              </Group>
            </Stack>
          </Card>
        </Stepper.Step>
      </Stepper>

      {error && <Alert color="red">{error}</Alert>}

      {jobId && (
        <Card withBorder>
          <JobPanel jobId={jobId} />
        </Card>
      )}
    </Stack>
  )
}
