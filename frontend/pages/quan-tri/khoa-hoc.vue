<template>
  <div class="stack">
    <div class="page-head"><div><h1>Duyệt khoá học</h1><p>Khoá học giáo viên gửi lên cần được duyệt trước khi mở bán.</p></div></div>
    <div v-for="c in pending" :key="c.id" class="card row wrap">
      <div class="grow"><b>{{ c.title }}</b><div class="small muted">Lớp {{ c.grade }} · {{ c.teacher?.full_name }} · {{ c.lesson_count }} bài · đề xuất {{ money(c.effective_price) }}</div></div>
      <NuxtLink :to="`/giao-vien/khoa-hoc/${c.id}`" class="btn sm white">Xem nội dung</NuxtLink>
      <button class="btn sm" @click="approve(c)">Duyệt & mở bán</button><button class="btn sm danger" @click="reject(c)">Từ chối</button>
    </div>
    <Empty v-if="loaded && !pending.length" title="Không có khoá học chờ duyệt" icon="check" />
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['admin'] })
const { api } = useApi()
const pending = ref<any[]>([]); const loaded = ref(false)
async function load() { const r = await api<any>('/admin/courses/pending'); pending.value = Array.isArray(r) ? r : r.items; loaded.value = true }
onMounted(load)
async function approve(c: any) { await api(`/admin/courses/${c.id}/approve`, { method: 'POST', body: {} }); useToast().ok('Đã mở bán'); load() }
async function reject(c: any) { const note = prompt('Lý do từ chối (giáo viên sẽ thấy):'); if (note === null) return; await api(`/admin/courses/${c.id}/reject`, { method: 'POST', body: { note } }); load() }
useHead({ title: 'Duyệt khoá học' })
</script>
