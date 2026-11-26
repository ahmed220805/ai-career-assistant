import axios from 'axios'

// Accepts '/api', a full origin, a full /api URL, or a bare onrender.com hostname.
const configuredApiUrl = import.meta.env.VITE_API_URL || '/api'
const API_URL = (() => {
  const value = configuredApiUrl.trim().replace(/\/+$/, '')
  if (!value || value === '/api') return '/api'
  const withProtocol = /^https?:\/\//i.test(value) ? value : `https://${value}`
  return withProtocol.endsWith('/api') ? withProtocol : `${withProtocol}/api`
})()

const api = axios.create({
  baseURL: API_URL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 60000,
})

export const tokenStore = {
  getAccess: () => localStorage.getItem('ca_access_token'),
  getRefresh: () => localStorage.getItem('ca_refresh_token'),
  set: (access, refresh) => {
    localStorage.setItem('ca_access_token', access)
    if (refresh) localStorage.setItem('ca_refresh_token', refresh)
  },
  clear: () => {
    localStorage.removeItem('ca_access_token')
    localStorage.removeItem('ca_refresh_token')
  },
}

let refreshPromise = null

api.interceptors.request.use((config) => {
  const token = tokenStore.getAccess()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config
    const status = error.response?.status
    if (status === 401 && original && !original._retry && !original.url?.includes('/auth/')) {
      original._retry = true
      try {
        if (!refreshPromise) {
          const refresh = tokenStore.getRefresh()
          if (!refresh) throw new Error('No refresh token')
          refreshPromise = axios.post(`${API_URL}/auth/refresh`, { refresh_token: refresh })
        }
        const { data } = await refreshPromise
        tokenStore.set(data.access_token, data.refresh_token)
        original.headers.Authorization = `Bearer ${data.access_token}`
        return api(original)
      } catch (e) {
        tokenStore.clear()
        if (!window.location.pathname.startsWith('/login')) {
          window.location.href = '/login'
        }
      } finally {
        refreshPromise = null
      }
    }
    return Promise.reject(error)
  },
)

export async function downloadFile(url, filename) {
  const response = await api.get(url, { responseType: 'blob' })
  const blobUrl = window.URL.createObjectURL(new Blob([response.data]))
  const link = document.createElement('a')
  link.href = blobUrl
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.URL.revokeObjectURL(blobUrl)
}

export const getErrorMessage = (error) =>
  error?.response?.data?.error?.message ||
  error?.response?.data?.detail ||
  error?.message ||
  'Something went wrong. Please try again.'

export default api
