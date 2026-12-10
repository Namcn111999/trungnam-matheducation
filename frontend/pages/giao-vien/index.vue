<template>
  <div class="stack">
    <div class="page-head"><div><h1>Chào {{ me?.full_name }}</h1><p>Hôm nay có {{ pendingCount }} bài cần chấm.</p></div>
      <div class="row wrap"><NuxtLink to="/giao-vien/de-thi?tao=1" class="btn"><Ico name="plus" :size="16" /> Tạo đề</NuxtLink><NuxtLink to="/giao-vien/giao-an" class="btn ghost">Soạn giáo án</NuxtLink></div></div>
    <div class="grid g4 m-2col">
      <NuxtLink to="/giao-vien/lop" class="card link stat"><b>{{ classes.length }}</b><span>Lớp đang dạy</span></NuxtLink>
      <NuxtLink to="/giao-vien/lop" class="card link stat"><b>{{ students }}</b><span>Học sinh</span></NuxtLink>
      <NuxtLink to="/giao-vien/cham-bai" class="card link stat"><b>{{ pendingCount }}</b><span>Bài chờ chấm</span></NuxtLink>
      <NuxtLink to="/giao-vien/khoa-hoc" class="card link stat"><b>{{ courses.length }}</b><span>Khoá học</span></NuxtLink>
    </div>
    <div class="grid g2">
      <div class="card"><div class="card-title">Chờ chấm <NuxtLink to="/giao-vien/cham-bai" class="small">Chấm ngay</NuxtLink></div>
        <div v-for="s in subs.slice(0, 6)" :key="'s' + s.id" class="row between line"><span><b>{{ s.student_name }}</b> · {{ s.assignment_title }}</span><span class="tiny muted">{{ ago(s.submitted_at) }}</span></div>
        <div v-for="p in essays.slice(0, 6)" :key="'e' + p.attempt.id" class="row between line"><span><b>{{ p.student_name }}</b> · {{ p.exam_title }} <span class="tag gray">tự luận</span></span><span class="tiny muted">{{ ago(p.attempt.submitted_at) }}</span></div>
        <p v-if="!pendingCount" class="small muted">Không có bài nào cần chấm 🎉</p></div>
      <div class="card"><div class="card-title">Lớp học <NuxtLink to="/giao-vien/lop" class="small">Quản lý</NuxtLink></div>
        <NuxtLink v-for="c in classes" :key="c.id" :to="`/giao-vien/lop/${c.id}`" class="row between line"><span><b>{{ c.name }}</b> <span class="muted small">· Lớp {{ c.grade }}</span></span><span class="small">{{ c.member_count }} HS · mã <b>{{ c.join_code }}</b></span></NuxtLink>
        <p v-if="!classes.length" class="small muted">Chưa có lớp. <NuxtLink to="/giao-vien/lop">Tạo lớp đầu tiên</NuxtLink></p></div>
    </div>
    <div class="grid g4">
      <NuxtLink v-for="t in tools" :key="t.to" :to="t.to" class="card link"><span class="icbox"><Ico :name="t.i" /></span><h4 class="mt">{{ t.t }}</h4><p class="small muted" style="margin: 0">{{ t.d }}</p></NuxtLink>
    </div>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['teacher', 'assistant', 'admin'] })
const { api } = useApi()
const { user: me } = useAuth()
const classes = ref<any[]>([]); const subs = ref<any[]>([]); const essays = ref<any[]>([]); const courses = ref<any[]>([])
const students = computed(() => classes.value.reduce((s, c) => s + c.member_count, 0))
const pendingCount = computed(() => subs.value.length + essays.value.length)
onMounted(async () => {
  const [c, s, e, co] = await Promise.allSettled([api<any[]>('/teacher/classes'), api<any[]>('/teacher/submissions/pending'), api<any[]>('/teacher/grading/pending'), api<any[]>('/teacher/courses')])
  if (c.status === 'fulfilled') classes.value = c.value
  if (s.status === 'fulfilled') subs.value = s.value
  if (e.status === 'fulfilled') essays.value = Array.isArray(e.value) ? e.value : (e.value as any).items || []
  if (co.status === 'fulfilled') courses.value = Array.isArray(co.value) ? co.value : (co.value as any).items || []
})
const tools = [
  { to: '/giao-vien/de-thi?tao=1', i: 'spark', t: 'Nhập đề thông minh', d: 'Dán đề từ Word hoặc nhờ AI soạn, hệ thống tự tách câu.' },
  { to: '/giao-vien/giao-an', i: 'layers', t: 'Giáo án 5512', d: 'Soạn theo mẫu, xuất Word một chạm.' },
  { to: '/giao-vien/phong-thi', i: 'bolt', t: 'Phòng thi trực tiếp', d: 'Học sinh vào bằng mã PIN, bảng điểm realtime.' },
  { to: '/giao-vien/tai-lieu', i: 'upload', t: 'Tải tài liệu', d: 'Chia sẻ đề, chuyên đề cho học sinh.' },
]
useHead({ title: 'Giáo viên' })
</script>
<style scoped>.line { padding: 10px 0; border-top: 1px solid var(--line); color: var(--ink); }</style>
