<template>
  <div class="stack">
    <div class="page-head"><div><h1>Mua khoá học / gói cho con</h1><p>Thanh toán QR, kích hoạt ngay vào tài khoản của con.</p></div></div>
    <div class="card row wrap"><b>Mua cho:</b><button v-for="k in kids" :key="k.id" class="chip" :class="{ on: kid === k.id }" @click="kid = k.id">{{ k.full_name }}</button>
      <NuxtLink v-if="!kids.length" to="/phu-huynh">Liên kết tài khoản con trước</NuxtLink></div>
    <h3>Gói thành viên</h3>
    <div class="grid g3">
      <div v-for="p in plans" :key="p.id" class="card stack"><b>{{ p.name }}</b><span class="price">{{ vnd(p.sale_price ?? p.price) }}</span>
        <span class="small muted">{{ p.duration_days }} ngày{{ p.max_students > 1 ? ` · dùng chung tối đa ${p.max_students} con` : '' }}</span>
        <button class="btn sm" style="align-self: flex-start" :disabled="!kid && p.max_students <= 1" @click="buyPlan(p)">Chọn</button></div>
    </div>
    <h3>Khoá học lớp {{ grade }}</h3>
    <div class="grid g4"><div v-for="c in courses" :key="c.id" class="stack"><CourseCard :c="c" /><button class="btn sm" :disabled="!kid" @click="navigateTo(`/thanh-toan?course=${c.id}&for=${kid}`)">Mua cho con</button></div></div>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['parent'] })
const route = useRoute()
const { api } = useApi()
const kids = ref<any[]>([]); const kid = ref<number | null>(route.query.for ? Number(route.query.for) : null)
const plans = ref<any[]>([]); const courses = ref<any[]>([])
const grade = computed(() => kids.value.find((k) => k.id === kid.value)?.grade || 9)
onMounted(async () => {
  kids.value = await api('/parents/children'); if (!kid.value && kids.value.length) kid.value = kids.value[0].id
  plans.value = await api('/plans')
})
watch(grade, async (g) => { courses.value = (await api<any>('/courses', { query: { grade: g, size: 12 } })).items }, { immediate: true })
function buyPlan(p: any) { navigateTo(p.max_students > 1 ? `/thanh-toan?plan=${p.id}` : `/thanh-toan?plan=${p.id}&for=${kid.value}`) }
useHead({ title: 'Mua cho con' })
</script>
<style scoped>.price { font-size: 24px; font-weight: 900; color: var(--role-t); }</style>
