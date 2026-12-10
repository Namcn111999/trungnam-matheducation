<template>
  <div class="duel card">
    <div v-if="state === 'idle'" class="stack center">
      <h3>Sẵn sàng thi đấu?</h3>
      <div class="row wrap" style="justify-content: center"><button v-for="g in GRADES" :key="g" class="chip" :class="{ on: grade === g }" @click="grade = g">Lớp {{ g }}</button></div>
      <button class="btn cta lg" style="align-self: center" @click="find"><Ico name="swords" /> Tìm đối thủ</button>
      <p class="tiny muted">5 câu · 20 giây/câu · trả lời đúng và nhanh để ghi nhiều điểm. Không có người chơi phù hợp sau 8 giây, bạn sẽ đấu với rô-bốt.</p>
    </div>
    <div v-else-if="state === 'searching'" class="stack center">
      <div class="radar"><Ico name="search" :size="34" /></div><h3>Đang tìm đối thủ lớp {{ grade }}…</h3>
      <button class="btn white" style="align-self: center" @click="cancel">Huỷ</button>
    </div>
    <template v-else>
      <div class="vs">
        <div v-for="(p, i) in players" :key="p.id" class="pl" :class="{ me: p.id === meId }">
          <span class="avatar">{{ p.bot ? '🤖' : initials(p.name) }}</span>
          <div><b>{{ p.id === meId ? 'Bạn' : p.name }}</b><div class="tiny muted">{{ p.tier }} · {{ p.rating }}</div></div>
          <b class="score">{{ scores[p.id] || 0 }}</b>
          <span v-if="i === 0" class="vs-x m-hide">VS</span>
        </div>
      </div>
      <div v-if="q && state === 'question'" class="stack">
        <div class="row between"><span class="tag">Câu {{ q.index + 1 }}/{{ total }}</span><span class="timer" :class="{ low: left <= 5 }">{{ left }}s</span></div>
        <div class="progress"><i :style="{ width: (left / seconds) * 100 + '%' }" /></div>
        <MathText :text="q.question.content" class="qtext" />
        <div v-if="q.question.choices.length" class="grid g2">
          <button v-for="(c, i) in q.question.choices" :key="c.id" class="opt" :class="optClass(c.id)" :disabled="answered" @click="answer(c.id)">
            <b>{{ 'ABCD'[i] }}</b><MathText :text="c.content" inline /></button>
        </div>
        <form v-else class="row" @submit.prevent="answer(num)"><input v-model="num" class="input grow" placeholder="Nhập đáp số" :disabled="answered" inputmode="decimal" /><button class="btn" :disabled="answered">Trả lời</button></form>
        <p v-if="answered && !reveal" class="small muted center">Đã trả lời — chờ đối thủ…</p>
        <div v-if="reveal?.explanation" class="card flat small"><b>Lời giải:</b> <MathText :text="reveal.explanation" /></div>
      </div>
      <div v-if="state === 'starting'" class="center"><h3>Trận đấu sắp bắt đầu!</h3></div>
      <div v-if="state === 'finished'" class="stack center">
        <h2>{{ result === 'win' ? '🎉 Chiến thắng!' : result === 'draw' ? 'Hoà!' : 'Thua rồi, thử lại nhé!' }}</h2>
        <p>Điểm xếp hạng: <b :class="delta >= 0 ? 'up' : 'down'">{{ delta >= 0 ? '+' : '' }}{{ delta }}</b> → {{ newRating }}</p>
        <div class="row" style="justify-content: center"><button class="btn cta" @click="again">Đấu tiếp</button></div>
      </div>
    </template>
    <p v-if="error" class="error center">{{ error }}</p>
  </div>
</template>
<script setup lang="ts">
const emit = defineEmits(['done'])
const { wsBase, access } = useApi()
const { user } = useAuth()
const meId = computed(() => user.value?.id)
const grade = ref(user.value?.grade || 9)
const state = ref<'idle' | 'searching' | 'starting' | 'question' | 'finished'>('idle')
const players = ref<any[]>([]); const scores = ref<Record<string, number>>({}); const total = ref(5); const seconds = ref(20)
const q = ref<any>(null); const left = ref(20); const answered = ref(false); const mine = ref<any>(null); const reveal = ref<any>(null)
const num = ref(''); const error = ref(''); const result = ref(''); const delta = ref(0); const newRating = ref(0)
let ws: WebSocket | null = null; let tick: any
function connect() {
  return new Promise<void>((resolve, reject) => {
    ws = new WebSocket(`${wsBase}/ws/arena?token=${access.value}`)
    ws.onopen = () => resolve()
    ws.onerror = () => { error.value = 'Không kết nối được đấu trường'; reject() }
    ws.onclose = () => { if (state.value !== 'finished' && state.value !== 'idle') { error.value = 'Mất kết nối'; state.value = 'idle' } }
    ws.onmessage = (e) => onMsg(JSON.parse(e.data))
  })
}
function onMsg(m: any) {
  if (m.type === 'searching') state.value = 'searching'
  else if (m.type === 'match_found') { players.value = m.players; total.value = m.total; seconds.value = m.seconds; scores.value = {}; state.value = 'starting' }
  else if (m.type === 'question') {
    q.value = m; answered.value = false; mine.value = null; reveal.value = null; num.value = ''; left.value = m.seconds; state.value = 'question'
    clearInterval(tick); tick = setInterval(() => { if (left.value > 0) left.value-- }, 1000)
  } else if (m.type === 'reveal') { reveal.value = m; scores.value = m.scores; clearInterval(tick) }
  else if (m.type === 'finished') {
    state.value = 'finished'; scores.value = m.scores
    const me = String(meId.value); delta.value = m.rating_change[me]; newRating.value = m.ratings[me]
    const vals = Object.entries(m.scores) as [string, number][]; const mineS = m.scores[me]; const other = vals.find(([k]) => k !== me)?.[1] ?? 0
    result.value = mineS > other ? 'win' : mineS === other ? 'draw' : 'loss'; emit('done')
  } else if (m.type === 'error') { error.value = m.message; state.value = 'idle' }
  else if (m.type === 'cancelled') state.value = 'idle'
}
async function find() { error.value = ''; if (!ws || ws.readyState !== 1) await connect(); ws!.send(JSON.stringify({ type: 'find', grade: grade.value })) }
function cancel() { ws?.send(JSON.stringify({ type: 'cancel' })) }
function answer(v: any) { if (answered.value) return; answered.value = true; mine.value = v; ws?.send(JSON.stringify({ type: 'answer', index: q.value.index, answer: v })) }
function optClass(id: number) {
  if (!reveal.value) return { picked: mine.value === id }
  return { right: reveal.value.correct.choice_id === id, wrong: mine.value === id && reveal.value.correct.choice_id !== id }
}
function again() { state.value = 'idle'; find() }
onBeforeUnmount(() => { clearInterval(tick); ws?.close() })
</script>
<style scoped>
.duel { min-height: 360px; display: flex; flex-direction: column; justify-content: center; gap: 18px; }
.radar { width: 90px; height: 90px; border-radius: 99px; background: var(--cta-s); color: var(--cta-t); display: flex; align-items: center; justify-content: center; margin: 0 auto; animation: p 1.4s ease-in-out infinite; }
@keyframes p { 50% { transform: scale(1.1); box-shadow: 0 0 0 16px rgba(255, 194, 61, .15); } }
.vs { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.pl { display: flex; align-items: center; gap: 10px; padding: 12px; border-radius: 16px; background: #FFF8F0; position: relative; }
.pl.me { background: var(--student-s); }
.score { margin-left: auto; font-size: 26px; font-weight: 900; }
.vs-x { position: absolute; right: -24px; font-weight: 900; color: var(--cta-t); z-index: 1; }
.timer { font-size: 22px; font-weight: 900; } .timer.low { color: var(--bad); }
.qtext { font-size: 19px; font-weight: 700; }
.opt { display: flex; align-items: center; gap: 12px; text-align: left; padding: 14px 16px; border-radius: 16px; border: 2px solid var(--line); background: #fff; cursor: pointer; font-size: 16px; }
.opt b { width: 30px; height: 30px; border-radius: 10px; background: #FFF4D6; display: flex; align-items: center; justify-content: center; flex: none; }
.opt:hover:not(:disabled) { border-color: var(--cta); }
.opt.picked { border-color: var(--cta); background: var(--cta-s); }
.opt.right { border-color: var(--ok); background: var(--ok-s); } .opt.wrong { border-color: var(--bad); background: var(--bad-s); }
.up { color: var(--ok); } .down { color: var(--bad); }
@media (max-width: 700px) { .vs { grid-template-columns: 1fr; } }
</style>
