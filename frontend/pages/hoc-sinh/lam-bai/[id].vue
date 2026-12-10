<template>
  <div v-if="a" class="take">
    <div class="stack">
      <div class="card head">
        <div class="grow"><span class="muted small">{{ doing ? 'Đang làm bài' : 'Kết quả' }}</span><h2 style="margin: 0">{{ a.exam_title }}</h2></div>
        <div v-if="doing && a.deadline_at" class="timer" :class="{ low: left < 120 }"><Ico name="clock" /> {{ fmt(left) }}</div>
        <div v-if="!doing" class="score"><b>{{ a.score_10 ?? '…' }}</b><span>{{ a.status === 'submitted' ? 'Chờ chấm tự luận' : 'điểm / 10' }}</span></div>
      </div>
      <div v-for="(item, i) in a.questions" :id="`q${i}`" :key="item.question.id" class="card q" :class="resultClass(item)">
        <div class="row between"><b>Câu {{ i + 1 }}</b><span class="tag gray">{{ item.points }} điểm</span></div>
        <MathText :text="item.question.content" class="qc" />
        <div v-if="['single_choice', 'multiple_choice'].includes(item.question.type)" class="stack opts">
          <label v-for="(c, ci) in item.question.choices" :key="c.id" class="opt" :class="choiceClass(item, c.id)">
            <input :type="item.question.type === 'single_choice' ? 'radio' : 'checkbox'" :name="`q${item.question.id}`" :checked="sel(item).includes(c.id)" :disabled="!doing" @change="toggle(item, c.id)" />
            <b>{{ 'ABCDEFGH'[ci] }}.</b><MathText :text="c.content" inline /></label>
        </div>
        <input v-else-if="item.question.type === 'numeric'" v-model="texts[item.question.id]" class="input" placeholder="Nhập đáp số" :disabled="!doing" @change="save(item)" />
        <template v-else>
          <textarea v-model="texts[item.question.id]" class="textarea" placeholder="Trình bày lời giải…" :disabled="!doing" @change="save(item)" />
          <label v-if="doing" class="btn white sm" style="align-self: flex-start"><Ico name="camera" :size="16" /> Chụp ảnh bài làm<input type="file" accept="image/*" hidden @change="(e) => upload(item, e)" /></label>
          <div class="row wrap"><MediaImg v-for="fid in images[item.question.id] || []" :id="fid" :key="fid" style="width: 140px" /></div>
        </template>
        <div v-if="!doing && (item.explanation || item.numeric_answer || item.answer?.feedback)" class="card flat sol">
          <div v-if="item.numeric_answer"><b>Đáp số:</b> {{ item.numeric_answer }}</div>
          <div v-if="item.answer?.feedback"><b>Nhận xét của thầy cô:</b> {{ item.answer.feedback }}</div>
          <div v-if="item.explanation"><b>Lời giải:</b><MathText :text="item.explanation" /></div>
        </div>
      </div>
      <button v-if="doing" class="btn lg" @click="submit">Nộp bài</button>
      <div v-else class="row wrap"><NuxtLink to="/hoc-sinh/de-thi" class="btn">Làm đề khác</NuxtLink><button v-if="assignment" class="btn cta" @click="toAssignment">Nộp vào bài tập</button></div>
    </div>
    <aside class="card nav m-hide">
      <b>Câu hỏi</b>
      <div class="dots"><a v-for="(item, i) in a.questions" :key="i" :href="`#q${i}`" :class="dotClass(item)">{{ i + 1 }}</a></div>
      <span class="small muted">{{ answeredCount }}/{{ a.questions.length }} câu đã làm</span>
    </aside>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: [] })
const route = useRoute()
const { api, base, access } = useApi()
const toast = useToast()
const a = ref<any>(null); const choices = reactive<Record<number, number[]>>({}); const texts = reactive<Record<number, string>>({}); const images = reactive<Record<number, number[]>>({})
const left = ref(0); let tick: any
const doing = computed(() => a.value?.status === 'in_progress')
const assignment = computed(() => route.query.assignment)
async function load() {
  a.value = await api(`/attempts/${route.params.id}`)
  for (const it of a.value.questions) {
    const id = it.question.id
    choices[id] = it.answer?.selected_choice_ids || []; texts[id] = it.answer?.text_answer || ''; images[id] = it.answer?.image_file_ids || []
  }
  clearInterval(tick)
  if (doing.value && a.value.deadline_at) {
    const upd = () => { left.value = Math.max(0, Math.floor((new Date(a.value.deadline_at).getTime() - Date.now()) / 1000)); if (left.value === 0) submit(true) }
    upd(); tick = setInterval(upd, 1000)
  }
}
onMounted(load)
onBeforeUnmount(() => clearInterval(tick))
const sel = (it: any) => choices[it.question.id] || []
function toggle(it: any, cid: number) {
  const id = it.question.id
  choices[id] = it.question.type === 'single_choice' ? [cid] : sel(it).includes(cid) ? sel(it).filter((x) => x !== cid) : [...sel(it), cid]
  save(it)
}
async function save(it: any) {
  const id = it.question.id
  try { await api(`/attempts/${route.params.id}/answers`, { method: 'PUT', body: { answers: [{ question_id: id, selected_choice_ids: choices[id], text_answer: texts[id] || null, image_file_ids: images[id] }] } }) } catch (e: any) { toast.bad(e.message) }
}
async function upload(it: any, e: any) {
  const file = e.target.files?.[0]; if (!file) return
  const fd = new FormData(); fd.append('file', file)
  try { const m = await $fetch<any>(base + '/media/upload', { method: 'POST', body: fd, headers: { Authorization: `Bearer ${access.value}` } }); images[it.question.id] = [...(images[it.question.id] || []), m.id]; save(it) } catch { toast.bad('Không tải được ảnh') }
}
let submitting = false
async function submit(auto = false) {
  if (submitting) return
  if (!auto && answeredCount.value < a.value.questions.length && !confirm('Còn câu chưa làm. Vẫn nộp bài?')) return
  submitting = true
  try { await api(`/attempts/${route.params.id}/submit`, { method: 'POST' }); toast.ok('Đã nộp bài'); await load(); window.scrollTo({ top: 0, behavior: 'smooth' }) } catch (e: any) { toast.bad(e.message) }
  submitting = false
}
async function toAssignment() { try { await api(`/assignments/${assignment.value}/submit`, { method: 'POST', body: { attempt_id: Number(route.params.id) } }); toast.ok('Đã nộp bài tập'); navigateTo(`/hoc-sinh/bai-tap/${assignment.value}`) } catch (e: any) { toast.bad(e.message) } }
const answeredCount = computed(() => a.value?.questions.filter((it: any) => sel(it).length || texts[it.question.id] || images[it.question.id]?.length).length || 0)
const isRight = (it: any) => it.answer?.is_correct
function resultClass(it: any) { if (doing.value || it.answer?.is_correct == null) return ''; return it.answer.is_correct ? 'right' : 'wrong' }
function choiceClass(it: any, cid: number) { if (doing.value || !it.correct_choice_ids) return {}; return { right: it.correct_choice_ids.includes(cid), wrong: sel(it).includes(cid) && !it.correct_choice_ids.includes(cid) } }
function dotClass(it: any) { if (!doing.value && it.answer?.is_correct != null) return isRight(it) ? 'ok' : 'bad'; return sel(it).length || texts[it.question.id] ? 'done' : '' }
const fmt = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
useHead({ title: 'Làm bài' })
</script>
<style scoped>
.take { display: grid; grid-template-columns: minmax(0, 1fr) 240px; gap: 20px; align-items: start; }
.head { display: flex; align-items: center; gap: 16px; position: sticky; top: 76px; z-index: 5; }
.timer { display: flex; gap: 6px; align-items: center; font-size: 22px; font-weight: 900; color: var(--role-t); } .timer.low { color: var(--bad); }
.score { text-align: center; } .score b { font-size: 34px; font-weight: 900; color: var(--role-t); display: block; line-height: 1; } .score span { font-size: 12px; color: var(--muted); }
.q.right { border-left: 5px solid var(--ok); } .q.wrong { border-left: 5px solid var(--bad); }
.qc { font-size: 17px; margin: 8px 0 12px; }
.opts { gap: 8px; }
.opt { display: flex; gap: 10px; align-items: center; padding: 11px 14px; border-radius: 14px; border: 1.5px solid var(--line); cursor: pointer; }
.opt:hover { border-color: var(--role); } .opt input { accent-color: var(--role-b); width: 18px; height: 18px; }
.opt.right { border-color: var(--ok); background: var(--ok-s); } .opt.wrong { border-color: var(--bad); background: var(--bad-s); }
.sol { background: #FFFAF2; margin-top: 12px; display: flex; flex-direction: column; gap: 6px; }
.nav { position: sticky; top: 160px; display: flex; flex-direction: column; gap: 12px; }
.dots { display: grid; grid-template-columns: repeat(5, 1fr); gap: 6px; }
.dots a { aspect-ratio: 1; border-radius: 10px; border: 1.5px solid var(--line); display: flex; align-items: center; justify-content: center; font-weight: 800; color: var(--ink); font-size: 14px; }
.dots a.done { background: var(--role-s); border-color: var(--role); } .dots a.ok { background: var(--ok-s); border-color: var(--ok); } .dots a.bad { background: var(--bad-s); border-color: var(--bad); }
@media (max-width: 1100px) { .take { grid-template-columns: 1fr; } .head { top: 64px; } }
</style>
