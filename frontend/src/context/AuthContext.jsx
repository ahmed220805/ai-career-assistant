import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import api, { getErrorMessage, tokenStore } from '../lib/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  const refreshUser = useCallback(async () => {
    if (!tokenStore.getAccess()) {
      setUser(null)
      setLoading(false)
      return null
    }
    try {
      const { data } = await api.get('/users/me')
      setUser(data)
      return data
    } catch {
      setUser(null)
      return null
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { refreshUser() }, [refreshUser])

  const login = async (email, password) => {
    const { data } = await api.post('/auth/login', { email, password })
    tokenStore.set(data.access_token, data.refresh_token)
    const me = await refreshUser()
    return me
  }

  const register = async (fullName, email, password) => {
    const { data } = await api.post('/auth/register', { full_name: fullName, email, password })
    tokenStore.set(data.access_token, data.refresh_token)
    return refreshUser()
  }

  const logout = async () => {
    try {
      const refresh = tokenStore.getRefresh()
      if (refresh) await api.post('/auth/logout', { refresh_token: refresh })
    } catch { /* ignore network errors on logout */ }
    tokenStore.clear()
    setUser(null)
  }

  const value = useMemo(() => ({
    user, loading, login, register, logout, refreshUser,
    isAuthenticated: Boolean(user),
  }), [user, loading, refreshUser])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}

export { getErrorMessage }
