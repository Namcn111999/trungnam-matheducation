<template>
  <div class="stack">
    <div class="page-head"><div><h1>Đề thi & ngân hàng câu hỏi</h1></div><button class="btn" @click="tab = 'new'"><Ico name="plus" :size="16" /> Tạo đề</button></div>
    <div class="tabs"><button :class="{ on: tab === 'list' }" @click="tab = 'list'">Đề của tôi</button><button :class="{ on: tab === 'new' }" @click="tab = 'new'">Tạo đề từ văn bản / AI</button><button :class="{ on: tab === 'bank' }" @click="tab = 'bank'">Ngân hàng câu hỏi</button></div>
    <template v-if="tab === 'list'">
      <div class="table-wrap"><table class="table"><thead><tr><th>Đề</th><th>Lớp</th><th>Số câu</th><th>Chế độ</th><th>Trạng thái</th><th /></tr></thead><tbody>
        <tr v-for="e in exams" :key="e.id"><td><b>{{ e.title }}</b></td><td>{{ e.grade || '–' }}</td><td>{{ e.question_count }}</td><td>{{ e.mode === 'exam' ? 'Thi thử' : 'Luyện tập' }}{{ e.duration_minutes ? ` · ${e.duration_minutes}′` : '' }}</td>
          <td><span class="tag" :class="e.is_published ? 'ok' : 'gray'">{{ e.is_published ? (e.is_public ? 'Công khai' : 'Đã mở') : 'Nháp' }}</span></td>
          <td class="row"><button class="btn sm soft" @click="toggle(e)">{{ e.is_published ? 'Ẩn' : 'Mở đề' }}</button><button class="btn sm white" @click="togglePublic(e)">{{ e.is_public ? 'Bỏ công khai' : 'Công khai' }}</button><NuxtLink :to="`/hoc-sinh/de-thi?exam=${e.id}`" class="btn sm white">Làm thử</NuxtLink></td></tr>
      </tbody></table></div>
      <Empty v-if="!exams.length" title="Chưa có đề nào" icon="file" />
    </template>
    <div v-else-if="tab === 'new'" class="grid g-side">
      <div class="stack">
        <div class="card stack">
          <div class="grid g3"><label class="field"><span>Tên đề</span><input v-model="f.title" class="input" required placeholder="Kiểm tra 15′ – Hệ PT" /></label>
            <label class="field"><span>Lớp</span><select v-model.number="f.grade" class="select"><option v-for="g in GRADES" :key="g" :value="g">Lớp {{ g }}</option></select></label>
            <label class="field"><span>Chủ đề mặc định</span><input v-model="f.topic" class="input" /></label></div>
          <div class="row between"><b>Nội dung đề</b><button class="btn sm white" @click="showGuide = !showGuide">Định dạng mẫu</button></div>
          <pre v-if="showGuide" class="card flat guide">{{ guide }}</pre>
          <textarea v-model="f.text" class="textarea mono" rows="16" placeholder="Dán đề từ Word vào đây. Mỗi câu bắt đầu bằng 'Câu 1.' — đáp án đúng đánh dấu * hoặc dòng 'Đáp án: B'" @input="schedule" />
          <div class="grid g3"><label class="field"><span>Chế độ</span><select v-model="f.mode" class="select"><option value="practice">Luyện tập</option><option value="exam">Thi thử (tính giờ)</option></select></label>
            <label class="field"><span>Thời gian (phút)</span><input v-model.number="f.duration_minutes" type="number" min="1" class="input" /></label>
            <div class="stack" style="gap: 6px; justify-content: flex-end"><label class="check"><input v-model="f.publish" type="checkbox" /> Mở đề ngay</label><label class="check"><input v-model="f.is_public" type="checkbox" /> Công khai cho mọi HS</label></div></div>
          <button class="btn lg" :disabled="!preview?.count || !f.title" @click="save">Lưu đề ({{ preview?.count || 0 }} câu)</button>
        </div>
        <div v-if="preview" class="card stack">
          <div class="row between"><b>Xem trước: {{ preview.count }} câu</b><span v-if="preview.warnings.length" class="tag warn">{{ preview.warnings.length }} cảnh báo</span></div>
          <p v-for="w in preview.warnings" :key="w" class="small error" style="margin: 0">⚠ {{ w }}</p>
          <div v-for="(q, i) in preview.questions" :key="i" class="pq"><div class="row wrap"><b>Câu {{ i + 1 }}</b><span class="tag gray">{{ TYPE[q.type] }}</span><span class="tag">{{ LEVEL[q.difficulty] }}</span></div>
            <MathText :text="q.content" /><div v-for="(c, ci) in q.choices" :key="ci" class="small" :class="{ ok: c.is_correct }">{{ 'ABCDEFGH'[ci] }}. <MathText :text="c.content" inline /> <b v-if="c.is_correct">✓</b></div>
            <div v-if="q.numeric_answer" class="small ok">Đáp số: {{ q.numeric_answer }}</div></div>
        </div>
      </div>
      <AiPanel kind="exam" @text="(t) => { f.text = t; parse() }" />
    </div>
    <template v-else>
      <div class="row wrap"><select v-model.number="bank.grade" class="select" style="width: 130px"><option :value="0">Mọi lớp</option><option v-for="g in GRADES" :key="g" :value="g">Lớp {{ g }}</option></select>
        <input v-model="bank.q" class="input" style="max-width: 280px" placeholder="Tìm nội dung…" @keyup.enter="loadBank" /><span class="small muted">{{ bankData.total }} câu</span></div>
      <div v-for="q in bankData.items" :key="q.id" class="card"><div class="row wrap"><span class="tag gray">Lớp {{ q.grade }}</span><span class="tag">{{ q.topic }}</span><span class="tag brand">{{ LEVEL[q.difficulty] }}</span><span class="tag gray">{{ TYPE[q.type] }}</span></div><MathText :text="q.content" class="mt" /></div>
      <Pager :page="bank.page" :total="bankData.total" :size="20" @go="(p) => { bank.page = p; loadBank() }" />
    </template>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['teacher', 'admin'] })
const route = useRoute()
const { api } = useApi()
const toast = useToast()
const tab = ref(route.query.tao ? 'new' : 'list')
const TYPE: Record<string, string> = { single_choice: 'Trắc nghiệm', multiple_choice: 'Nhiều đáp án', numeric: 'Điền số', essay: 'Tự luận' }
const exams = ref<any[]>([]); const preview = ref<any>(null); const showGuide = ref(false); const guide = ref('')
const f = reactive<any>({ title: '', grade: 9, topic: 'Tổng hợp', text: '', mode: 'practice', duration_minutes: null, publish: true, is_public: false })
const bank = reactive({ grade: 0, q: '', page: 1 }); const bankData = ref<any>({ items: [], total: 0 })
const loadExams = async () => (exams.value = (await api<any>('/teacher/exams', { query: { size: 100 } })).items)
const loadBank = async () => (bankData.value = await api('/questions', { query: { grade: bank.grade || undefined, q: bank.q, page: bank.page } }))
onMounted(async () => { loadExams(); guide.value = (await api<any>('/teacher/formats')).exam })
watch(tab, (t) => { if (t === 'bank') loadBank() })
watch(() => bank.grade, () => { bank.page = 1; loadBank() })
let timer: any
function schedule() { clearTimeout(timer); timer = setTimeout(parse, 500) }
async function parse() { if (f.text.trim().length > 5) preview.value = await api('/teacher/exams/parse', { method: 'POST', body: { text: f.text, grade: f.grade, topic: f.topic } }) }
async function save() {
  try { const r = await api<any>('/teacher/exams/from-text', { method: 'POST', body: { ...f, duration_minutes: f.duration_minutes || null } }); toast.ok(`Đã tạo đề ${r.count} câu`); f.text = ''; preview.value = null; tab.value = 'list'; loadExams() } catch (e: any) { toast.bad(e.message) }
}
async function toggle(e: any) { await api(`/teacher/exams/${e.id}`, { method: 'PATCH', body: { is_published: !e.is_published } }); loadExams() }
async function togglePublic(e: any) { await api(`/teacher/exams/${e.id}`, { method: 'PATCH', body: { is_public: !e.is_public, is_published: true } }); loadExams() }
useHead({ title: 'Đề thi' })
</script>
<style scoped>.guide { white-space: pre-wrap; font-size: 13px; background: #FFFAF2; margin: 0; } .pq { padding: 10px 0; border-top: 1px solid var(--line); } .ok { color: var(--ok); }</style>
