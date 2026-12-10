<template>
  <div class="stack role-arena">
    <div class="page-head"><div><h1>Phòng thi trực tiếp</h1><p>Chiếu mã PIN lên bảng, học sinh vào bằng điện thoại, bảng điểm cập nhật từng giây.</p></div></div>
    <div v-if="!live" class="grid g-side">
      <form class="card stack" @submit.prevent="create">
        <label class="field"><span>Tên phòng</span><input v-model="f.title" class="input" required placeholder="Thi nhanh 9A1 – Hệ phương trình" /></label>
        <div class="row wrap"><button type="button" class="chip" :class="{ on: src === 'bank' }" @click="src = 'bank'">Lấy ngẫu nhiên từ ngân hàng</button><button type="button" class="chip" :class="{ on: src === 'exam' }" @click="src = 'exam'">Dùng đề có sẵn</button></div>
        <div v-if="src === 'bank'" class="grid g2"><label class="field"><span>Lớp</span><select v-model.number="f.grade" class="select"><option v-for="g in GRADES" :key="g" :value="g">{{ g }}</option></select></label>
          <label class="field"><span>Số câu</span><input v-model.number="f.count" type="number" min="1" max="40" class="input" /></label></div>
        <label v-else class="field"><span>Đề</span><select v-model.number="f.exam_id" class="select"><option v-for="e in exams" :key="e.id" :value="e.id">{{ e.title }}</option></select></label>
        <label class="field"><span>Giây mỗi câu</span><input v-model.number="f.seconds_per_question" type="number" min="5" max="120" class="input" /></label>
        <button class="btn cta lg">Mở phòng</button>
      </form>
      <div class="card"><b>Phòng gần đây</b><div v-for="r in rooms" :key="r.id" class="row between line"><span>{{ r.title }} <span class="tag gray">{{ r.status }}</span></span><span class="small">PIN {{ r.pin }} · {{ r.questions }} câu</span></div></div>
    </div>
    <div v-else class="stack">
      <div class="card pinbox"><div><span class="muted">Vào <b>{{ host }}/phong/{{ live.pin }}</b> hoặc nhập PIN</span><div class="pin">{{ live.pin }}</div></div>
        <div class="stack" style="align-items: flex-end"><span class="tag">{{ players.length }} học sinh</span>
          <button v-if="state === 'waiting'" class="btn cta lg" :disabled="!players.length" @click="send('start')">Bắt đầu</button>
          <button v-else-if="state === 'question'" class="btn lg" @click="send('reveal')">Công bố đáp án ({{ answered }}/{{ players.length }})</button>
          <button v-else-if="state === 'reveal'" class="btn cta lg" @click="send('next')">Câu tiếp theo</button>
          <button class="btn white sm" @click="send('end')">Kết thúc</button></div></div>
      <div v-if="q && state !== 'waiting'" class="card"><span class="tag">Câu {{ q.index + 1 }}/{{ q.total }}</span><MathText :text="q.question.content" class="qtext" />
        <div class="grid g2"><div v-for="(c, i) in q.question.choices" :key="c.id" class="opt" :class="{ right: reveal?.correct?.choice_id === c.id }"><b>{{ 'ABCD'[i] }}</b> <MathText :text="c.content" inline /></div></div>
        <p v-if="reveal" class="small mt">{{ reveal.stats.correct }}/{{ reveal.stats.answered }} bạn trả lời đúng</p></div>
      <div v-if="state === 'waiting'" class="card"><b>Đã vào phòng</b><div class="row wrap mt"><span v-for="p in players" :key="p" class="tag gray">{{ p }}</span></div></div>
      <div v-if="board.length" class="card"><b>{{ state === 'finished' ? '🏆 Kết quả chung cuộc' : 'Bảng điểm' }}</b>
        <div v-for="r in board" :key="r.user_id" class="row between line"><span><b>#{{ r.rank }}</b> {{ r.name }}</span><b>{{ r.score }}</b></div></div>
    </div>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['teacher', 'admin'] })
const { api, wsBase, access } = useApi()
const toast = useToast()
const host = typeof window !== 'undefined' ? window.location.host : ''
const src = ref('bank'); const exams = ref<any[]>([]); const rooms = ref<any[]>([]); const live = ref<any>(null)
const f = reactive<any>({ title: '', grade: 9, count: 10, exam_id: null, seconds_per_question: 20 })
const state = ref('waiting'); const players = ref<string[]>([]); const q = ref<any>(null); const reveal = ref<any>(null); const board = ref<any[]>([]); const answered = ref(0)
let ws: WebSocket
onMounted(async () => { rooms.value = await api('/teacher/live-rooms'); exams.value = (await api<any>('/teacher/exams', { query: { size: 100 } })).items })
async function create() {
  try { live.value = await api('/teacher/live-rooms', { method: 'POST', body: src.value === 'bank' ? { ...f, exam_id: null } : { ...f, grade: null } }) } catch (e: any) { return toast.bad(e.message) }
  ws = new WebSocket(`${wsBase}/ws/live/${live.value.pin}?token=${access.value}`)
  ws.onmessage = (e) => {
    const m = JSON.parse(e.data)
    if (m.type === 'host') players.value = m.players
    else if (m.type === 'lobby') players.value = m.players
    else if (m.type === 'question') { q.value = m; reveal.value = null; answered.value = 0; state.value = 'question' }
    else if (m.type === 'progress') answered.value = m.answered
    else if (m.type === 'reveal') { reveal.value = m; board.value = m.board; state.value = 'reveal' }
    else if (m.type === 'finished') { board.value = m.board; state.value = 'finished' }
  }
}
const send = (type: string) => ws?.send(JSON.stringify({ type }))
onBeforeUnmount(() => ws?.close())
useHead({ title: 'Phòng thi trực tiếp' })
</script>
<style scoped>
.pinbox { display: flex; justify-content: space-between; align-items: center; gap: 20px; flex-wrap: wrap; background: linear-gradient(120deg, #FFF4D6, #fff); }
.pin { font-size: 64px; font-weight: 900; letter-spacing: .12em; color: var(--cta-t); line-height: 1.1; }
.qtext { font-size: 22px; font-weight: 700; margin: 10px 0; }
.opt { padding: 14px; border-radius: 14px; border: 2px solid var(--line); } .opt.right { border-color: var(--ok); background: var(--ok-s); }
.line { padding: 8px 0; border-top: 1px solid var(--line); }
</style>
