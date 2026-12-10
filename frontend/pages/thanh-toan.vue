<template>
  <div class="container section" style="max-width: 980px">
    <div class="page-head"><div><h1>Thanh toán</h1><p>Kiểm tra đơn hàng rồi quét QR để thanh toán.</p></div></div>
    <div class="grid g-side">
      <div class="stack">
        <div class="card">
          <h3>Sản phẩm</h3>
          <div v-for="it in items" :key="it.key" class="row between item"><div><b>{{ it.title }}</b><div class="small muted">{{ it.sub }}</div></div><b>{{ vnd(it.price) }}</b></div>
          <Empty v-if="!items.length" title="Giỏ hàng trống" icon="cart" />
        </div>
        <div v-if="user?.role === 'parent' && !isFamily" class="card">
          <h3>Mua cho con</h3>
          <div v-if="children.length" class="row wrap"><button v-for="c in children" :key="c.id" class="chip" :class="{ on: beneficiary === c.id }" @click="beneficiary = c.id">{{ c.full_name }}{{ c.grade ? ` · lớp ${c.grade}` : '' }}</button></div>
          <p v-else class="small muted">Bạn chưa liên kết tài khoản của con. <NuxtLink to="/phu-huynh">Liên kết ngay</NuxtLink></p>
        </div>
        <div v-if="isFamily" class="card">
          <h3>Các con dùng gói gia đình</h3>
          <label v-for="c in children" :key="c.id" class="check"><input v-model="students" type="checkbox" :value="c.id" /> {{ c.full_name }}</label>
          <p v-if="!children.length" class="small muted">Hãy <NuxtLink to="/phu-huynh">liên kết tài khoản của con</NuxtLink> trước.</p>
        </div>
        <div v-if="courseIds.length" class="card row wrap">
          <input v-model="coupon" class="input grow" placeholder="Mã giảm giá" style="text-transform: uppercase" />
          <button class="btn white" :disabled="!coupon" @click="checkCoupon">Áp dụng</button>
          <span v-if="discount" class="tag ok">Giảm {{ vnd(discount) }}</span>
        </div>
      </div>
      <aside class="card stack">
        <div class="row between"><span class="muted">Tạm tính</span><b>{{ vnd(subtotal) }}</b></div>
        <div v-if="discount" class="row between"><span class="muted">Giảm giá</span><b class="ok">−{{ vnd(discount) }}</b></div>
        <div class="row between total"><span>Tổng cộng</span><b>{{ vnd(subtotal - discount) }}</b></div>
        <div class="card flat row" style="padding: 12px"><Ico name="qr" /><div class="small"><b>Chuyển khoản QR</b><br /><span class="muted">Tự động kích hoạt sau khi nhận tiền</span></div></div>
        <p v-if="err" class="error">{{ err }}</p>
        <button class="btn brand block lg" :disabled="busy || !items.length" @click="pay">{{ subtotal - discount === 0 ? 'Nhận miễn phí' : 'Tạo mã QR thanh toán' }}</button>
        <p class="tiny muted center"><Ico name="shield" :size="13" /> Không thu thông tin thẻ. Tiền chuyển thẳng vào tài khoản Trung Nam.</p>
      </aside>
    </div>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ roles: ['student', 'parent', 'teacher', 'admin', 'assistant'] })
const route = useRoute()
const { api } = useApi()
const { user } = useAuth()
const toList = (v: any) => (v ? (Array.isArray(v) ? v : [v]).map(Number) : [])
const courseIds = toList(route.query.course)
const docIds = toList(route.query.doc)
const planId = route.query.plan ? Number(route.query.plan) : null
const items = ref<any[]>([]); const plan = ref<any>(null)
const children = ref<any[]>([]); const beneficiary = ref<number | null>(route.query.for ? Number(route.query.for) : null)
const students = ref<number[]>([]); const coupon = ref(''); const discount = ref(0); const err = ref(''); const busy = ref(false)
const isFamily = computed(() => (plan.value?.max_students || 1) > 1)
const subtotal = computed(() => items.value.reduce((s, i) => s + i.price, 0))
onMounted(async () => {
  for (const id of courseIds) {
    const all = await api<any>('/courses', { query: { size: 100 } })
    const c = all.items.find((x: any) => x.id === id)
    if (c) items.value.push({ key: 'c' + id, title: c.title, sub: `Khoá học · Lớp ${c.grade}`, price: c.effective_price })
  }
  for (const id of docIds) {
    const all = await api<any>('/documents', { query: { size: 100, access: 'paid' } })
    const d = all.items.find((x: any) => x.id === id)
    if (d) items.value.push({ key: 'd' + id, title: d.title, sub: 'Tài liệu', price: d.price })
  }
  if (planId) {
    plan.value = (await api<any[]>('/plans')).find((p) => p.id === planId)
    if (plan.value) items.value.push({ key: 'p', title: plan.value.name, sub: `Gói thành viên · ${plan.value.duration_days} ngày`, price: plan.value.sale_price ?? plan.value.price })
  }
  if (user.value?.role === 'parent') {
    children.value = await api<any[]>('/parents/children')
    if (!beneficiary.value && children.value.length) beneficiary.value = children.value[0].id
    students.value = children.value.slice(0, plan.value?.max_students || 1).map((c) => c.id)
  }
})
async function checkCoupon() {
  try { const r = await api<any>('/coupons/check', { method: 'POST', body: { code: coupon.value, course_ids: courseIds } }); discount.value = r.discount; useToast().ok('Đã áp dụng mã') } catch (e: any) { discount.value = 0; useToast().bad(e.message) }
}
async function pay() {
  err.value = ''; busy.value = true
  try {
    const body: any = { course_ids: courseIds, document_ids: docIds, plan_id: planId, provider: 'vietqr', coupon_code: discount.value ? coupon.value : null }
    if (user.value?.role === 'parent') { if (isFamily.value) body.student_ids = students.value; else body.beneficiary_id = beneficiary.value }
    const r = await api<any>('/orders/checkout', { method: 'POST', body })
    if (r.extra?.qr_payload) sessionStorage.setItem('qr_' + r.order.code, JSON.stringify(r.extra))
    navigateTo(`/don-hang/${r.order.code}`)
  } catch (e: any) { err.value = e.message }
  busy.value = false
}
useSeoMeta({ title: 'Thanh toán', robots: 'noindex' })
</script>
<style scoped>.item { padding: 12px 0; border-bottom: 1px solid var(--line); } .total { font-size: 20px; padding-top: 10px; border-top: 1px solid var(--line); } .ok { color: var(--ok); }</style>
