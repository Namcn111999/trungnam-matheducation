<template>
  <div class="stack">
    <div class="page-head"><div><h1>Chấm bài</h1><p>Bài nộp từ lớp học và câu tự luận trong đề thi.</p></div></div>
    <div class="tabs"><button :class="{ on: tab === 's' }" @click="tab = 's'">Bài tập lớp ({{ subs.length }})</button><button :class="{ on: tab === 'e' }" @click="tab = 'e'">Tự luận trong đề ({{ essays.length }})</button></div>
    <div class="grade">
      <div class="stack list">
        <template v-if="tab === 's'">
          <button v-for="s in subs" :key="s.id" class="card item" :class="{ on: cur?.id === s.id && tab === 's' }" @click="pickSub(s)">
            <b>{{ s.student_name }}</b><span class="small muted">{{ s.assignment_title }} · {{ s.classroom }}</span><span class="tiny" :class="s.is_late ? 'late' : 'muted'">{{ ago(s.submitted_at) }}{{ s.is_late ? ' · nộp muộn' : '' }}</span></button>
          <Empty v-if="!subs.length" title="Đã chấm hết" icon="check" />
        </template>
        <template v-else>
          <button v-for="p in essays" :key="p.attempt.id" class="card item" :class="{ on: att?.id === p.attempt.id }" @click="pickEssay(p)">
            <b>{{ p.student_name }}</b><span class="small muted">{{ p.exam_title }}</span><span class="tiny muted">{{ p.pending_questions }} câu chờ chấm</span></button>
          <Empty v-if="!essays.length" title="Không có bài tự luận chờ chấm" icon="check" />
        </template>
      </div>
      <div class="card stack panel">
        <template v-if="tab === 's' && cur">
          <div class="row between"><div><h3 style="margin: 0">{{ cur.student_name }}</h3><span class="small muted">{{ cur.assignment_title }}</span></div><span class="tag gray">Thang {{ cur.max_score }}</span></div>
          <MathText v-if="cur.text" :text="cur.text" class="card flat" />
          <div class="row wrap"><MediaImg v-for="f in cur.file_ids || []" :id="f" :key="f" style="max-width: 100%" /></div>
          <div class="row wrap"><button v-for="s in quick(cur.max_score)" :key="s" type="button" class="chip" :class="{ on: score === s }" @click="score = s">{{ s }}</button></div>
          <div class="grid g2"><label class="field"><span>Điểm</span><input v-model.number="score" type="number" step="0.25" min="0" :max="cur.max_score" class="input" /></label></div>
          <label class="field"><span>Nhận xét</span><textarea v-model="feedback" class="textarea" placeholder="Bài làm tốt, cần trình bày rõ bước…" /></label>
          <div class="row wrap"><button class="btn" :disabled="score === null" @click="gradeSub(false)">Lưu điểm & chuyển bài tiếp</button><button class="btn white" @click="gradeSub(true)">Trả lại để làm lại</button></div>
        </template>
        <template v-else-if="tab === 'e' && att">
          <h3 style="margin: 0">{{ att.exam_title }}</h3>
          <div v-for="(it, i) in att.questions.filter((x: any) => x.question.type === 'essay')" :key="it.question.id" class="card flat stack">
            <b>Câu {{ i + 1 }} ({{ it.points }} điểm)</b><MathText :text="it.question.content" />
            <div class="card soft"><MathText :text="it.answer?.text_answer || '(không có phần viết)'" /><div class="row wrap"><MediaImg v-for="f in it.answer?.image_file_ids || []" :id="f" :key="f" /></div></div>
            <div v-if="it.explanation" class="small"><b>Đáp án tham khảo:</b><MathText :text="it.explanation" /></div>
            <div class="row"><input v-model.number="essayScores[it.question.id]" type="number" step="0.25" min="0" :max="it.points" class="input" style="width: 120px" placeholder="Điểm" /><input v-model="essayFb[it.question.id]" class="input grow" placeholder="Nhận xét" /></div>
          </div>
          <button class="btn" style="align-self: flex-start" @click="gradeEssay">Hoàn tất chấm</button>
        </template>
        <Empty v-else title="Chọn một bài ở bên trái để chấm" icon="edit" />
      </div>
    </div>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['teacher', 'assistant', 'admin'] })
const route = useRoute()
const { api } = useApi()
const toast = useToast()
const tab = ref('s'); const subs = ref<any[]>([]); const essays = ref<any[]>([]); const cur = ref<any>(null); const att = ref<any>(null)
const score = ref<number | null>(null); const feedback = ref(''); const essayScores = reactive<Record<number, number>>({}); const essayFb = reactive<Record<number, string>>({})
async function load() {
  if (route.query.assignment) {
    const all = await api<any[]>(`/teacher/assignments/${route.query.assignment}/submissions`)
    subs.value = all.filter((s) => s.status === 'submitted').map((s) => ({ ...s, assignment_title: 'Bài tập', classroom: '' }))
    const p = await api<any[]>('/teacher/submissions/pending'); const map = new Map(p.map((x) => [x.id, x]))
    subs.value = subs.value.map((s) => map.get(s.id) || s)
  } else subs.value = await api('/teacher/submissions/pending')
  essays.value = await api('/teacher/grading/pending')
  if (subs.value.length) pickSub(subs.value[0])
}
onMounted(load)
const quick = (max: number) => [max, max * 0.9, max * 0.8, max * 0.7, max * 0.5].map((x) => Math.round(x * 4) / 4)
function pickSub(s: any) { cur.value = s; score.value = null; feedback.value = '' }
async function pickEssay(p: any) { att.value = await api(`/teacher/attempts/${p.attempt.id}`) }
async function gradeSub(redo: boolean) {
  try {
    await api(`/teacher/submissions/${cur.value.id}/grade`, { method: 'POST', body: redo ? { return_for_redo: true, feedback: feedback.value } : { score: score.value, feedback: feedback.value } })
    toast.ok(redo ? 'Đã trả bài' : 'Đã chấm'); const idx = subs.value.findIndex((s) => s.id === cur.value.id); subs.value.splice(idx, 1)
    cur.value = subs.value[idx] || subs.value[0] || null; score.value = null; feedback.value = ''
  } catch (e: any) { toast.bad(e.message) }
}
async function gradeEssay() {
  const items = att.value.questions.filter((x: any) => x.question.type === 'essay').map((x: any) => ({ question_id: x.question.id, score: essayScores[x.question.id] ?? 0, feedback: essayFb[x.question.id] || null }))
  try { await api(`/teacher/attempts/${att.value.id}/grade`, { method: 'POST', body: { items } }); toast.ok('Đã chấm xong'); att.value = null; essays.value = await api('/teacher/grading/pending') } catch (e: any) { toast.bad(e.message) }
}
useHead({ title: 'Chấm bài' })
</script>
<style scoped>
.grade { display: grid; grid-template-columns: 320px minmax(0, 1fr); gap: 18px; align-items: start; }
.list { max-height: 75vh; overflow: auto; gap: 8px; }
.item { display: flex; flex-direction: column; text-align: left; cursor: pointer; padding: 14px; gap: 2px; box-shadow: none; }
.item.on { border-color: var(--role); background: var(--role-s); }
.late { color: var(--bad); font-weight: 700; }
.panel { min-height: 400px; }
@media (max-width: 1100px) { .grade { grid-template-columns: 1fr; } .list { max-height: 300px; } }
</style>
