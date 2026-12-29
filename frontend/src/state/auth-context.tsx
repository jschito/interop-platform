import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'

import { api, setUnauthorizedHandler, type User } from '../lib/api'

type AuthState = {
  user: User | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (payload: RegisterPayload) => Promise<void>
  /** Record that the signed-in account accepts the terms of use as they stand now. */
  acceptTerms: () => Promise<void>
  logout: () => Promise<void>
}

export type RegisterPayload = {
  email: string
  password: string
  display_name: string
  course_code: string
  enrollment_key: string
  accept_terms: boolean
}

const AuthContext = createContext<AuthState | null>(null)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  // The session cookie is HttpOnly, so the only way to know whether we are signed
  // in is to ask the API once on mount.
  useEffect(() => {
    api
      .get<User>('/auth/me')
      .then((r) => setUser(r.data))
      .catch(() => setUser(null))
      .finally(() => setLoading(false))
  }, [])

  // Let the axios interceptor drop us to a logged-out state when any request
  // comes back 401 — an expired or revoked session — so RequireAuth redirects.
  // Asking again who we are does that, and in the local mode it opens a new session.
  useEffect(() => {
    setUnauthorizedHandler(() => {
      api
        .get<User>('/auth/me')
        .then((r) => setUser(r.data))
        .catch(() => setUser(null))
    })
    return () => setUnauthorizedHandler(null)
  }, [])

  const login = useCallback(async (email: string, password: string) => {
    const { data } = await api.post<User>('/auth/login', { email, password })
    setUser(data)
  }, [])

  const register = useCallback(async (payload: RegisterPayload) => {
    const { data } = await api.post<User>('/auth/register', payload)
    setUser(data)
  }, [])

  const acceptTerms = useCallback(async () => {
    const { data } = await api.post<User>('/auth/terms')
    setUser(data)
  }, [])

  const logout = useCallback(async () => {
    await api.post('/auth/logout')
    setUser(null)
  }, [])

  const value = useMemo(
    () => ({ user, loading, login, register, acceptTerms, logout }),
    [user, loading, login, register, acceptTerms, logout],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

/** One person on their own computer: no accounts, no courses, nobody to inform. */
export function useIsLocal(): boolean {
  return useAuth().user?.mode === 'local'
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
