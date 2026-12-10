<template>
  <div class="container section">
    <div class="center"><span class="tag warn">Học nhiều hơn, tiết kiệm hơn</span><h1 class="mt">Bảng giá & gói thành viên</h1>
      <p class="muted">Tài khoản miễn phí đã học được rất nhiều. Gói Pro mở khoá toàn bộ lời giải, đề thi, tài liệu và các khoá học có gắn nhãn Pro.</p></div>
    <div class="grid g3 mt2">
      <div class="card plan">
        <h3>Miễn phí</h3><b class="p">0đ</b><span class="muted small">Mãi mãi</span>
        <ul><li v-for="x in free" :key="x"><Ico name="check" :size="16" /> {{ x }}</li></ul>
        <NuxtLink to="/dang-nhap?tab=register" class="btn white block">Tạo tài khoản</NuxtLink>
      </div>
      <div v-for="p in plans || []" :key="p.id" class="card plan" :class="{ best: p.code === 'pro_year' }">
        <span v-if="p.code === 'pro_year'" class="tag warn best-tag">Tiết kiệm nhất</span>
        <h3>{{ p.name }}</h3>
        <div><b class="p">{{ vnd(p.sale_price ?? p.price) }}</b> <s v-if="p.sale_price != null" class="muted">{{ vnd(p.price) }}</s></div>
        <span class="muted small">{{ p.duration_days >= 365 ? '/ năm' : p.duration_days >= 28 ? '/ tháng' : `/ ${p.duration_days} ngày` }}{{ p.max_students > 1 ? ` · tối đa ${p.max_students} con` : '' }}</span>
        <p v-if="p.description" class="small mt">{{ p.description }}</p>
        <ul><li v-for="x in p.features || []" :key="x"><Ico name="check" :size="16" /> {{ x }}</li></ul>
        <button class="btn block" :class="p.code === 'pro_year' ? 'cta' : 'brand'" @click="buy(p)">Chọn gói này</button>
      </div>
    </div>
    <div class="card mt2 row wrap between"><div><b>Thanh toán bằng mã QR ngân hàng</b><p class="small muted" style="margin: 0">Quét bằng bất kỳ ứng dụng ngân hàng nào — hệ thống tự kích hoạt trong vài giây sau khi nhận tiền.</p></div><Ico name="qr" :size="36" /></div>
  </div>
</template>
<script setup lang="ts">
const { api } = useApi()
const { user } = useAuth()
const { data: plans } = await useAsyncData('plans', () => api<any[]>('/plans'))
const free = ['Học thử các bài miễn phí', 'Xem lời giải SGK (5 bài/ngày)', 'Luyện đề công khai, đấu trường', 'Hỏi đáp cùng cộng đồng']
function buy(p: any) {
  if (!user.value) return navigateTo({ path: '/dang-nhap', query: { next: '/bang-gia' } })
  navigateTo({ path: '/thanh-toan', query: { plan: p.id } })
}
useSeoMeta({ title: 'Bảng giá gói Pro', description: 'Gói Pro Trung Nam Math: mở khoá toàn bộ lời giải, đề thi, tài liệu. Có gói gia đình cho nhiều con.' })
</script>
<style scoped>
.plan { display: flex; flex-direction: column; gap: 6px; position: relative; }
.plan.best { border: 2px solid var(--cta); box-shadow: 0 20px 40px rgba(224, 162, 28, .18); }
.best-tag { position: absolute; top: -12px; right: 18px; }
.p { font-size: 32px; font-weight: 900; }
.plan ul { list-style: none; padding: 0; margin: 12px 0; flex: 1; }
.plan li { display: flex; gap: 8px; padding: 4px 0; color: var(--body); } .plan li svg { color: var(--ok); margin-top: 4px; }
</style>
