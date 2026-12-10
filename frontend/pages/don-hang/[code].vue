<template>
  <div class="container section" style="max-width: 860px">
    <div v-if="order" class="card stack">
      <div class="row between wrap"><div><span class="muted small">Đơn hàng</span><h2 style="margin: 0">{{ order.code }}</h2></div>
        <span class="tag" :class="{ ok: order.status === 'paid', warn: order.status === 'pending', bad: ['cancelled', 'expired'].includes(order.status) }">{{ STATUS[order.status] }}</span></div>
      <template v-if="order.status === 'paid'">
        <div class="paid"><span class="icbox role-student" style="width: 72px; height: 72px; border-radius: 24px"><Ico name="check" :size="36" /></span>
          <h2>Thanh toán thành công!</h2><p class="muted">Quyền học đã được kích hoạt. Chúc bạn học thật tốt.</p>
          <div class="row wrap" style="justify-content: center"><NuxtLink :to="homeLink" class="btn brand lg">Vào học ngay</NuxtLink></div></div>
      </template>
      <template v-else-if="order.status === 'pending'">
        <QrPay v-if="extra" :extra="extra" />
        <div v-else class="skeleton" style="height: 260px" />
        <div class="row wait"><span class="spin" /> Đang chờ ngân hàng xác nhận… trang sẽ tự cập nhật.</div>
        <button class="btn white sm" style="align-self: flex-start" @click="cancel">Huỷ đơn</button>
      </template>
      <template v-else><p>Đơn đã {{ STATUS[order.status].toLowerCase() }}. <NuxtLink to="/bang-gia">Tạo đơn mới</NuxtLink></p></template>
      <div><div v-for="i in order.items" :key="i.title" class="row between line"><span>{{ i.title }}</span><b>{{ vnd(i.price) }}</b></div>
        <div class="row between line"><b>Tổng</b><b class="amt">{{ vnd(order.total) }}</b></div></div>
    </div>
  </div>
</template>
<script setup lang="ts">
import { ROLE_HOME } from '~/composables/useAuth'
definePageMeta({ roles: [] })
const route = useRoute()
const { api } = useApi()
const { user } = useAuth()
const code = route.params.code as string
const order = ref<any>(null); const extra = ref<any>(null)
const STATUS: Record<string, string> = { pending: 'Chờ thanh toán', paid: 'Đã thanh toán', cancelled: 'Đã huỷ', expired: 'Hết hạn', refunded: 'Đã hoàn tiền' }
const homeLink = computed(() => (user.value ? ROLE_HOME[user.value.role] : '/'))
let timer: any
async function load() {
  order.value = await api(`/orders/${code}`, { query: { sync: false } })
  if (order.value.status !== 'pending') clearInterval(timer)
}
onMounted(async () => {
  await load()
  const cached = sessionStorage.getItem('qr_' + code)
  if (order.value.status === 'pending') {
    extra.value = cached ? JSON.parse(cached) : (await api<any>(`/orders/${code}/pay`, { method: 'POST', body: { provider: 'vietqr' } })).extra
    timer = setInterval(load, 3000)
  }
})
onBeforeUnmount(() => clearInterval(timer))
async function cancel() { await api(`/orders/${code}/cancel`, { method: 'POST' }); load() }
useSeoMeta({ title: 'Đơn hàng', robots: 'noindex' })
</script>
<style scoped>
.paid { text-align: center; display: flex; flex-direction: column; align-items: center; gap: 8px; padding: 20px; }
.wait { color: var(--muted); font-weight: 700; }
.spin { width: 18px; height: 18px; border: 3px solid var(--line); border-top-color: var(--brand); border-radius: 99px; animation: s 1s linear infinite; }
@keyframes s { to { transform: rotate(360deg); } }
.line { padding: 8px 0; border-top: 1px solid var(--line); } .amt { color: var(--brand-t); font-size: 18px; }
</style>
