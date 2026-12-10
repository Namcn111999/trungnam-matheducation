<template>
  <div v-if="c" class="stack">
    <NuxtLink to="/giao-vien/lop" class="small bold"><Ico name="back" :size="14" /> Lớp học</NuxtLink>
    <div class="page-head"><div><h1>{{ c.name }}</h1><p>Lớp {{ c.grade }} · {{ c.member_count }} học sinh · Mã vào lớp: <b class="code">{{ c.join_code }}</b></p></div>
      <div class="row"><button class="btn ghost" @click="copyCode">Sao chép mã</button><button class="btn" @click="open = true"><Ico name="plus" :size="16" /> Giao bài</button></div></div>
    <div class="tabs"><button :class="{ on: tab === 'a' }" @click="tab = 'a'">Bài tập ({{ assignments.length }})</button><button :class="{ on: tab === 'm' }" @click="tab = 'm'">Học sinh ({{ members.length }})</button></div>
    <template v-if="tab === 'a'">
      <div v-for="a in assignments" :key="a.id" class="card row wrap">
        <span class="icbox"><Ico :name="a.kind === 'exam' ? 'file' : a.kind === 'upload' ? 'camera' : 'edit'" /></span>
        <div class="grow"><b>{{ a.title }}</b><div class="small muted">{{ a.due_at ? 'Hạn ' + dateTimeVN(a.due_at) : 'Không hạn' }} · {{ a.max_score }} điểm</div></div>
        <div class="stat" style="text-align: right"><b style="font-size: 20px">{{ a.submitted_count }}/{{ a.member_count }}</b><span>đã nộp</span></div>
        <NuxtLink :to="`/giao-vien/cham-bai?assignment=${a.id}`" class="btn soft sm">Xem bài nộp</NuxtLink>
        <button class="icon-btn" aria-label="Xoá bài tập" @click="del(a.id)"><Ico name="trash" :size="17" /></button>
      </div>
      <Empty v-if="!assignments.length" title="Chưa giao bài tập" icon="edit" />
    </template>
    <div v-else class="table-wrap"><table class="table"><thead><tr><th>Học sinh</th><th>Email</th><th>Đã nộp</th><th>Điểm TB</th><th /></tr></thead><tbody>
      <tr v-for="m in members" :key="m.student_id"><td><b>{{ m.full_name }}</b></td><td class="muted">{{ m.email }}</td><td>{{ m.submitted }}</td><td><b>{{ m.avg_score ?? '–' }}</b></td><td><button class="btn sm white" @click="kick(m.student_id)">Xoá khỏi lớp</button></td></tr>
    </tbody></table></div>
    <Modal :open="open" title="Giao bài tập" :width="620" @close="open = false">
      <form class="stack" @submit.prevent="create">
        <label class="field"><span>Tiêu đề</span><input v-model="f.title" class="input" required /></label>
        <div class="row wrap"><button v-for="k in kinds" :key="k.v" type="button" class="chip" :class="{ on: f.kind === k.v }" @click="f.kind = k.v">{{ k.l }}</button></div>
        <label v-if="f.kind === 'exam'" class="field"><span>Chọn đề</span><select v-model.number="f.exam_id" class="select" required><option v-for="e in exams" :key="e.id" :value="e.id">{{ e.title }} ({{ e.question_count }} câu)</option></select>
          <span class="hint">Chưa có đề? <NuxtLink to="/giao-vien/de-thi?tao=1">Tạo đề từ văn bản</NuxtLink></span></label>
        <label class="field"><span>Hướng dẫn</span><textarea v-model="f.instructions" class="textarea" placeholder="VD: Làm bài 2.1 → 2.5 trang 31 SGK, chụp ảnh nộp." /></label>
        <div class="grid g2"><label class="field"><span>Hạn nộp</span><input v-model="f.due_at" type="datetime-local" class="input" /></label>
          <label class="field"><span>Thang điểm</span><input v-model.number="f.max_score" type="number" min="1" max="100" class="input" /></label></div>
        <label class="check"><input v-model="f.allow_late" type="checkbox" /> Cho phép nộp muộn</label>
        <button class="btn">Giao bài</button>
      </form>
    </Modal>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['teacher', 'admin'] })
const route = useRoute()
const { api } = useApi()
const toast = useToast()
const id = route.params.id
const c = ref<any>(null); const members = ref<any[]>([]); const assignments = ref<any[]>([]); const exams = ref<any[]>([]); const tab = ref('a'); const open = ref(false)
const kinds = [{ v: 'upload', l: 'Nộp ảnh/tệp' }, { v: 'exam', l: 'Làm đề trên hệ thống' }, { v: 'text', l: 'Trả lời ngắn' }]
const f = reactive<any>({ title: '', kind: 'upload', exam_id: null, instructions: '', due_at: '', max_score: 10, allow_late: true })
async function load() {
  c.value = (await api<any[]>('/teacher/classes')).find((x) => String(x.id) === String(id))
  members.value = await api(`/teacher/classes/${id}/members`); assignments.value = await api(`/teacher/classes/${id}/assignments`)
}
onMounted(async () => { await load(); exams.value = (await api<any>('/teacher/exams', { query: { size: 100 } })).items })
async function create() {
  try { await api(`/teacher/classes/${id}/assignments`, { method: 'POST', body: { ...f, due_at: f.due_at ? new Date(f.due_at).toISOString() : null, exam_id: f.kind === 'exam' ? f.exam_id : null } }); open.value = false; toast.ok('Đã giao bài cho cả lớp'); load() } catch (e: any) { toast.bad(e.message) }
}
async function del(aid: number) { if (confirm('Xoá bài tập này?')) { await api(`/teacher/assignments/${aid}`, { method: 'DELETE' }); load() } }
async function kick(sid: number) { if (confirm('Xoá học sinh khỏi lớp?')) { await api(`/teacher/classes/${id}/members/${sid}`, { method: 'DELETE' }); load() } }
async function copyCode() { await navigator.clipboard.writeText(c.value.join_code); toast.ok('Đã sao chép mã lớp') }
useHead({ title: 'Lớp học' })
</script>
<style scoped>.code { letter-spacing: .15em; color: var(--role-t); }</style>
