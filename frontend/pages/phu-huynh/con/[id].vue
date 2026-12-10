<template>
  <div v-if="r" class="stack">
    <NuxtLink to="/phu-huynh" class="small bold"><Ico name="back" :size="14" /> Tổng quan</NuxtLink>
    <div class="page-head"><div><h1>Báo cáo học tập: {{ r.full_name }}</h1><p>{{ r.grade ? 'Lớp ' + r.grade : '' }}</p></div></div>
    <div class="grid g4 m-2col">
      <div class="card stat"><b>{{ r.average_score_10 ?? '–' }}</b><span>Điểm trung bình</span></div>
      <div class="card stat"><b>{{ r.total_attempts }}</b><span>Lượt làm đề</span></div>
      <div class="card stat"><b>{{ r.lessons_completed_last_7_days }}</b><span>Bài học 7 ngày</span></div>
      <div class="card stat"><b>{{ arena?.rating ?? '–' }}</b><span>Điểm đấu trường</span></div>
    </div>
    <div class="grid g2">
      <div class="card"><b>Tiến độ khoá học</b>
        <div v-for="c in r.courses" :key="c.course_id" class="line"><div class="row between"><span>{{ c.title }}</span><b>{{ Math.round(c.progress_percent) }}%</b></div><div class="progress mt"><i :style="{ width: c.progress_percent + '%' }" /></div></div>
        <p v-if="!r.courses.length" class="small muted">Chưa đăng ký khoá học.</p></div>
      <div class="card"><b>Kết quả đề gần đây</b>
        <div class="chart"><div v-for="x in [...r.recent_results].reverse()" :key="x.attempt_id" class="bar" :title="x.exam_title"><i :style="{ height: ((x.score_10 ?? 0) * 10) + '%' }" /><span>{{ x.score_10 ?? '…' }}</span></div></div>
        <div v-for="x in r.recent_results" :key="x.attempt_id" class="row between line small"><span class="ellipsis grow">{{ x.exam_title }}</span><span class="muted">{{ dateVN(x.submitted_at) }}</span><b>{{ x.score_10 ?? 'Chờ chấm' }}</b></div></div>
    </div>
    <div class="card"><b>Bài tập ở lớp</b>
      <div class="table-wrap mt"><table class="table"><thead><tr><th>Bài</th><th>Lớp</th><th>Hạn</th><th>Kết quả</th></tr></thead><tbody>
        <tr v-for="a in assignments" :key="a.id"><td>{{ a.title }}</td><td>{{ a.classroom_name }}</td><td>{{ dateTimeVN(a.due_at) || '—' }}</td><td><span class="tag" :class="a.my_status === 'graded' ? 'ok' : a.my_status === 'late' ? 'bad' : 'gray'">{{ a.my_score != null ? `${a.my_score}/${a.max_score}` : a.my_status }}</span></td></tr>
      </tbody></table></div></div>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['parent', 'admin'] })
const route = useRoute()
const { api } = useApi()
const r = ref<any>(null); const assignments = ref<any[]>([]); const arena = ref<any>(null)
onMounted(async () => {
  r.value = await api(`/reports/students/${route.params.id}`)
  assignments.value = await api('/assignments', { query: { student_id: route.params.id } })
})
useHead({ title: 'Báo cáo học tập' })
</script>
<style scoped>
.line { padding: 9px 0; border-top: 1px solid var(--line); }
.chart { display: flex; gap: 8px; align-items: flex-end; height: 140px; margin: 14px 0; }
.bar { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: flex-end; height: 100%; gap: 4px; font-size: 12px; font-weight: 800; }
.bar i { width: 100%; max-width: 36px; background: var(--role); border-radius: 8px 8px 0 0; min-height: 4px; }
</style>
