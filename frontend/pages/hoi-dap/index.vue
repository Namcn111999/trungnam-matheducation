<template>
  <div class="container section">
    <div class="page-head"><div><h1>Hỏi đáp Toán</h1><p>Đặt câu hỏi — thầy cô và các bạn sẽ giúp bạn hiểu bài.</p></div>
      <button class="btn brand" @click="openAsk">Đặt câu hỏi</button></div>
    <div class="row wrap mb">
      <button class="chip" :class="{ on: !status }" @click="status = ''">Tất cả</button>
      <button class="chip" :class="{ on: status === 'open' }" @click="status = 'open'">Chưa có trả lời</button>
      <button class="chip" :class="{ on: status === 'answered' }" @click="status = 'answered'">Đã trả lời</button>
      <button v-if="user" class="chip" :class="{ on: mine }" @click="mine = !mine">Của tôi</button>
      <select v-model.number="grade" class="select" style="max-width: 140px"><option :value="0">Mọi lớp</option><option v-for="g in GRADES" :key="g" :value="g">Lớp {{ g }}</option></select>
    </div>
    <ClientOnly>
    <div v-if="!user" class="card center"><b>Đăng nhập để xem và đặt câu hỏi</b><p class="small muted">Hỏi đáp dành cho thành viên để giữ cộng đồng an toàn.</p><NuxtLink to="/dang-nhap?next=/hoi-dap" class="btn brand">Đăng nhập</NuxtLink></div>
    <template v-else>
      <NuxtLink v-for="t in list?.items || []" :key="t.id" :to="`/hoi-dap/${t.id}`" class="card link th">
        <span class="avatar">{{ initials(t.author.full_name) }}</span>
        <div class="grow"><b>{{ t.title }}</b><div class="small muted ellipsis">{{ t.content }}</div>
          <div class="row wrap tiny mt"><span>{{ t.author.full_name }}</span><span class="muted">{{ ago(t.created_at) }}</span><span v-if="t.grade" class="tag gray">Lớp {{ t.grade }}</span></div></div>
        <span class="tag" :class="t.status === 'answered' ? 'ok' : 'warn'">{{ t.reply_count }} trả lời</span>
      </NuxtLink>
      <Empty v-if="list && !list.items.length" title="Chưa có câu hỏi" icon="chat" />
      <Pager v-if="list" :page="page" :total="list.total" :size="20" @go="(p) => (page = p)" />
    </template>
    </ClientOnly>
    <Modal :open="ask" title="Đặt câu hỏi" @close="ask = false">
      <form class="stack" @submit.prevent="send">
        <label class="field"><span>Tiêu đề</span><input v-model="f.title" class="input" required minlength="5" placeholder="VD: Giải giúp em bài 2.4 trang 31" /></label>
        <label class="field"><span>Nội dung (gõ công thức trong $...$)</span><textarea v-model="f.content" class="textarea" required minlength="5" /></label>
        <MathText v-if="f.content" :text="f.content" class="card flat small" />
        <div class="grid g2">
          <label class="field"><span>Lớp</span><select v-model.number="f.grade" class="select"><option v-for="g in GRADES" :key="g" :value="g">Lớp {{ g }}</option></select></label>
          <label class="field"><span>Ảnh đề bài</span><input type="file" accept="image/*" class="input" @change="pick" /></label>
        </div>
        <button class="btn brand" :disabled="busy">Gửi câu hỏi</button>
      </form>
    </Modal>
  </div>
</template>
<script setup lang="ts">
const { api, base, access } = useApi()
const { user } = useAuth()
const route = useRoute()
const toast = useToast()
const status = ref(''); const grade = ref(0); const page = ref(1); const mine = ref(false)
const list = ref<any>(null)
async function load() { if (user.value) list.value = await api('/qa', { query: { status: status.value, grade: grade.value || undefined, page: page.value, mine: mine.value || undefined } }) }
watch([status, grade, page, mine], load)
onMounted(() => { load(); if (route.query.ask) openAsk() })
const ask = ref(false); const busy = ref(false)
const f = reactive({ title: '', content: '', grade: 9, image_ids: [] as number[] })
function openAsk() { if (!user.value) return navigateTo('/dang-nhap?next=/hoi-dap?ask=1'); f.grade = user.value.grade || 9; ask.value = true }
async function pick(e: any) {
  const file = e.target.files?.[0]; if (!file) return
  const fd = new FormData(); fd.append('file', file); fd.append('is_public', 'true')  // ảnh hỏi đáp công khai cho thành viên
  try { const m = await $fetch<any>(base + '/media/upload', { method: 'POST', body: fd, headers: { Authorization: `Bearer ${access.value}` } }); f.image_ids = [m.id]; toast.ok('Đã tải ảnh') } catch { toast.bad('Không tải được ảnh') }
}
async function send() {
  busy.value = true
  try { const t = await api<any>('/qa', { method: 'POST', body: f }); ask.value = false; navigateTo(`/hoi-dap/${t.id}`) } catch (e: any) { toast.bad(e.message) }
  busy.value = false
}
useSeoMeta({ title: 'Hỏi đáp Toán' })
</script>
<style scoped>.th { display: flex; gap: 14px; align-items: center; margin-bottom: 10px; padding: 16px 18px; }</style>
