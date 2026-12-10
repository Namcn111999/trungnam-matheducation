<template>
  <div class="stack">
    <div class="hello card soft">
      <div class="grow"><h1 style="margin: 0">Chào {{ firstName }}! 👋</h1><p class="muted" style="margin: 4px 0 0">Hôm nay mình học gì nào? Bạn có {{ todo.length }} bài tập cần làm.</p></div>
      <NuxtLink to="/hoc-sinh/de-thi" class="btn">Luyện nhanh 10 câu</NuxtLink>
    </div>
    <div class="grid g4 m-2col">
      <div class="card stat"><b>{{ report?.average_score_10 ?? '–' }}</b><span>Điểm TB đề thi</span></div>
      <div class="card stat"><b>{{ report?.total_attempts ?? 0 }}</b><span>Lượt làm đề</span></div>
      <div class="card stat"><b>{{ report?.lessons_completed_last_7_days ?? 0 }}</b><span>Bài học 7 ngày qua</span></div>
      <NuxtLink to="/dau-truong" class="card link stat role-arena" style="background: var(--cta-s)"><b>{{ arena?.rating ?? 1000 }}</b><span>{{ arena?.tier || 'Đồng' }} · Đấu trường</span></NuxtLink>
    </div>
    <div class="grid g-side">
      <div class="stack">
        <div class="card"><div class="card-title">Bài tập được giao <NuxtLink to="/hoc-sinh/bai-tap" class="small">Tất cả</NuxtLink></div>
          <NuxtLink v-for="a in todo.slice(0, 5)" :key="a.id" :to="`/hoc-sinh/bai-tap/${a.id}`" class="row item">
            <span class="icbox"><Ico :name="a.kind === 'exam' ? 'file' : a.kind === 'upload' ? 'camera' : 'edit'" /></span>
            <div class="grow"><b>{{ a.title }}</b><div class="small muted">{{ a.classroom_name }}{{ a.due_at ? ' · hạn ' + dateTimeVN(a.due_at) : '' }}</div></div>
            <span class="tag" :class="a.my_status === 'late' ? 'bad' : 'warn'">{{ a.my_status === 'late' ? 'Quá hạn' : 'Cần làm' }}</span></NuxtLink>
          <Empty v-if="!todo.length" title="Không có bài tập nào" text="Vào lớp bằng mã của thầy cô để nhận bài." icon="check"><button class="btn soft sm" @click="join = true">Nhập mã lớp</button></Empty>
        </div>
        <div class="card"><div class="card-title">Tiếp tục học <NuxtLink to="/hoc-sinh/khoa-hoc" class="small">Khoá học của tôi</NuxtLink></div>
          <NuxtLink v-for="c in courses.slice(0, 4)" :key="c.course.id" :to="c.last_lesson_id ? `/hoc-sinh/hoc/${c.last_lesson_id}` : `/khoa-hoc/${c.course.slug}`" class="row item">
            <span class="icbox"><Ico name="play" /></span><div class="grow"><b>{{ c.course.title }}</b><div class="progress mt"><i :style="{ width: c.progress_percent + '%' }" /></div></div><b class="small">{{ Math.round(c.progress_percent) }}%</b></NuxtLink>
          <Empty v-if="!courses.length" title="Chưa có khoá học" icon="play"><NuxtLink to="/khoa-hoc" class="btn soft sm">Khám phá khoá học</NuxtLink></Empty>
        </div>
      </div>
      <aside class="stack">
        <div class="card"><div class="card-title">Kết quả gần đây</div>
          <NuxtLink v-for="r in report?.recent_results || []" :key="r.attempt_id" :to="`/hoc-sinh/lam-bai/${r.attempt_id}`" class="row between item"><span class="ellipsis grow">{{ r.exam_title }}</span><b :class="(r.score_10 ?? 0) >= 5 ? 'up' : 'down'">{{ r.score_10 ?? 'Chờ chấm' }}</b></NuxtLink>
          <p v-if="!report?.recent_results?.length" class="small muted">Chưa làm đề nào.</p></div>
        <div class="card"><b>Lớp của tôi</b>
          <div v-for="c in classes" :key="c.id" class="row item"><span class="avatar">{{ c.name.slice(0, 2) }}</span><div><b>{{ c.name }}</b><div class="tiny muted">{{ c.teacher_name }}</div></div></div>
          <button class="btn soft sm mt" @click="join = true"><Ico name="plus" :size="16" /> Vào lớp mới</button></div>
        <div class="card"><b>Mã liên kết phụ huynh</b><p class="small muted">Đưa mã này cho bố mẹ để theo dõi việc học.</p><div class="code">{{ me?.parent_code || '—' }}</div></div>
      </aside>
    </div>
    <Modal :open="join" title="Vào lớp học" @close="join = false">
      <form class="stack" @submit.prevent="joinClass"><input v-model="code" class="input" placeholder="Mã lớp 6 ký tự" style="text-transform: uppercase; font-size: 20px; letter-spacing: .2em" required /><button class="btn">Vào lớp</button></form>
    </Modal>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['student'] })
const { api } = useApi()
const { user: me } = useAuth()
const report = ref<any>(null); const arena = ref<any>(null); const assignments = ref<any[]>([]); const courses = ref<any[]>([]); const classes = ref<any[]>([])
const firstName = computed(() => (me.value?.full_name || '').split(' ').slice(-1)[0])
const todo = computed(() => assignments.value.filter((a) => a.my_status === 'todo' || a.my_status === 'late' || a.my_status === 'returned'))
async function load() {
  const [r, a, ass, c, cl] = await Promise.allSettled([api('/reports/me'), api('/arena/me'), api<any[]>('/assignments'), api<any[]>('/me/courses'), api<any[]>('/classes')])
  if (r.status === 'fulfilled') report.value = r.value
  if (a.status === 'fulfilled') arena.value = a.value
  if (ass.status === 'fulfilled') assignments.value = ass.value
  if (c.status === 'fulfilled') courses.value = c.value
  if (cl.status === 'fulfilled') classes.value = cl.value
}
onMounted(load)
const join = ref(false); const code = ref('')
async function joinClass() { try { await api('/classes/join', { method: 'POST', body: { code: code.value } }); join.value = false; useToast().ok('Đã vào lớp'); load() } catch (e: any) { useToast().bad(e.message) } }
useHead({ title: 'Học sinh' })
</script>
<style scoped>
.hello { display: flex; gap: 16px; align-items: center; flex-wrap: wrap; }
@media (max-width: 700px) { .hello { flex-direction: column; align-items: flex-start; } .hello h1 { font-size: 26px; } }
.item { padding: 10px 6px; border-top: 1px solid var(--line); color: var(--ink); }
.item:first-of-type { border-top: 0; }
.code { font-size: 24px; font-weight: 900; letter-spacing: .15em; background: var(--role-s); color: var(--role-t); padding: 10px; border-radius: 14px; text-align: center; }
.up { color: var(--ok); } .down { color: var(--bad); }
</style>
