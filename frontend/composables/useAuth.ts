export type Role = 'admin' | 'teacher' | 'assistant' | 'student' | 'parent'
export interface Me {
  id: number; email: string; full_name: string; role: Role; grade: number | null; school: string | null
  phone: string | null; avatar_url: string | null; parent_code: string | null
}

export const ROLE_HOME: Record<Role, string> = {
  student: '/hoc-sinh', parent: '/phu-huynh', teacher: '/giao-vien', assistant: '/giao-vien', admin: '/quan-tri',
}
export const ROLE_NAME: Record<Role, string> = {
  student: 'Học sinh', parent: 'Phụ huynh', teacher: 'Giáo viên', assistant: 'Trợ giảng', admin: 'Quản trị',
}

export function useAuth() {
  const { api, access, refresh } = useApi()
  const user = useState<Me | null>('me', () => null)
  const loaded = useState<boolean>('me_loaded', () => false)

  async function fetchMe(force = false) {
    if (loaded.value && !force) return user.value
    if (!access.value && !refresh.value) { loaded.value = true; user.value = null; return null }
    try { user.value = await api<Me>('/auth/me') } catch { user.value = null }
    loaded.value = true
    return user.value
  }
  function setTokens(t: { access_token: string; refresh_token: string }) {
    access.value = t.access_token
    refresh.value = t.refresh_token
  }
  async function login(login: string, password: string) {
    setTokens(await api('/auth/login', { method: 'POST', body: { login, password } }))
    return fetchMe(true)
  }
  async function register(body: Record<string, any>) {
    setTokens(await api('/auth/register', { method: 'POST', body }))
    return fetchMe(true)
  }
  function logout() {
    access.value = null
    refresh.value = null
    user.value = null
    navigateTo('/')
  }
  return { user, loaded, fetchMe, login, register, logout }
}
