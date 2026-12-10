<template>
  <div class="stack">
    <div class="page-head"><div><h1>Sách & lời giải</h1><p>Quản lý mục lục sách và lời giải từng bài (hiển thị công khai, chuẩn SEO).</p></div><button class="btn" @click="bookOpen = true"><Ico name="plus" :size="16" /> Thêm sách</button></div>
    <div class="row wrap"><select v-model="bookPath" class="select" style="max-width: 420px"><option value="">— Chọn sách —</option><option v-for="b in books" :key="b.id" :value="b.path">Lớp {{ b.grade }} · {{ b.title }} ({{ b.series }})</option></select>
      <NuxtLink v-if="bookPath" :to="`/${bookPath}`" class="btn white sm">Xem trang công khai</NuxtLink></div>
    <div v-if="tree" class="grid g-side">
      <div class="card stack">
        <div v-for="n in flat" :key="n.id" class="node" :style="{ paddingLeft: n.depth * 18 + 'px' }">
          <span class="grow"><b v-if="n.kind !== 'exercise'">{{ n.title }}</b><span v-else>{{ n.title }}</span></span>
          <span v-if="n.has_solution" class="tag ok">{{ ACCESS[n.access] }}</span>
          <button class="btn sm soft" @click="pick(n)">{{ n.kind === 'exercise' ? 'Lời giải' : '+ Mục con' }}</button>
        </div>
        <button class="btn sm ghost" style="align-self: flex-start" @click="pick(null)">+ Chương mới</button>
      </div>
      <div class="card stack">
        <template v-if="mode === 'node'">
          <b>{{ parent ? `Thêm vào: ${parent.title}` : 'Thêm chương' }}</b>
          <div class="row wrap"><button v-for="k in kinds" :key="k[0]" class="chip" :class="{ on: node.kind === k[0] }" @click="node.kind = k[0]">{{ k[1] }}</button></div>
          <input v-model="node.title" class="input" placeholder="VD: Bài 1.3 trang 9" />
          <input v-model.number="node.page" type="number" class="input" placeholder="Trang (tuỳ chọn)" />
          <textarea v-if="node.kind === 'lesson'" v-model="node.summary" class="textarea" rows="3" placeholder="Tóm tắt lý thuyết (tuỳ chọn)" />
          <button class="btn" :disabled="!node.title" @click="addNode">Thêm</button>
        </template>
        <template v-else-if="mode === 'sol'">
          <b>Lời giải: {{ cur.title }}</b>
          <label class="field"><span>Đề bài</span><textarea v-model="sol.problem" class="textarea" rows="4" /></label>
          <label class="field"><span>Gợi ý (luôn miễn phí)</span><textarea v-model="sol.hint" class="textarea" rows="2" /></label>
          <label class="field"><span>Lời giải chi tiết</span><textarea v-model="sol.answer" class="textarea" rows="8" /></label>
          <MathText v-if="sol.answer" :text="sol.answer" class="card flat small" />
          <label class="field"><span>Ai được xem</span><select v-model="sol.access" class="select"><option value="free">Mọi người</option><option value="login">Thành viên (giới hạn lượt/ngày)</option><option value="pro">Pro</option></select></label>
          <button class="btn" :disabled="!sol.problem || !sol.answer" @click="saveSol">Lưu lời giải</button>
        </template>
        <Empty v-else title="Chọn một mục bên trái" icon="book" />
      </div>
    </div>
    <Modal :open="bookOpen" title="Thêm sách" @close="bookOpen = false">
      <form class="stack" @submit.prevent="addBook">
        <div class="grid g2"><label class="field"><span>Lớp</span><select v-model.number="b.grade" class="select"><option v-for="g in GRADES" :key="g" :value="g">{{ g }}</option></select></label>
          <label class="field"><span>Bộ sách</span><select v-model="b.series" class="select"><option>Kết nối tri thức</option><option>Chân trời sáng tạo</option><option>Cánh diều</option><option>Chuyên đề</option></select></label></div>
        <label class="field"><span>Tên sách</span><input v-model="b.title" class="input" placeholder="Toán 7 – Tập 1" required /></label>
        <label class="field"><span>Đường dẫn</span><input v-model="b.slug" class="input" placeholder="sgk-tap-1" pattern="[a-z0-9-]+" required /></label>
        <button class="btn">Thêm sách</button>
      </form>
    </Modal>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['teacher', 'admin'] })
const { api } = useApi()
const toast = useToast()
const books = ref<any[]>([]); const bookPath = ref(''); const tree = ref<any>(null); const mode = ref(''); const parent = ref<any>(null); const cur = ref<any>(null); const bookOpen = ref(false)
const kinds = [['chapter', 'Chương'], ['lesson', 'Bài'], ['section', 'Mục'], ['exercise', 'Bài tập']]
const node = reactive<any>({ kind: 'lesson', title: '', page: null, summary: '' })
const sol = reactive<any>({ problem: '', answer: '', hint: '', access: 'free' })
const b = reactive({ grade: 6, series: 'Kết nối tri thức', title: '', slug: 'sgk-tap-1' })
const loadBooks = async () => (books.value = await api('/books'))
onMounted(loadBooks)
async function loadTree() { if (!bookPath.value) return (tree.value = null); const [g, s, k] = bookPath.value.split('/'); tree.value = await api(`/books/${g.replace('lop-', '')}/${s}/${k}`) }
watch(bookPath, loadTree)
const flat = computed(() => { const out: any[] = []; const walk = (ns: any[], d: number) => ns.forEach((n) => { out.push({ ...n, depth: d }); walk(n.children || [], d + 1) }); walk(tree.value?.nodes || [], 0); return out })
async function pick(n: any) {
  if (n && n.kind === 'exercise') {
    cur.value = n; mode.value = 'sol'
    const [g, s, k] = bookPath.value.split('/')
    const page = await api<any>(`/solve/${g.replace('lop-', '')}/${s}/${k}/${n.path}`)
    Object.assign(sol, { problem: page.problem || '', answer: page.answer || '', hint: page.hint || '', access: n.access || 'free' })
  } else { parent.value = n; mode.value = 'node'; Object.assign(node, { kind: n ? (n.kind === 'chapter' ? 'lesson' : 'exercise') : 'chapter', title: '', page: null, summary: '' }) }
}
async function addNode() { try { await api(`/teacher/books/${tree.value.book.id}/nodes`, { method: 'POST', body: { ...node, parent_id: parent.value?.id || null } }); toast.ok('Đã thêm'); node.title = ''; loadTree() } catch (e: any) { toast.bad(e.message) } }
async function saveSol() { try { await api(`/teacher/nodes/${cur.value.id}/solution`, { method: 'PUT', body: sol }); toast.ok('Đã lưu lời giải'); loadTree() } catch (e: any) { toast.bad(e.message) } }
async function addBook() { try { const r = await api<any>('/teacher/books', { method: 'POST', body: b }); bookOpen.value = false; await loadBooks(); bookPath.value = r.path } catch (e: any) { toast.bad(e.message) } }
useHead({ title: 'Sách & lời giải' })
</script>
<style scoped>.node { display: flex; align-items: center; gap: 8px; padding: 6px 0; border-bottom: 1px dashed var(--line); }</style>
