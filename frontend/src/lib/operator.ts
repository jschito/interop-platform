import { useQuery } from '@tanstack/react-query'

import { api } from './api'

/**
 * Who runs this instance.
 *
 * The imprint, the privacy policy and the terms of use speak for an operator, and
 * the software is published: a copy of it must never speak for the people who
 * wrote it. So the operator is not in the code. It comes from the server's
 * settings (OPERATOR_*, see deploy/.env.example) through /legal/operator, and
 * while nobody has configured one the legal pages show a notice instead of a text.
 */
export type Operator = {
  name: string
  legal_form_de: string
  legal_form_en: string
  owner: string
  register_no: string
  place_de: string
  place_en: string
  email: string
}

type OperatorInfo = {
  operator: Operator | null
  terms_required: boolean
  terms_version: string
}

export function useOperator(): {
  operator: Operator | null
  /** False on an instance without an operator: there are no terms to agree to. */
  termsRequired: boolean
  loading: boolean
} {
  const { data, isPending } = useQuery({
    queryKey: ['legal', 'operator'],
    queryFn: async () => (await api.get<OperatorInfo>('/legal/operator')).data,
    // Changes only with a restart of the server.
    staleTime: Infinity,
    retry: 1,
  })
  return {
    operator: data?.operator ?? null,
    // Unknown (the request failed) counts as required: the box is shown, and the
    // server decides.
    termsRequired: data ? data.terms_required : true,
    loading: isPending,
  }
}

/** The host this page was opened on — the instance the legal texts apply to. */
export function siteHost(): string {
  return window.location.host
}
