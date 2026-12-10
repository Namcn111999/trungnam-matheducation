<template>
  <div v-if="d" class="stack" style="max-width: 860px">
    <NuxtLink to="/hoc-sinh/bai-tap" class="small bold"><Ico name="back" :size="14" /> Bài tập</NuxtLink>
    <div class="card stack">
      <div class="row wrap"><span class="tag">{{ d.assignment.classroom_name }}</span><span class="tag gray">{{ KIND[d.assignment.kind] }}</span><span v-if="d.assignment.due_at" class="tag warn">Hạn {{ dateTimeVN(d.assignment.due_at) }}</span></div>
      <h1 style="margin: 0; font-size: 26px">{{ d.assignment.title }}</h1>
      <MathText v-if="d.assignment.instructions" :text="d.assignment.instructions" />
      <div v-if="d.assignment.attachment_ids?.length" class="row wrap"><button v-for="f in d.assignment.attachment_ids" :key="f" class="btn white sm" @click="dl(f)"><Ico name="download" :size="16" /> Tệp đính kèm</button></div>
    </div>
    <div v-if="d.submission" class="card" :class="d.submission.status === 'graded' ? 'ok-b' : ''">
      <div class="row between"><b>Bài đã nộp · {{ dateTimeVN(d.submission.submitted_at) }}</b><span class="tag" :class="d.submission.status === 'graded' ? 'ok' : d.submission.status === 'returned' ? 'bad' : 'gray'">{{ d.submission.status === 'graded' ? 'Đã chấm' : d.submission.status === 'returned' ? 'Cần làm lại' : 'Chờ chấm' }}</span></div>
      <div v-if="d.submission.score != null" class="big">{{ d.submission.score }}<small>/{{ d.assignment.max_score }}</small></div>
      <p v-if="d.submission.feedback"><b>Nhận xét:</b> {{ d.submission.feedback }}</p>
      <MathText v-if="d.submission.text" :text="d.submission.text" class="muted" />
      <div class="row wrap"><MediaImg v-for="f in d.submission.file_ids || []" :id="f" :key="f" style="width: 160px" /></div>
      <NuxtLink v-if="d.submission.attempt_id" :to="`/hoc-sinh/lam-bai/${d.submission.attempt_id}`" class="btn soft sm">Xem bài làm</NuxtLink>
    </div>
    <div v-if="canSubmit" class="card stack">
      <template v-if="d.assignment.kind === 'exam'">
        <b>Làm đề trên hệ thống</b><p class="small muted">Sau khi nộp đề, bấm “Nộp vào bài tập” để gửi điểm cho thầy cô.</p>
        <button class="btn" style="align-self: flex-start" @click="startExam">Bắt đầu làm đề</button>
      </template>
      <template v-else>
        <b>Nộp bài</b>
        <textarea v-model="text" class="textarea" placeholder="Viết bài làm (công thức trong $...$)…" />
        <label class="btn white" style="align-self: flex-start"><Ico name="camera" :size="18" /> Chụp / chọn ảnh bài làm<input type="file" accept="image/*,application/pdf" multiple hidden @change="pick" /></label>
        <div class="row wrap"><span v-for="f in files" :key="f.id" class="tag gray">{{ f.name }}</span></div>
        <button class="btn" style="align-self: flex-start" :disabled="busy || (!text && !files.length)" @click="submit">Nộp bài</button>
      </template>
    </div>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['student'] })
const route = useRoute()
const { api, base, access } = useApi()
const toast = useToast()
const d = ref<any>(null); const text = ref(''); const files = ref<any[]>([]); const busy = ref(false)
const KIND: Record<string, string> = { exam: 'Làm đề', upload: 'Nộp ảnh/tệp', text: 'Trả lời' }
const canSubmit = computed(() => !d.value?.submission || d.value.submission.status === 'returned' || (d.value.submission.status === 'submitted' && d.value.assignment.kind !== 'exam'))
const load = async () => (d.value = await api(`/assignments/${route.params.id}`))
onMounted(load)
async function pick(e: any) {
  for (const file of e.target.files || []) {
    const fd = new FormData(); fd.append('file', file)
    try { const m = await $fetch<any>(base + '/media/upload', { method: 'POST', body: fd, headers: { Authorization: `Bearer ${access.value}` } }); files.value.push({ id: m.id, name: file.name }) } catch { toast.bad('Không tải được ' + file.name) }
  }
}
async function submit() { busy.value = true; try { await api(`/assignments/${route.params.id}/submit`, { method: 'POST', body: { text: text.value || null, file_ids: files.value.map((f) => f.id) } }); toast.ok('Đã nộp bài'); text.value = ''; files.value = []; load() } catch (e: any) { toast.bad(e.message) } busy.value = false }
async function startExam() { try { const a = await api<any>(`/exams/${d.value.assignment.exam_id}/start`, { method: 'POST' }); navigateTo(`/hoc-sinh/lam-bai/${a.id}?assignment=${route.params.id}`) } catch (e: any) { toast.bad(e.message) } }
async function dl(id: number) { const r = await api<any>(`/media/${id}/download`, { query: { redirect: false } }); window.open(r.url, '_blank') }
useHead({ title: 'Bài tập' })
</script>
<style scoped>.big { font-size: 40px; font-weight: 900; color: var(--ok); } .big small { font-size: 18px; color: var(--muted); } .ok-b { border-color: var(--ok); }</style>
