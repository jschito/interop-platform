import {
  Alert,
  Button,
  Card,
  Code,
  CopyButton,
  Group,
  List,
  Stack,
  Table,
  Text,
  Title,
} from '@mantine/core'
import { useState } from 'react'

import type { SeatCredentials } from '../lib/api'
import { useI18n } from '../state/language-context'
import { HintText } from './hint-text'

/**
 * A participant's personal database access, shown wherever they need it: the
 * dashboard right after login, and the dedicated access page. One component so
 * the two can never drift, and so the password-reveal logic lives in one place.
 *
 * `compact` drops the QGIS help and the psql block for the dashboard, where the
 * point is "here are your credentials at a glance" rather than a full walkthrough.
 */
export function SeatCredentialsCard({
  seat,
  compact = false,
}: {
  seat: SeatCredentials
  compact?: boolean
}) {
  const { t } = useI18n()
  return (
    <Card withBorder>
      <Stack>
        <Group justify="space-between">
          <Title order={4}>{seat.db_role}</Title>
          <CopyButton value={seat.connection_uri}>
            {({ copied, copy }) => (
              <Button size="xs" variant="light" onClick={copy}>
                {copied ? t.common.copied : t.seat.copyUri}
              </Button>
            )}
          </CopyButton>
        </Group>

        <Table withTableBorder>
          <Table.Tbody>
            <Row label={t.seat.host} value={seat.host} />
            <Row label={t.seat.port} value={String(seat.port)} />
            <Row label={t.seat.database} value={seat.database} />
            <Row label={t.seat.user} value={seat.db_role} />
            <Row label={t.seat.password} value={seat.db_password} secret />
            <Row label={t.seat.sslMode} value={seat.sslmode} />
          </Table.Tbody>
        </Table>

        <div>
          <Text fw={600} size="sm">
            {t.seat.schemas}
          </Text>
          <List size="sm">
            {seat.schemas.map((s) => (
              <List.Item key={s}>
                <Code>{s}</Code>
              </List.Item>
            ))}
          </List>
        </div>

        {!compact && (
          <>
            <div>
              <Text fw={600} size="sm">
                psql
              </Text>
              <Code block>{seat.psql_command}</Code>
            </div>

            <Alert color="blue" title="QGIS">
              <HintText>{t.seat.qgis}</HintText>
            </Alert>
          </>
        )}
      </Stack>
    </Card>
  )
}

function Row({ label, value, secret }: { label: string; value: string; secret?: boolean }) {
  const { t } = useI18n()
  const [revealed, setRevealed] = useState(false)
  const shown = secret && !revealed ? '••••••••••••' : value
  return (
    <Table.Tr>
      <Table.Td w={140}>
        <Text size="sm" fw={600}>
          {label}
        </Text>
      </Table.Td>
      <Table.Td>
        <Group gap="xs">
          <Code>{shown}</Code>
          {secret && (
            <Button size="compact-xs" variant="subtle" onClick={() => setRevealed((v) => !v)}>
              {revealed ? t.common.hide : t.common.show}
            </Button>
          )}
          <CopyButton value={value}>
            {({ copied, copy }) => (
              <Button size="compact-xs" variant="subtle" onClick={copy}>
                {copied ? t.common.copied : t.common.copy}
              </Button>
            )}
          </CopyButton>
        </Group>
      </Table.Td>
    </Table.Tr>
  )
}
