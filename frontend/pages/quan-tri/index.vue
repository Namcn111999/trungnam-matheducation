<template>
  <div class="stack">
    <div class="page-head"><div><h1>Tổng quan</h1><p>Doanh thu, người dùng và việc cần xử lý.</p></div>
      <select v-model.number="days" class="select" style="width: 160px"><option :value="7">7 ngày</option><option :value="30">30 ngày</option><option :value="90">90 ngày</option></select></div>
    <div class="grid g4 m-2col">
      <div class="card stat"><b>{{ vnd(rev?.total_revenue) }}</b><span>Doanh thu {{ days }} ngày</span></div>
      <div class="card stat"><b>{{ rev?.total_orders ?? 0 }}</b><span>Đơn đã thanh toán</span></div>
      <div class="card stat"><b>{{ totalUsers }}</b><span>Người dùng</span></div>
      <div class="card stat"><b>{{ ov?.enrollments ?? 0 }}</b><span>Lượt ghi danh</span></div>
    </div>
    <div class="grid g-side">
      <div class="card"><b>Doanh thu theo ngày</b>
        <div class="chart"><div v-for="d in rev?.by_day || []" :key="d.day" class="bar" :title="`${dateVN(d.day)}: ${vnd(d.revenue)}`"><i :style="{ height: (d.revenue / maxRev) * 100 + '%' }" /></div></div>
        <div class="row between tiny muted"><span>{{ dateVN(rev?.date_from) }}</span><span>{{ dateVN(rev?.date_to) }}</span></div></div>
      <div class="card stack"><b>Cần xử lý</b>
        <NuxtLink to="/quan-tri/doi-soat" class="row between todo"><span><Ico name="qr" :size="18" /> Giao dịch cần đối soát</span><b>{{ review }}</b></NuxtLink>
        <NuxtLink to="/quan-tri/khoa-hoc" class="row between todo"><span><Ico name="play" :size="18" /> Khoá học chờ duyệt</span><b>{{ ov?.pending_course_reviews ?? 0 }}</b></NuxtLink>
        <NuxtLink to="/quan-tri/don-hang" class="row between todo"><span><Ico name="wallet" :size="18" /> Đơn chờ thanh toán</span><b>{{ ov?.pending_orders ?? 0 }}</b></NuxtLink>
        <NuxtLink v-if="!configured" to="/quan-tri/cai-dat" class="row between todo bad"><span><Ico name="settings" :size="18" /> Chưa cấu hình tài khoản nhận tiền</span><b>!</b></NuxtLink></div>
    </div>
    <div class="grid g2">
      <div class="card"><b>Doanh thu theo khoá học</b><div v-for="c in rev?.by_course || []" :key="c.course_id" class="row between line"><span class="ellipsis grow">{{ c.title }}</span><span class="small muted">{{ c.sold }} lượt</span><b>{{ vnd(c.revenue) }}</b></div></div>
      <div class="card"><b>Người dùng theo vai trò</b><div v-for="(n, r) in ov?.users || {}" :key="r" class="row between line"><span class="tag" :class="r">{{ ROLE_NAME[r as keyof typeof ROLE_NAME] }}</span><b>{{ n }}</b></div></div>
    </div>
  </div>
</template>
<script setup lang="ts">
import { ROLE_NAME } from '~/composables/useAuth'
definePageMeta({ layout: 'app', roles: ['admin'] })
const { api } = useApi()
const days = ref(30); const rev = ref<any>(null); const ov = ref<any>(null); const review = ref(0); const configured = ref(true)
const maxRev = computed(() => Math.max(1, ...(rev.value?.by_day || []).map((d: any) => d.revenue)))
const totalUsers = computed(() => Object.values(ov.value?.users || {}).reduce((s: number, n: any) => s + n, 0))
async function load() {
  const to = new Date(); const from = new Date(Date.now() - (days.value - 1) * 86400000)
  rev.value = await api('/admin/reports/revenue', { query: { date_from: from.toISOString().slice(0, 10), date_to: to.toISOString().slice(0, 10) } })
}
watch(days, load)
onMounted(async () => {
  load(); ov.value = await api('/admin/reports/overview')
  review.value = (await api<any>('/admin/bank-transactions/summary'))?.needs_review?.count || 0
  configured.value = (await api<any>('/admin/payment-settings')).configured
})
useHead({ title: 'Quản trị' })
</script>
<style scoped>
.chart { display: flex; gap: 3px; align-items: flex-end; height: 180px; margin: 16px 0 8px; }
.bar { flex: 1; height: 100%; display: flex; align-items: flex-end; } .bar i { width: 100%; background: var(--role); border-radius: 4px 4px 0 0; min-height: 2px; }
.todo { padding: 12px; border-radius: 12px; background: #FFFCF8; color: var(--ink); } .todo span { display: flex; gap: 8px; align-items: center; } .todo.bad { background: var(--bad-s); color: var(--bad); }
.line { padding: 8px 0; border-top: 1px solid var(--line); gap: 12px; }
</style>
