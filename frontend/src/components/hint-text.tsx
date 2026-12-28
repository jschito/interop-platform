import { Code, Text } from '@mantine/core'
import { Fragment, type ReactNode } from 'react'

/**
 * The little bit of Markdown the instructor hints actually use: **bold** and
 * `code`, with blank lines as paragraph breaks.
 *
 * Deliberately not a Markdown library and deliberately not innerHTML: hints are
 * instructor-authored, but they are still data in a database, and rendering them
 * as React elements means a stray angle bracket in a hint can never become
 * markup. It also keeps the strict CSP and the "no third-party assets" promise
 * in docs/ARCHITECTURE.md §7 intact.
 */
const TOKEN = /(\*\*[^*]+\*\*|`[^`]+`)/g

function renderInline(text: string): ReactNode[] {
  return text.split(TOKEN).map((part, i) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return <strong key={i}>{part.slice(2, -2)}</strong>
    }
    if (part.startsWith('`') && part.endsWith('`')) {
      return (
        <Code key={i} fz="xs">
          {part.slice(1, -1)}
        </Code>
      )
    }
    return <Fragment key={i}>{part}</Fragment>
  })
}

export function HintText({ children }: { children: string }) {
  const paragraphs = children.split(/\n\s*\n/)
  return (
    <>
      {paragraphs.map((p, i) => (
        <Text key={i} size="sm" mt={i === 0 ? 0 : 'xs'}>
          {renderInline(p.trim())}
        </Text>
      ))}
    </>
  )
}
