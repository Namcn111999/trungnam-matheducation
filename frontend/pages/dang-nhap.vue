<template>
  <div class="auth container">
    <div class="art m-hide t-hide">
      <AppLogo :size="48" />
      <h2 class="mt2">Mỗi ngày một bài Toán,<br />vững vàng cả năm học.</h2>
      <div class="pills">
        <div class="card row"><span class="icbox role-student"><Ico name="book" /></span><div><b>12.000+ lời giải SGK</b><div class="small muted">Theo từng trang sách</div></div></div>
        <div class="card row"><span class="icbox role-teacher"><Ico name="check" /></span><div><b>Thầy cô chấm bài</b><div class="small muted">Nhận xét chi tiết từng câu</div></div></div>
        <div class="card row"><span class="icbox role-arena"><Ico name="trophy" /></span><div><b>Đấu trường Toán</b><div class="small muted">Leo hạng cùng bạn bè</div></div></div>
      </div>
    </div>
    <div class="card form" :class="`role-${role}`">
      <div class="tabs mb"><button :class="{ on: tab === 'login' }" @click="tab = 'login'">Đăng nhập</button><button :class="{ on: tab === 'register' }" @click="tab = 'register'">Tạo tài khoản</button></div>
      <form v-if="tab === 'login'" class="stack" @submit.prevent="doLogin">
        <h2 style="margin: 0">Chào mừng trở lại!</h2>
        <label class="field"><span>Email hoặc số điện thoại</span><input v-model="f.login" class="input" autocomplete="username" required /></label>
        <label class="field"><span>Mật khẩu</span><input v-model="f.password" class="input" type="password" autocomplete="current-password" required /></label>
        <p v-if="err" class="error">{{ err }}</p>
        <button class="btn brand block lg" :disabled="busy">{{ busy ? 'Đang đăng nhập…' : 'Đăng nhập' }}</button>
        <p class="small muted center">Quên mật khẩu? Liên hệ giáo viên hoặc quản trị để được cấp lại.</p>
      </form>
      <form v-else class="stack" @submit.prevent="doRegister">
        <h2 style="margin: 0">Tạo tài khoản miễn phí</h2>
        <div class="roles">
          <button v-for="r in roleOpts" :key="r.v" type="button" class="rb" :class="[`role-${r.v}`, { on: role === r.v }]" @click="role = r.v">
            <span class="icbox"><Ico :name="r.icon" /></span><b>{{ r.label }}</b></button>
        </div>
        <template v-if="role === 'teacher'">
          <div class="card soft"><b>Tài khoản giáo viên</b><p class="small" style="margin: 4px 0 0">Để bảo đảm chất lượng, tài khoản giáo viên do quản trị cấp. Vui lòng liên hệ Trung Nam để được tạo tài khoản và hướng dẫn sử dụng.</p></div>
        </template>
        <template v-else>
          <label class="field"><span>Họ và tên</span><input v-model="r.full_name" class="input" required minlength="2" /></label>
          <div class="grid g2">
            <label class="field"><span>Email</span><input v-model="r.email" class="input" type="email" required autocomplete="email" /></label>
            <label class="field"><span>Số điện thoại</span><input v-model="r.phone" class="input" inputmode="tel" placeholder="Không bắt buộc" /></label>
          </div>
          <label v-if="role === 'student'" class="field"><span>Đang học lớp</span>
            <select v-model.number="r.grade" class="select" required><option v-for="g in GRADES" :key="g" :value="g">Lớp {{ g }}</option></select></label>
          <label class="field"><span>Mật khẩu</span><input v-model="r.password" class="input" type="password" required minlength="8" autocomplete="new-password" /><span class="hint">Tối thiểu 8 ký tự</span></label>
          <p v-if="err" class="error">{{ err }}</p>
          <button class="btn block lg" :disabled="busy">{{ busy ? 'Đang tạo…' : 'Tạo tài khoản' }}</button>
        </template>
      </form>
    </div>
  </div>
</template>
<script setup lang="ts">
import { ROLE_HOME } from '~/composables/useAuth'
const route = useRoute()
const { login, register } = useAuth()
const tab = ref(route.query.tab === 'register' ? 'register' : 'login')
const role = ref<string>((route.query.role as string) || 'student')
const roleOpts = [{ v: 'student', label: 'Học sinh', icon: 'user' }, { v: 'parent', label: 'Phụ huynh', icon: 'users' }, { v: 'teacher', label: 'Giáo viên', icon: 'edit' }]
const f = reactive({ login: '', password: '' })
const r = reactive({ full_name: '', email: '', phone: '', grade: 6, password: '' })
const err = ref(''); const busy = ref(false)
const next = (u: any) => navigateTo((route.query.next as string) || ROLE_HOME[u.role as keyof typeof ROLE_HOME])
async function doLogin() {
  err.value = ''; busy.value = true
  try { next(await login(f.login.trim(), f.password)) } catch (e: any) { err.value = e.message }
  busy.value = false
}
async function doRegister() {
  err.value = ''; busy.value = true
  try { next(await register({ ...r, phone: r.phone || null, grade: role.value === 'student' ? r.grade : null, role: role.value })) } catch (e: any) { err.value = e.message }
  busy.value = false
}
useSeoMeta({ title: 'Đăng nhập', robots: 'noindex' })
</script>
<style scoped>
.auth { display: grid; grid-template-columns: 1fr 480px; gap: 48px; align-items: center; min-height: calc(100vh - 72px); padding-top: 40px; padding-bottom: 40px; }
.art { background: radial-gradient(600px 300px at 30% 20%, #FFF1DC, transparent), #FFF9F2; border-radius: 32px; padding: 48px; height: 100%; display: flex; flex-direction: column; }
.pills { display: flex; flex-direction: column; gap: 14px; margin-top: 24px; max-width: 360px; }
.form { padding: 30px; }
.roles { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
.rb { background: #fff; border: 2px solid var(--line); border-radius: 16px; padding: 14px 8px; cursor: pointer; display: flex; flex-direction: column; align-items: center; gap: 6px; }
.rb.on { border-color: var(--role); background: var(--role-s); }
@media (max-width: 1100px) { .auth { grid-template-columns: 1fr; max-width: 560px; } }
@media (max-width: 700px) { .form { padding: 20px; } }
</style>
