// Gọi API: tự gắn token, tự làm mới token khi hết hạn, chuẩn hoá thông báo lỗi tiếng Việt
// anon: không gửi token (dùng khi render SSR trang công khai có cache, tránh lộ dữ liệu cá nhân vào bộ nhớ đệm)
type Opts = { method?: string; body?: any; query?: Record<string, any>; raw?: boolean; anon?: boolean }

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) { super(message); this.status = status }
}

function errMessage(data: any, status: number): string {
  const d = data?.detail
  if (typeof d === 'string') return d
  if (Array.isArray(d) && d.length) {
    const first = d[0]
    const field = Array.isArray(first.loc) ? first.loc[first.loc.length - 1] : ''
    return `Dữ liệu chưa hợp lệ${field ? ` (${field})` : ''}: ${first.msg}`
  }
  if (status === 0) return 'Không kết nối được máy chủ'
  return `Có lỗi xảy ra (${status})`
}

let refreshing: Promise<boolean> | null = null

export function useApi() {
  const config = useRuntimeConfig()
  const access = useCookie<string | null>('tn_at', { sameSite: 'lax', maxAge: 60 * 60 * 24 * 30 })
  const refresh = useCookie<string | null>('tn_rt', { sameSite: 'lax', maxAge: 60 * 60 * 24 * 30 })
  const base = (import.meta.server ? config.apiInternal : config.public.apiBase) + '/api/v1'

  async function doRefresh(): Promise<boolean> {
    if (!refresh.value) return false
    if (!refreshing) {
      refreshing = $fetch<any>(base + '/auth/refresh', { method: 'POST', body: { refresh_token: refresh.value } })
        .then((t) => { access.value = t.access_token; refresh.value = t.refresh_token; return true })
        .catch(() => { access.value = null; refresh.value = null; return false })
        .finally(() => { setTimeout(() => (refreshing = null), 0) })
    }
    return refreshing
  }

  async function api<T = any>(path: string, opts: Opts = {}, retry = true): Promise<T> {
    const headers: Record<string, string> = {}
    if (access.value && !opts.anon) headers.Authorization = `Bearer ${access.value}`
    const query = opts.query ? Object.fromEntries(Object.entries(opts.query).filter(([, v]) => v !== undefined && v !== null && v !== '')) : undefined
    try {
      return await $fetch<T>(base + path, { method: (opts.method || 'GET') as any, body: opts.body, query, headers,
        responseType: opts.raw ? 'blob' : 'json' })
    } catch (e: any) {
      const status = e?.response?.status ?? 0
      if (status === 401 && retry && refresh.value && !path.startsWith('/auth/')) {
        if (await doRefresh()) return api<T>(path, opts, false)
      }
      throw new ApiError(status, errMessage(e?.data, status))
    }
  }

  return { api, access, refresh, base, wsBase: config.public.apiBase.replace(/^http/, 'ws') + '/api/v1' }
}
