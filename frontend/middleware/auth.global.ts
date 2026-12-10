// Bảo vệ khu vực theo vai trò. Trang khai báo definePageMeta({ roles: [...] }).
// Trên máy chủ không đọc phiên đăng nhập: trang công khai được cache dùng chung cho mọi người.
import { ROLE_HOME } from '~/composables/useAuth'
export default defineNuxtRouteMiddleware(async (to) => {
  if (import.meta.server) return
  const roles = to.meta.roles as string[] | undefined
  const { fetchMe } = useAuth()
  const user = await fetchMe()
  if (!roles) return
  if (!user) return navigateTo({ path: '/dang-nhap', query: { next: to.fullPath } })
  if (roles.length && !roles.includes(user.role)) return navigateTo(ROLE_HOME[user.role])
})
