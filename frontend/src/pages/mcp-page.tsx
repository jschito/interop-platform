import {
  Alert,
  Badge,
  Button,
  Card,
  Code,
  CopyButton,
  Group,
  List,
  NumberInput,
  Stack,
  Table,
  Text,
  TextInput,
  Title,
} from '@mantine/core'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { HintText } from '../components/hint-text'
import { mcpDe } from '../i18n/mcp.de'
import { mcpEn } from '../i18n/mcp.en'
import { api, errorMessage } from '../lib/api'
import { useI18n } from '../state/language-context'

type McpToken = {
  id: string
  name: string
  prefix: string
  created_at: string
  expires_at: string
  last_used_at: string | null
  revoked_at: string | null
  active: boolean
}

type TokenList = {
  tokens: McpToken[]
  mcp_url: string
  max_active: number
  max_days: number
  enabled: boolean
}

/**
 * Personal tokens for the MCP server «geo-kurs» (ARCHITECTURE.md §5.6). The token
 * is shown once, right after it is created; the API keeps only its hash.
 */
export function McpPage() {
  const { lang, locale } = useI18n()
  const tx = lang === 'de' ? mcpDe : mcpEn
  const queryClient = useQueryClient()
  const [name, setName] = useState('')
  const [days, setDays] = useState<number>(30)
  const [created, setCreated] = useState<string | null>(null)

  const { data } = useQuery({
    queryKey: ['mcp-tokens'],
    queryFn: async () => (await api.get<TokenList>('/me/mcp-tokens')).data,
  })

  const create = useMutation({
    mutationFn: async () =>
      (await api.post<McpToken & { token: string }>('/me/mcp-tokens', { name: name.trim() || 'MCP', days })).data,
    onSuccess: (token) => {
      setCreated(token.token)
      setName('')
      void queryClient.invalidateQueries({ queryKey: ['mcp-tokens'] })
    },
  })

  const revoke = useMutation({
    mutationFn: async (id: string) => api.delete(`/me/mcp-tokens/${id}`),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['mcp-tokens'] }),
  })

  const url = data?.mcp_url ?? `${window.location.origin}/mcp`
  const when = (iso: string | null) =>
    iso ? new Date(iso).toLocaleString(locale, { dateStyle: 'medium', timeStyle: 'short' }) : tx.never

  const snippets = [
    {
      label: tx.clients.claudeCode,
      code: `claude mcp add --transport http geo-kurs ${url} \\\n  --header "Authorization: Bearer gk_…"`,
    },
    {
      label: tx.clients.desktop,
      code: JSON.stringify(
        {
          mcpServers: {
            'geo-kurs': {
              command: 'npx',
              args: ['-y', 'mcp-remote', url, '--header', 'Authorization: Bearer gk_…'],
            },
          },
        },
        null,
        2,
      ),
    },
    {
      label: tx.clients.vscode,
      code: JSON.stringify(
        { servers: { 'geo-kurs': { type: 'http', url, headers: { Authorization: 'Bearer gk_…' } } } },
        null,
        2,
      ),
    },
  ]

  return (
    <Stack maw={900}>
      <Title order={2}>{tx.title}</Title>
      <Text size="sm" component="div">
        <HintText>{tx.intro}</HintText>
      </Text>
      {data && !data.enabled && <Alert color="yellow">{tx.disabled}</Alert>}

      <Card withBorder>
        <Stack gap="xs">
          <Text fw={600}>{tx.endpoint}</Text>
          <Group gap="xs">
            <Code>{url}</Code>
            <CopyButton value={url}>
              {({ copied, copy }) => (
                <Button size="xs" variant="light" onClick={copy}>
                  {copied ? tx.copied : tx.copy}
                </Button>
              )}
            </CopyButton>
          </Group>
          <Text fw={600} mt="sm">
            {tx.tools}
          </Text>
          <List size="sm">
            {tx.toolList.map((item) => (
              <List.Item key={item}>
                <HintText>{item}</HintText>
              </List.Item>
            ))}
          </List>
        </Stack>
      </Card>

      <Card withBorder>
        <Stack>
          <Title order={4}>{tx.newToken}</Title>
          <Group align="flex-end">
            <TextInput
              label={tx.name}
              placeholder={tx.namePlaceholder}
              value={name}
              maxLength={60}
              onChange={(e) => setName(e.currentTarget.value)}
              w={280}
            />
            <NumberInput
              label={tx.days}
              value={days}
              min={1}
              max={data?.max_days ?? 90}
              onChange={(v) => setDays(typeof v === 'number' ? v : 30)}
              w={140}
            />
            <Button onClick={() => create.mutate()} loading={create.isPending} disabled={data && !data.enabled}>
              {tx.create}
            </Button>
          </Group>
          {data && (
            <Text size="xs" c="dimmed">
              {tx.limits(data.max_active, data.max_days)}
            </Text>
          )}
          {create.isError && <Alert color="red">{errorMessage(create.error)}</Alert>}
          {created && (
            <Alert color="green" title={tx.createdTitle} withCloseButton onClose={() => setCreated(null)}>
              <Stack gap="xs">
                <Group gap="xs">
                  <Code>{created}</Code>
                  <CopyButton value={created}>
                    {({ copied, copy }) => (
                      <Button size="xs" variant="light" onClick={copy}>
                        {copied ? tx.copied : tx.copy}
                      </Button>
                    )}
                  </CopyButton>
                </Group>
                <Text size="sm" component="div">
                  <HintText>{tx.createdHint}</HintText>
                </Text>
              </Stack>
            </Alert>
          )}
        </Stack>
      </Card>

      <Card withBorder>
        <Stack>
          <Title order={4}>{tx.yourTokens}</Title>
          {revoke.isError && <Alert color="red">{errorMessage(revoke.error)}</Alert>}
          {data && data.tokens.length === 0 ? (
            <Text size="sm" c="dimmed">
              {tx.none}
            </Text>
          ) : (
            <Table.ScrollContainer minWidth={640}>
              <Table>
                <Table.Thead>
                  <Table.Tr>
                    <Table.Th>{tx.colName}</Table.Th>
                    <Table.Th>{tx.colPrefix}</Table.Th>
                    <Table.Th>{tx.colExpires}</Table.Th>
                    <Table.Th>{tx.colUsed}</Table.Th>
                    <Table.Th>{tx.colState}</Table.Th>
                    <Table.Th />
                  </Table.Tr>
                </Table.Thead>
                <Table.Tbody>
                  {data?.tokens.map((tok) => (
                    <Table.Tr key={tok.id}>
                      <Table.Td>{tok.name}</Table.Td>
                      <Table.Td>
                        <Code>{tok.prefix}…</Code>
                      </Table.Td>
                      <Table.Td>{when(tok.expires_at)}</Table.Td>
                      <Table.Td>{when(tok.last_used_at)}</Table.Td>
                      <Table.Td>
                        <Badge color={tok.active ? 'green' : 'gray'} variant="light">
                          {tok.active ? tx.active : tok.revoked_at ? tx.revoked : tx.expired}
                        </Badge>
                      </Table.Td>
                      <Table.Td>
                        {tok.active && (
                          <Button
                            size="xs"
                            color="red"
                            variant="subtle"
                            loading={revoke.isPending && revoke.variables === tok.id}
                            onClick={() => window.confirm(tx.revokeConfirm) && revoke.mutate(tok.id)}
                          >
                            {tx.revoke}
                          </Button>
                        )}
                      </Table.Td>
                    </Table.Tr>
                  ))}
                </Table.Tbody>
              </Table>
            </Table.ScrollContainer>
          )}
        </Stack>
      </Card>

      <Card withBorder>
        <Stack>
          <Title order={4}>{tx.setupTitle}</Title>
          <Text size="sm" component="div">
            <HintText>{tx.setupHint}</HintText>
          </Text>
          <Text fw={600} size="sm">
            {tx.clients.openwebui}
          </Text>
          <Text size="sm" component="div">
            <HintText>{tx.clients.openwebuiText}</HintText>
          </Text>
          {snippets.map((s) => (
            <Stack gap={4} key={s.label}>
              <Text fw={600} size="sm">
                {s.label}
              </Text>
              <Code block>{s.code}</Code>
            </Stack>
          ))}
        </Stack>
      </Card>
    </Stack>
  )
}
