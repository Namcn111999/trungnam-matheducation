<template>
  <div class="shell" :class="`role-${user?.role || 'student'}`">
    <aside class="side" :class="{ open }">
      <div class="side-top"><AppLogo :size="36" /></div>
      <div class="who">
        <span class="avatar">{{ initials(user?.full_name) }}</span>
        <div class="grow"><b class="ellipsis" style="display: block">{{ user?.full_name }}</b>
          <span class="tag">{{ user ? ROLE_NAME[user.role] : '' }}<template v-if="user?.grade"> · Lớp {{ user.grade }}</template></span></div>
      </div>
      <nav class="snav" aria-label="Menu vai trò">
        <NuxtLink v-for="l in menu" :key="l.to" :to="l.to" :class="{ on: isOn(l.to) }" @click="open = false">
          <Ico :name="l.icon" :size="19" /> {{ l.label }}</NuxtLink>
      </nav>
      <div class="side-bottom">
        <NuxtLink to="/" class="sb-link"><Ico name="home" :size="18" /> Trang chủ</NuxtLink>
        <button class="sb-link" @click="logout"><Ico name="logout" :size="18" /> Đăng xuất</button>
      </div>
    </aside>
    <div v-if="open" class="scrim" @click="open = false" />
    <div class="main">
      <header class="top">
        <button class="icon-btn mob" aria-label="Mở menu" @click="open = true"><Ico name="menu" /></button>
        <div class="grow" />
        <NuxtLink v-if="user?.role === 'student'" to="/dau-truong" class="btn sm cta m-hide"><Ico name="swords" :size="16" /> Đấu trường</NuxtLink>
        <div class="bell-wrap">
          <button class="icon-btn" aria-label="Thông báo" @click="toggleNoti"><Ico name="bell" /><i v-if="unread" class="badge">{{ unread > 9 ? '9+' : unread }}</i></button>
          <div v-if="notiOpen" class="noti card">
            <div class="row between mb"><b>Thông báo</b><button class="btn sm ghost" @click="readAll">Đọc hết</button></div>
            <div v-if="!notis.length" class="small muted">Chưa có thông báo.</div>
            <NuxtLink v-for="n in notis" :key="n.id" :to="n.link || '#'" class="ni" :class="{ unread: !n.is_read }" @click="readOne(n)">
              <b>{{ n.title }}</b><span v-if="n.body" class="small muted">{{ n.body }}</span><span class="tiny muted">{{ ago(n.created_at) }}</span>
            </NuxtLink>
          </div>
        </div>
      </header>
      <main class="content"><slot /></main>
    </div>
    <ToastHost />
  </div>
</template>
<script setup lang="ts">
import { ROLE_NAME } from '~/composables/useAuth'
const { user, logout } = useAuth()
const { api } = useApi()
const route = useRoute()
const open = ref(false)
const MENUS: Record<string, { to: string; label: string; icon: string }[]> = {
  student: [
    { to: '/hoc-sinh', label: 'Tổng quan', icon: 'home' },
    { to: '/hoc-sinh/khoa-hoc', label: 'Khoá học của tôi', icon: 'play' },
    { to: '/hoc-sinh/bai-tap', label: 'Bài tập được giao', icon: 'edit' },
    { to: '/hoc-sinh/de-thi', label: 'Luyện đề', icon: 'file' },
    { to: '/dau-truong', label: 'Đấu trường', icon: 'swords' },
    { to: '/hoi-dap', label: 'Hỏi đáp', icon: 'chat' },
    { to: '/giai-bai-tap', label: 'Giải bài tập SGK', icon: 'book' },
    { to: '/hoc-sinh/tai-khoan', label: 'Tài khoản & gói', icon: 'user' },
  ],
  parent: [
    { to: '/phu-huynh', label: 'Tổng quan', icon: 'home' },
    { to: '/phu-huynh/mua-cho-con', label: 'Mua khoá học / gói', icon: 'cart' },
    { to: '/phu-huynh/don-hang', label: 'Lịch sử thanh toán', icon: 'wallet' },
    { to: '/hoi-dap', label: 'Hỏi giáo viên', icon: 'chat' },
  ],
  teacher: [
    { to: '/giao-vien', label: 'Tổng quan', icon: 'home' },
    { to: '/giao-vien/lop', label: 'Lớp học', icon: 'users' },
    { to: '/giao-vien/cham-bai', label: 'Chấm bài', icon: 'check' },
    { to: '/giao-vien/khoa-hoc', label: 'Khoá học & video', icon: 'play' },
    { to: '/giao-vien/de-thi', label: 'Đề thi & ngân hàng', icon: 'file' },
    { to: '/giao-vien/giao-an', label: 'Giáo án', icon: 'layers' },
    { to: '/giao-vien/tai-lieu', label: 'Tài liệu', icon: 'upload' },
    { to: '/giao-vien/loi-giai', label: 'Sách & lời giải', icon: 'book' },
    { to: '/giao-vien/phong-thi', label: 'Phòng thi trực tiếp', icon: 'bolt' },
    { to: '/hoi-dap', label: 'Hỏi đáp', icon: 'chat' },
  ],
  admin: [
    { to: '/quan-tri', label: 'Tổng quan', icon: 'chart' },
    { to: '/quan-tri/doi-soat', label: 'Đối soát chuyển khoản', icon: 'qr' },
    { to: '/quan-tri/don-hang', label: 'Đơn hàng', icon: 'wallet' },
    { to: '/quan-tri/gia', label: 'Giá & gói Pro', icon: 'tag' },
    { to: '/quan-tri/khoa-hoc', label: 'Duyệt khoá học', icon: 'play' },
    { to: '/quan-tri/nguoi-dung', label: 'Người dùng', icon: 'users' },
    { to: '/quan-tri/ma-giam-gia', label: 'Mã giảm giá', icon: 'star' },
    { to: '/quan-tri/cai-dat', label: 'Tài khoản nhận tiền', icon: 'settings' },
    { to: '/quan-tri/nhat-ky', label: 'Nhật ký bảo mật', icon: 'shield' },
    { to: '/giao-vien', label: 'Khu giáo viên', icon: 'layers' },
  ],
}
const menu = computed(() => MENUS[user.value?.role === 'assistant' ? 'teacher' : user.value?.role || 'student'] || [])
const isOn = (to: string) => route.path === to || (to.split('/').length > 2 && route.path.startsWith(to))

const unread = ref(0)
const notis = ref<any[]>([])
const notiOpen = ref(false)
async function loadUnread() { try { unread.value = (await api<any>('/notifications/unread-count')).count ?? 0 } catch {} }
async function toggleNoti() {
  notiOpen.value = !notiOpen.value
  if (notiOpen.value) notis.value = (await api<any>('/notifications', { query: { size: 15 } })).items
}
async function readOne(n: any) { notiOpen.value = false; if (!n.is_read) { await api(`/notifications/${n.id}/read`, { method: 'POST' }); loadUnread() } }
async function readAll() { await api('/notifications/read-all', { method: 'POST' }); unread.value = 0; notis.value.forEach((n) => (n.is_read = true)) }
let timer: any
onMounted(() => { loadUnread(); timer = setInterval(loadUnread, 60000) })
onBeforeUnmount(() => clearInterval(timer))
watch(() => route.path, () => { notiOpen.value = false })
</script>
<style scoped>
.shell { display: flex; min-height: 100vh; }
.side { width: 264px; flex: none; background: #fff; border-right: 1px solid var(--line); position: sticky; top: 0; height: 100vh;
  display: flex; flex-direction: column; padding: 18px 14px; overflow-y: auto; }
.side-top { padding: 2px 8px 16px; }
.who { display: flex; gap: 10px; align-items: center; padding: 12px; border-radius: 16px; background: var(--role-s); margin-bottom: 14px; }
.snav { display: flex; flex-direction: column; gap: 2px; }
.snav a { display: flex; align-items: center; gap: 11px; padding: 10px 12px; border-radius: 12px; font-weight: 800; color: var(--body); font-size: 15px; }
.snav a:hover { background: #FFF8F0; color: var(--ink); }
.snav a.on { background: var(--role-b); color: #fff; }
.side-bottom { margin-top: auto; padding-top: 14px; border-top: 1px solid var(--line); display: flex; flex-direction: column; }
.sb-link { display: flex; align-items: center; gap: 10px; padding: 9px 12px; color: var(--muted); font-weight: 700; background: none; border: 0; cursor: pointer; border-radius: 10px; text-align: left; }
.sb-link:hover { background: #FFF8F0; color: var(--ink); }
.main { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.top { height: 64px; display: flex; align-items: center; gap: 10px; padding: 0 28px; border-bottom: 1px solid var(--line); background: rgba(255, 253, 250, .9); position: sticky; top: 0; z-index: 30; backdrop-filter: blur(8px); }
.content { padding: 28px; max-width: 1280px; width: 100%; }
.mob { display: none; }
.bell-wrap { position: relative; }
.badge { position: absolute; top: -5px; right: -5px; background: var(--bad); color: #fff; font-style: normal; font-size: 11px; font-weight: 900; min-width: 18px; height: 18px; border-radius: 99px; display: flex; align-items: center; justify-content: center; padding: 0 4px; }
.noti { position: absolute; right: 0; top: 48px; width: min(360px, 92vw); max-height: 70vh; overflow: auto; padding: 16px; z-index: 40; }
.ni { display: flex; flex-direction: column; padding: 10px; border-radius: 12px; color: var(--ink); gap: 2px; }
.ni:hover { background: #FFF8F0; color: var(--ink); }
.ni.unread { background: var(--role-s); }
.scrim { display: none; }
@media (max-width: 1100px) {
  .side { position: fixed; left: 0; top: 0; z-index: 60; transform: translateX(-100%); transition: transform .2s; box-shadow: 0 0 40px rgba(0, 0, 0, .15); }
  .side.open { transform: none; }
  .scrim { display: block; position: fixed; inset: 0; background: rgba(40, 28, 20, .4); z-index: 55; }
  .mob { display: inline-flex; }
  .top { padding: 0 16px; }
}
@media (max-width: 700px) { .content { padding: 18px 16px 40px; } }
</style>
