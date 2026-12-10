<template>
  <div v-if="c" class="stack">
    <NuxtLink to="/giao-vien/khoa-hoc" class="small bold"><Ico name="back" :size="14" /> Khoá học</NuxtLink>
    <div class="page-head"><div><h1>{{ c.title }}</h1><p><span class="tag" :class="c.status === 'published' ? 'ok' : c.status === 'pending_review' ? 'warn' : 'gray'">{{ ST[c.status] }}</span>
      <span v-if="c.review_note" class="small error"> Ghi chú duyệt: {{ c.review_note }}</span></p></div>
      <div class="row"><NuxtLink :to="`/khoa-hoc/${c.slug}`" class="btn white">Xem trang bán</NuxtLink><button v-if="c.status === 'draft'" class="btn" @click="submit">Gửi duyệt</button></div></div>
    <div class="card stack"><b>Thông tin</b>
      <div class="grid g2"><label class="field"><span>Tên</span><input v-model="c.title" class="input" /></label><label class="field"><span>Mô tả ngắn</span><input v-model="c.short_description" class="input" /></label></div>
      <label class="field"><span>Giới thiệu chi tiết (Markdown + LaTeX)</span><textarea v-model="c.description" class="textarea" rows="4" /></label>
      <button class="btn sm" style="align-self: flex-start" @click="saveInfo">Lưu thông tin</button></div>
    <div v-for="(ch, ci) in c.chapters" :key="ch.id" class="card stack">
      <div class="row"><b>Chương {{ ci + 1 }}.</b><input v-model="ch.title" class="input grow" @change="api(`/teacher/chapters/${ch.id}`, { method: 'PATCH', body: { title: ch.title } })" /><button class="icon-btn" aria-label="Xoá chương" @click="delChapter(ch.id)"><Ico name="trash" :size="16" /></button></div>
      <div v-for="l in ch.lessons" :key="l.id" class="lesson row wrap">
        <Ico :name="l.kind === 'video' ? 'play' : l.kind === 'exam' ? 'file' : 'book'" :size="18" />
        <b class="grow">{{ l.title }}</b>
        <span v-if="l.is_preview" class="tag ok">Học thử</span>
        <span v-if="l.kind === 'video'" class="tag" :class="videoState[l.id] === 'ready' ? 'ok' : 'gray'">{{ videoLabel(l) }}</span>
        <label v-if="l.kind === 'video'" class="btn sm white"><Ico name="upload" :size="15" /> {{ progress[l.id] != null ? progress[l.id] + '%' : 'Tải video' }}<input type="file" accept="video/*" hidden @change="(e) => uploadVideo(l, e)" /></label>
        <button class="btn sm soft" @click="editLesson(l)">Sửa</button>
      </div>
      <button class="btn sm ghost" style="align-self: flex-start" @click="newLesson(ch.id)">+ Bài học</button>
    </div>
    <form class="card row" @submit.prevent="addChapter"><input v-model="chapterTitle" class="input grow" placeholder="Tên chương mới" required /><button class="btn">+ Chương</button></form>
    <Modal :open="!!ed" :title="ed?.id ? 'Sửa bài học' : 'Bài học mới'" :width="680" @close="ed = null">
      <form v-if="ed" class="stack" @submit.prevent="saveLesson">
        <label class="field"><span>Tên bài</span><input v-model="ed.title" class="input" required /></label>
        <div class="row wrap"><button v-for="k in ['video', 'text', 'document', 'exam']" :key="k" type="button" class="chip" :class="{ on: ed.kind === k }" @click="ed.kind = k">{{ KIND[k] }}</button></div>
        <label class="field"><span>Nội dung / lý thuyết (Markdown + $LaTeX$)</span><textarea v-model="ed.content" class="textarea" rows="7" /></label>
        <MathText v-if="ed.content" :text="ed.content" class="card flat small" />
        <label v-if="ed.kind === 'exam'" class="field"><span>Đề kiểm tra</span><select v-model.number="ed.exam_id" class="select"><option :value="null">—</option><option v-for="e in exams" :key="e.id" :value="e.id">{{ e.title }}</option></select></label>
        <label class="check"><input v-model="ed.is_preview" type="checkbox" /> Cho học thử miễn phí</label>
        <div v-if="ed.id" class="row wrap"><label class="btn white sm"><Ico name="upload" :size="15" /> Đính kèm tài liệu<input type="file" hidden @change="attach" /></label><span v-for="a in ed.attachments || []" :key="a.id" class="tag gray">{{ a.title }}</span></div>
        <div class="row between"><button class="btn">Lưu bài</button><button v-if="ed.id" type="button" class="btn danger sm" @click="delLesson">Xoá bài</button></div>
      </form>
    </Modal>
  </div>
</template>
<script setup lang="ts">
import * as tus from 'tus-js-client'
definePageMeta({ layout: 'app', roles: ['teacher', 'admin'] })
const route = useRoute()
const { api, base, access } = useApi()
const toast = useToast()
const id = route.params.id
const c = ref<any>(null); const exams = ref<any[]>([]); const chapterTitle = ref(''); const ed = ref<any>(null)
const progress = reactive<Record<number, number>>({}); const videoState = reactive<Record<number, string>>({})
const ST: Record<string, string> = { draft: 'Bản nháp', pending_review: 'Chờ duyệt', published: 'Đang bán', archived: 'Lưu trữ' }
const KIND: Record<string, string> = { video: 'Video', text: 'Bài đọc', document: 'Tài liệu', exam: 'Bài kiểm tra' }
async function load() { c.value = await api(`/teacher/courses/${id}`) }
onMounted(async () => { await load(); exams.value = (await api<any>('/teacher/exams', { query: { size: 100 } })).items })
const videoLabel = (l: any) => ({ ready: 'Video sẵn sàng', processing: 'Đang xử lý', uploading: 'Đang tải', failed: 'Lỗi video' } as any)[videoState[l.id] || l.video_status] || 'Chưa có video'
async function saveInfo() { try { await api(`/teacher/courses/${id}`, { method: 'PATCH', body: { title: c.value.title, short_description: c.value.short_description, description: c.value.description } }); toast.ok('Đã lưu') } catch (e: any) { toast.bad(e.message) } }
async function submit() { try { await api(`/teacher/courses/${id}/submit`, { method: 'POST' }); toast.ok('Đã gửi duyệt'); load() } catch (e: any) { toast.bad(e.message) } }
async function addChapter() { await api(`/teacher/courses/${id}/chapters`, { method: 'POST', body: { title: chapterTitle.value } }); chapterTitle.value = ''; load() }
async function delChapter(cid: number) { if (confirm('Xoá chương và mọi bài bên trong?')) { await api(`/teacher/chapters/${cid}`, { method: 'DELETE' }); load() } }
function newLesson(chapterId: number) { ed.value = { chapter_id: chapterId, title: '', kind: 'video', content: '', is_preview: false, exam_id: null } }
async function editLesson(l: any) { ed.value = await api(`/teacher/lessons/${l.id}`) }
async function saveLesson() {
  const body = { title: ed.value.title, kind: ed.value.kind, content: ed.value.content, is_preview: ed.value.is_preview, exam_id: ed.value.exam_id }
  try { if (ed.value.id) await api(`/teacher/lessons/${ed.value.id}`, { method: 'PATCH', body }); else await api(`/teacher/chapters/${ed.value.chapter_id}/lessons`, { method: 'POST', body }); ed.value = null; load() } catch (e: any) { toast.bad(e.message) }
}
async function delLesson() { if (confirm('Xoá bài học?')) { await api(`/teacher/lessons/${ed.value.id}`, { method: 'DELETE' }); ed.value = null; load() } }
async function attach(e: any) {
  const file = e.target.files?.[0]; if (!file) return
  const fd = new FormData(); fd.append('file', file)
  const m = await $fetch<any>(base + '/media/upload', { method: 'POST', body: fd, headers: { Authorization: `Bearer ${access.value}` } })
  await api(`/teacher/lessons/${ed.value.id}/attachments`, { method: 'POST', body: { file_id: m.id, title: file.name } }); ed.value = await api(`/teacher/lessons/${ed.value.id}`)
}
async function uploadVideo(l: any, e: any) {
  const file = e.target.files?.[0]; if (!file) return
  let info: any
  try { info = await api(`/teacher/lessons/${l.id}/video`, { method: 'POST' }) } catch (err: any) { return toast.bad(err.message) }
  progress[l.id] = 0; videoState[l.id] = 'uploading'
  const up = new tus.Upload(file, { endpoint: info.tus.endpoint, retryDelays: [0, 3000, 5000, 10000], headers: info.tus.headers,
    metadata: { filetype: file.type, title: l.title },
    onProgress: (sent, total) => (progress[l.id] = Math.round((sent / total) * 100)),
    onError: () => { toast.bad('Tải video thất bại'); delete progress[l.id] },
    onSuccess: () => { delete progress[l.id]; videoState[l.id] = 'processing'; toast.ok('Đã tải video, Bunny đang xử lý') } })
  up.start()
}
useHead({ title: 'Soạn khoá học' })
</script>
<style scoped>.lesson { padding: 10px 12px; border-radius: 12px; background: #FFFCF8; border: 1px solid var(--line); }</style>
