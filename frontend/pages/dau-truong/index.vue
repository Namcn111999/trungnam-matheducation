<template>
  <div class="container section role-arena">
    <div class="page-head"><div><span class="tag">Thời gian thực</span><h1 class="mt">Đấu trường Toán</h1><p>Thi đấu 1-1 với bạn cùng lớp. Thắng để leo hạng!</p></div>
      <div v-if="me" class="row"><span class="tag">{{ me.online }} người đang online</span></div></div>
    <div class="grid g-side">
      <div class="stack">
        <ClientOnly>
          <ArenaDuel v-if="user" @done="loadMe" />
          <div v-else class="card center stack"><h3>Đăng nhập để vào đấu</h3><NuxtLink to="/dang-nhap?next=/dau-truong" class="btn cta" style="align-self: center">Đăng nhập</NuxtLink></div>
        </ClientOnly>
        <div v-if="me?.recent?.length" class="card"><h3>Trận gần đây</h3>
          <div v-for="m in me.recent" :key="m.id" class="row between rr"><span><span class="tag" :class="m.result === 'win' ? 'ok' : m.result === 'loss' ? 'bad' : 'gray'">{{ m.result === 'win' ? 'Thắng' : m.result === 'loss' ? 'Thua' : 'Hoà' }}</span> vs {{ m.opponent }}</span>
            <span class="small">{{ m.my_score }} – {{ m.opp_score }} · <b :class="m.rating_change >= 0 ? 'up' : 'down'">{{ m.rating_change >= 0 ? '+' : '' }}{{ m.rating_change }}</b></span></div></div>
      </div>
      <aside class="stack">
        <div v-if="me" class="card tier">
          <div class="medal">{{ me.tier }}</div>
          <div class="grid g2 mt"><div class="stat"><b>{{ me.rating }}</b><span>Điểm Elo</span></div><div class="stat"><b>#{{ me.rank }}</b><span>Toàn quốc</span></div>
            <div class="stat"><b>{{ me.wins }}</b><span>Thắng</span></div><div class="stat"><b>{{ me.streak }}</b><span>Chuỗi thắng</span></div></div>
          <p v-if="me.next_tier" class="small muted mt">Còn {{ me.next_tier.at - me.rating }} điểm để lên {{ me.next_tier.name }}</p>
        </div>
        <div id="bxh" class="card">
          <div class="card-title">Bảng xếp hạng <select v-model.number="lbGrade" class="select" style="width: auto; padding: 6px 10px"><option :value="0">Tất cả</option><option v-for="g in GRADES" :key="g" :value="g">Lớp {{ g }}</option></select></div>
          <div v-for="r in board || []" :key="r.user_id" class="row lb" :class="{ meRow: r.user_id === user?.id }">
            <b class="rk">{{ r.rank <= 3 ? ['🥇', '🥈', '🥉'][r.rank - 1] : r.rank }}</b><div class="grow"><b class="ellipsis" style="display: block">{{ r.name }}</b><span class="tiny muted">{{ r.tier }}{{ r.grade ? ' · lớp ' + r.grade : '' }}</span></div><b>{{ r.rating }}</b></div>
          <Empty v-if="board && !board.length" title="Chưa có ai thi đấu" icon="trophy" />
        </div>
      </aside>
    </div>
  </div>
</template>
<script setup lang="ts">
const { api } = useApi()
const { user } = useAuth()
const me = ref<any>(null)
const lbGrade = ref(0)
const { data: board, refresh } = await useAsyncData('lb', () => api<any[]>('/arena/leaderboard', { query: { grade: lbGrade.value || undefined, limit: 20 } }), { watch: [lbGrade] })
async function loadMe() { if (user.value) me.value = await api('/arena/me'); refresh() }
onMounted(loadMe)
useSeoMeta({ title: 'Đấu trường Toán – thi đấu 1-1 thời gian thực', description: 'Thi đấu Toán 1-1 thời gian thực với học sinh cả nước, leo hạng Đồng – Bạc – Vàng – Kim cương – Cao thủ.' })
</script>
<style scoped>
.tier { background: linear-gradient(160deg, #FFF4D6, #fff); }
.medal { font-size: 26px; font-weight: 900; color: var(--cta-t); text-align: center; padding: 14px; border-radius: 18px; background: #FFE8A8; }
.lb { padding: 8px 6px; border-radius: 10px; } .meRow { background: var(--cta-s); }
.rk { width: 30px; text-align: center; } .rr { padding: 8px 0; border-top: 1px solid var(--line); }
.up { color: var(--ok); } .down { color: var(--bad); }
</style>
