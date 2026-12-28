import axios from 'axios'

import { useI18n } from '../state/language-context'
import { errorMessage } from './api'

/**
 * A failed OGC request, in the participant's language.
 *
 * The proxy answers in German like the rest of the API, but this page is the one
 * a class works through in either language, and its four failure modes are worth
 * naming precisely — a refused host is a different lesson from a service that is
 * simply down.
 */
export function useOgcError(): (error: unknown) => string {
  const { t } = useI18n()
  return (error: unknown) => {
    const status = axios.isAxiosError(error) ? error.response?.status : undefined
    if (status === 400) {
      // The API says precisely what it refused — which host, which port, a
      // redirect it would not follow. That is more useful than a generic
      // sentence, so it wins when it is there.
      const detail = axios.isAxiosError(error) ? error.response?.data?.detail : undefined
      return typeof detail === 'string' && detail ? detail : t.ogc.errors.notAllowed
    }
    if (status === 413) return t.ogc.errors.tooLarge
    if (status === 429) return t.ogc.errors.rateLimited
    if (status === 502 || status === 503 || status === 504) return t.ogc.errors.unreachable
    return errorMessage(error)
  }
}
