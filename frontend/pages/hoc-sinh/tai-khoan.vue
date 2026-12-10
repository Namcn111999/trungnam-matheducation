<template>
  <div class="stack" style="max-width: 900px">
    <div class="page-head"><div><h1>Tài khoản & gói</h1></div></div>
    <div class="grid g2">
      <div class="card stack">
        <b>Thông tin cá nhân</b>
        <label class="field"><span>Họ tên</span><input v-model="f.full_name" class="input" /></label>
        <div class="grid g2"><label class="field"><span>Lớp</span><select v-model.number="f.grade" class="select"><option v-for="g in GRADES" :key="g" :value="g">Lớp {{ g }}</option></select></label>
          <label class="field"><span>Trường</span><input v-model="f.school" class="input" /></label></div>
        <label class="field"><span>Số điện thoại</span><input v-model="f.phone" class="input" /></label>
        <button class="btn" style="align-self: flex-start" @click="save">Lưu</button>
      </div>
      <div class="stack">
        <div class="card stack" :class="m?.is_pro ? 'role-arena soft' : ''">
          <b>Gói thành viên</b>
          <template v-if="m?.is_pro"><span class="big">PRO</span><span class="small">{{ m.plan?.name }}{{ m.expires_at ? ' · đến ' + dateVN(m.expires_at) : '' }}{{ m.via_parent ? ' · do bố mẹ đăng ký' : '' }}</span></template>
          <template v-else><span class="small muted">Tài khoản miễn phí · {{ m?.free_solutions_per_day }} lời giải/ngày</span><NuxtLink to="/bang-gia" class="btn cta" style="align-self: flex-start">Nâng cấp Pro</NuxtLink></template>
        </div>
        <div class="card stack"><b>Liên kết phụ huynh</b><p class="small muted" style="margin: 0">Bố mẹ nhập mã này trong tài khoản phụ huynh.</p><div class="code">{{ me?.parent_code }}</div><button class="btn white sm" style="align-self: flex-start" @click="regen">Đổi mã</button></div>
        <div class="card stack"><b>Đổi mật khẩu</b><input v-model="pw.old" type="password" class="input" placeholder="Mật khẩu hiện tại" /><input v-model="pw.new" type="password" class="input" placeholder="Mật khẩu mới (≥ 8 ký tự)" /><button class="btn white sm" style="align-self: flex-start" @click="changePw">Đổi mật khẩu</button></div>
        <NuxtLink to="/phu-huynh/don-hang" class="small bold">Lịch sử thanh toán</NuxtLink>
      </div>
    </div>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['student'] })
const { api, access, refresh } = useApi()
const { user: me, fetchMe } = useAuth()
const toast = useToast()
const m = ref<any>(null)
const f = reactive({ full_name: me.value?.full_name, grade: me.value?.grade, school: me.value?.school, phone: me.value?.phone })
const pw = reactive({ old: '', new: '' })
onMounted(async () => { m.value = await api('/me/membership') })
async function save() { try { await api('/auth/me', { method: 'PATCH', body: { ...f, phone: f.phone || null } }); await fetchMe(true); toast.ok('Đã lưu') } catch (e: any) { toast.bad(e.message) } }
async function regen() { await api('/students/me/parent-code', { method: 'POST' }); await fetchMe(true) }
async function changePw() { try { const t = await api<any>('/auth/change-password', { method: 'POST', body: { old_password: pw.old, new_password: pw.new } }); access.value = t.access_token; refresh.value = t.refresh_token; pw.old = pw.new = ''; toast.ok('Đã đổi mật khẩu') } catch (e: any) { toast.bad(e.message) } }
useHead({ title: 'Tài khoản' })
</script>
<style scoped>.big { font-size: 34px; font-weight: 900; color: var(--cta-t); } .code { font-size: 22px; font-weight: 900; letter-spacing: .15em; background: var(--role-s); color: var(--role-t); padding: 10px; border-radius: 14px; text-align: center; }</style>
