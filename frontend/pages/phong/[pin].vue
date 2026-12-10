<template>
  <div class="container section role-arena" style="max-width: 760px">
    <div class="card stack">
      <div class="row between"><b>{{ title || 'Phòng thi' }}</b><span class="tag">PIN {{ pin }}</span></div>
      <div v-if="state === 'lobby'" class="center stack"><h2>Bạn đã vào phòng!</h2><p class="muted">Chờ giáo viên bắt đầu… ({{ players.length }} người)</p>
        <div class="row wrap" style="justify-content: center"><span v-for="p in players" :key="p" class="tag gray">{{ p }}</span></div></div>
      <template v-if="state === 'question' && q">
        <div class="row between"><span class="tag">Câu {{ q.index + 1 }}/{{ q.total }}</span><b>{{ left }}s</b></div>
        <MathText :text="q.question.content" class="qtext" />
        <div v-if="q.question.choices.length" class="grid g2"><button v-for="(c, i) in q.question.choices" :key="c.id" class="opt" :class="{ picked: mine === c.id }" :disabled="mine !== null" @click="answer(c.id)"><b>{{ 'ABCD'[i] }}</b><MathText :text="c.content" inline /></button></div>
        <form v-else class="row" @submit.prevent="answer(num)"><input v-model="num" class="input grow" :disabled="mine !== null" placeholder="Đáp số" /><button class="btn">Gửi</button></form>
        <p v-if="feedback" class="center bold" :class="feedback.correct ? 'up' : 'down'">{{ feedback.correct ? `Chính xác! +${feedback.points}` : 'Chưa đúng' }}</p>
      </template>
      <div v-if="state === 'reveal' || state === 'finished'" class="stack">
        <h3 class="center">{{ state === 'finished' ? 'Kết quả chung cuộc' : 'Bảng điểm' }}</h3>
        <div v-for="r in boardRows" :key="r.user_id" class="row between lb" :class="{ me: r.user_id === user?.id }"><span><b>#{{ r.rank }}</b> {{ r.name }}</span><b>{{ r.score }}</b></div>
      </div>
      <p v-if="error" class="error">{{ error }}</p>
    </div>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ roles: [] })
const route = useRoute()
const { wsBase, access, api } = useApi()
const { user } = useAuth()
const pin = route.params.pin as string
const state = ref('connecting'); const title = ref(''); const players = ref<string[]>([]); const q = ref<any>(null)
const mine = ref<any>(null); const num = ref(''); const feedback = ref<any>(null); const boardRows = ref<any[]>([]); const left = ref(0); const error = ref('')
let ws: WebSocket; let tick: any
onMounted(async () => {
  try { title.value = (await api<any>(`/live/${pin}`)).title } catch (e: any) { error.value = e.message; return }
  ws = new WebSocket(`${wsBase}/ws/live/${pin}?token=${access.value}`)
  ws.onmessage = (e) => {
    const m = JSON.parse(e.data)
    if (m.type === 'joined') state.value = 'lobby'
    else if (m.type === 'lobby') players.value = m.players
    else if (m.type === 'question') { q.value = m; mine.value = null; feedback.value = null; num.value = ''; left.value = m.seconds; state.value = 'question'; clearInterval(tick); tick = setInterval(() => left.value > 0 && left.value--, 1000) }
    else if (m.type === 'answered') feedback.value = m
    else if (m.type === 'reveal') { boardRows.value = m.board; state.value = 'reveal' }
    else if (m.type === 'finished') { boardRows.value = m.board; state.value = 'finished' }
    else if (m.type === 'error') error.value = m.message
  }
})
function answer(v: any) { mine.value = v; ws.send(JSON.stringify({ type: 'answer', index: q.value.index, answer: v })) }
onBeforeUnmount(() => { clearInterval(tick); ws?.close() })
useSeoMeta({ title: 'Phòng thi trực tiếp', robots: 'noindex' })
</script>
<style scoped>
.qtext { font-size: 20px; font-weight: 700; }
.opt { display: flex; align-items: center; gap: 12px; padding: 16px; border-radius: 16px; border: 2px solid var(--line); background: #fff; cursor: pointer; text-align: left; }
.opt b { width: 30px; height: 30px; border-radius: 10px; background: var(--cta-s); display: flex; align-items: center; justify-content: center; }
.opt.picked { border-color: var(--cta); background: var(--cta-s); }
.lb { padding: 10px; border-radius: 12px; } .lb.me { background: var(--cta-s); }
.up { color: var(--ok); } .down { color: var(--bad); }
</style>
