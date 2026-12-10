<template>
  <div class="stack">
    <div class="page-head"><div><h1>Luyện đề</h1><p>Đề của thầy cô, đề công khai và luyện nhanh ngẫu nhiên.</p></div></div>
    <div class="card soft quick">
      <div class="grow"><b style="font-size: 18px">Luyện nhanh</b><p class="small muted" style="margin: 0">Tạo đề ngẫu nhiên từ ngân hàng câu hỏi, chấm ngay khi nộp.</p></div>
      <select v-model.number="qp.grade" class="select" style="width: 120px"><option v-for="g in GRADES" :key="g" :value="g">Lớp {{ g }}</option></select>
      <select v-model="qp.difficulty" class="select" style="width: 160px"><option value="">Mọi mức độ</option><option v-for="(v, k) in LEVEL" :key="k" :value="k">{{ v }}</option></select>
      <select v-model.number="qp.count" class="select" style="width: 110px"><option :value="5">5 câu</option><option :value="10">10 câu</option><option :value="20">20 câu</option></select>
      <button class="btn" :disabled="busy" @click="quick">Bắt đầu</button>
    </div>
    <div class="tabs"><button :class="{ on: tab === 'list' }" @click="tab = 'list'">Đề thi</button><button :class="{ on: tab === 'history' }" @click="tab = 'history'">Lịch sử làm bài</button></div>
    <template v-if="tab === 'list'">
      <div class="row wrap"><button class="chip" :class="{ on: !grade }" @click="grade = 0">Tất cả</button><button v-for="g in GRADES" :key="g" class="chip" :class="{ on: grade === g }" @click="grade = g">Lớp {{ g }}</button></div>
      <div class="grid g3">
        <div v-for="e in exams" :key="e.id" class="card stack" :class="{ hl: e.id === focus }">
          <div class="row wrap"><span class="tag" :class="e.mode === 'exam' ? 'bad' : 'ok'">{{ e.mode === 'exam' ? 'Thi thử' : 'Luyện tập' }}</span><span v-if="e.grade" class="tag gray">Lớp {{ e.grade }}</span></div>
          <b>{{ e.title }}</b>
          <span class="small muted">{{ e.question_count }} câu{{ e.duration_minutes ? ` · ${e.duration_minutes} phút` : '' }}{{ e.best_score_10 != null ? ` · Cao nhất ${e.best_score_10}` : '' }}</span>
          <button class="btn sm" :disabled="!e.can_start" style="align-self: flex-start" @click="start(e.id)">{{ e.can_start ? (e.attempts_used ? 'Làm lại' : 'Làm bài') : e.reason }}</button>
        </div>
      </div>
      <Empty v-if="loaded && !exams.length" title="Chưa có đề phù hợp" text="Hãy thử luyện nhanh ở trên." icon="file" />
    </template>
    <div v-else class="table-wrap"><table class="table"><thead><tr><th>Đề</th><th>Ngày</th><th>Điểm</th><th /></tr></thead><tbody>
      <tr v-for="a in history" :key="a.id"><td>{{ a.exam_title || 'Đề #' + a.exam_id }}</td><td>{{ dateTimeVN(a.started_at) }}</td><td><b>{{ a.score_10 ?? (a.status === 'in_progress' ? 'Đang làm' : 'Chờ chấm') }}</b></td><td><NuxtLink :to="`/hoc-sinh/lam-bai/${a.id}`" class="btn sm soft">Xem</NuxtLink></td></tr>
    </tbody></table></div>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['student', 'teacher', 'admin', 'assistant'] })
const { api } = useApi()
const { user } = useAuth()
const route = useRoute()
const tab = ref('list'); const grade = ref(user.value?.grade || 0); const exams = ref<any[]>([]); const history = ref<any[]>([]); const loaded = ref(false); const busy = ref(false)
const focus = Number(route.query.exam || 0)
const qp = reactive({ grade: user.value?.grade || 9, difficulty: '', count: 10 })
async function load() { exams.value = (await api<any>('/exams', { query: { grade: grade.value || undefined, size: 60 } })).items; loaded.value = true }
watch(grade, load)
watch(tab, async (t) => { if (t === 'history') history.value = (await api<any>('/me/attempts', { query: { size: 50 } })).items })
onMounted(load)
async function start(id: number) { try { const a = await api<any>(`/exams/${id}/start`, { method: 'POST' }); navigateTo(`/hoc-sinh/lam-bai/${a.id}`) } catch (e: any) { useToast().bad(e.message) } }
async function quick() {
  busy.value = true
  try { const a = await api<any>('/practice/quick', { method: 'POST', body: { grade: qp.grade, difficulty: qp.difficulty || null, count: qp.count } }); navigateTo(`/hoc-sinh/lam-bai/${a.id}`) } catch (e: any) { useToast().bad(e.message) }
  busy.value = false
}
useHead({ title: 'Luyện đề' })
</script>
<style scoped>.quick { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; } .hl { border: 2px solid var(--role); }</style>
