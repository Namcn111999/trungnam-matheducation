<template>
  <div class="stack">
    <div class="page-head"><div><h1>Người dùng</h1><p>Tạo tài khoản giáo viên / trợ giảng, khoá tài khoản vi phạm.</p></div><button class="btn" @click="open = true"><Ico name="plus" :size="16" /> Tạo tài khoản</button></div>
    <div class="row wrap"><button v-for="r in roles" :key="r[0]" class="chip" :class="{ on: role === r[0] }" @click="role = r[0]">{{ r[1] }}</button><input v-model="q" class="input" style="max-width: 260px" placeholder="Tên, email, SĐT" @keyup.enter="load" /></div>
    <div class="table-wrap"><table class="table"><thead><tr><th>Họ tên</th><th>Email</th><th>Vai trò</th><th>Lớp</th><th>Đăng nhập gần nhất</th><th /></tr></thead><tbody>
      <tr v-for="u in list" :key="u.id" :class="{ off: !u.is_active }"><td><b>{{ u.full_name }}</b></td><td class="small">{{ u.email }}</td><td><span class="tag" :class="u.role">{{ ROLE_NAME[u.role as keyof typeof ROLE_NAME] }}</span></td><td>{{ u.grade || '–' }}</td><td class="small muted">{{ ago(u.last_login_at) || 'Chưa' }}</td>
        <td><button class="btn sm white" @click="toggle(u)">{{ u.is_active ? 'Khoá' : 'Mở khoá' }}</button></td></tr>
    </tbody></table></div>
    <Pager :page="page" :total="total" :size="50" @go="(p) => { page = p; load() }" />
    <Modal :open="open" title="Tạo tài khoản" @close="open = false">
      <form class="stack" @submit.prevent="create">
        <div class="row wrap"><button v-for="r in ['teacher', 'assistant', 'student', 'parent', 'admin']" :key="r" type="button" class="chip" :class="{ on: f.role === r }" @click="f.role = r">{{ ROLE_NAME[r as keyof typeof ROLE_NAME] }}</button></div>
        <label class="field"><span>Họ tên</span><input v-model="f.full_name" class="input" required /></label>
        <div class="grid g2"><label class="field"><span>Email</span><input v-model="f.email" type="email" class="input" required /></label><label class="field"><span>SĐT</span><input v-model="f.phone" class="input" /></label></div>
        <label class="field"><span>Mật khẩu tạm</span><input v-model="f.password" class="input" required minlength="8" /><span class="hint">Người dùng nên đổi sau lần đăng nhập đầu.</span></label>
        <button class="btn">Tạo</button>
      </form>
    </Modal>
  </div>
</template>
<script setup lang="ts">
import { ROLE_NAME } from '~/composables/useAuth'
definePageMeta({ layout: 'app', roles: ['admin'] })
const { api } = useApi()
const toast = useToast()
const roles = [['', 'Tất cả'], ['student', 'Học sinh'], ['parent', 'Phụ huynh'], ['teacher', 'Giáo viên'], ['assistant', 'Trợ giảng'], ['admin', 'Quản trị']]
const role = ref(''); const q = ref(''); const list = ref<any[]>([]); const total = ref(0); const page = ref(1); const open = ref(false)
const f = reactive<any>({ role: 'teacher', full_name: '', email: '', phone: '', password: '' })
async function load() { const r = await api<any>('/admin/users', { query: { role: role.value, q: q.value, page: page.value, size: 50 } }); list.value = r.items; total.value = r.total }
watch(role, () => { page.value = 1; load() }); onMounted(load)
async function create() { try { await api('/admin/users', { method: 'POST', body: { ...f, phone: f.phone || null } }); open.value = false; toast.ok('Đã tạo tài khoản'); load() } catch (e: any) { toast.bad(e.message) } }
async function toggle(u: any) { await api(`/admin/users/${u.id}`, { method: 'PATCH', body: { is_active: !u.is_active } }); load() }
useHead({ title: 'Người dùng' })
</script>
<style scoped>.off td { opacity: .5; }</style>
