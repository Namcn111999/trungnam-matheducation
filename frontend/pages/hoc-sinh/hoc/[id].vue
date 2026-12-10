<template>
  <div v-if="l" class="learn">
    <div class="stack">
      <div class="breadcrumb"><NuxtLink to="/hoc-sinh/khoa-hoc">Khoá học</NuxtLink> / <span>{{ l.title }}</span></div>
      <div v-if="l.kind === 'video'" class="player">
        <iframe v-if="embed" :src="embed" allow="accelerometer; gyroscope; autoplay; encrypted-media; picture-in-picture" allowfullscreen title="Video bài giảng" />
        <div v-else class="center muted"><Ico name="play" :size="40" /><p>{{ l.video_status === 'ready' ? 'Đang tải video…' : 'Video đang được xử lý' }}</p></div>
      </div>
      <h1 class="lt">{{ l.title }}</h1>
      <div class="row wrap">
        <button class="btn" :class="l.completed ? 'soft' : ''" @click="complete"><Ico name="check" :size="16" /> {{ l.completed ? 'Đã hoàn thành' : 'Đánh dấu đã học' }}</button>
        <NuxtLink v-if="l.exam_id" :to="`/hoc-sinh/de-thi?exam=${l.exam_id}`" class="btn cta"><Ico name="file" :size="16" /> Làm bài kiểm tra</NuxtLink>
      </div>
      <div v-if="l.content" class="card"><MathText :text="l.content" /></div>
      <div v-if="l.attachments?.length" class="card"><b>Tài liệu đính kèm</b>
        <a v-for="a in l.attachments" :key="a.id" href="#" class="row item" @click.prevent="dl(a.file_id)"><Ico name="download" :size="18" /> {{ a.title }}</a></div>
      <div class="card stack">
        <b>Hỏi đáp bài học ({{ comments.length }})</b>
        <form class="row" @submit.prevent="post"><input v-model="text" class="input grow" placeholder="Đặt câu hỏi cho giáo viên…" required /><button class="btn">Gửi</button></form>
        <div v-for="c in comments" :key="c.id" class="cm"><b>{{ c.user.full_name }}</b> <span class="tiny muted">{{ ago(c.created_at) }}</span><MathText :text="c.content" />
          <div v-for="r in c.replies" :key="r.id" class="cm reply"><b>{{ r.user.full_name }}</b> <span class="tag teacher" v-if="r.user.role !== 'student'">GV</span><MathText :text="r.content" /></div></div>
      </div>
      <div class="row between">
        <NuxtLink v-if="l.prev_lesson_id" :to="`/hoc-sinh/hoc/${l.prev_lesson_id}`" class="btn white"><Ico name="back" :size="16" /> Bài trước</NuxtLink><span v-else />
        <NuxtLink v-if="l.next_lesson_id" :to="`/hoc-sinh/hoc/${l.next_lesson_id}`" class="btn">Bài tiếp <Ico name="chevron" :size="16" /></NuxtLink>
      </div>
    </div>
  </div>
  <div v-else-if="err" class="card center"><b>{{ err }}</b><p><NuxtLink to="/khoa-hoc">Xem khoá học</NuxtLink></p></div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: [] })
const route = useRoute()
const { api } = useApi()
const l = ref<any>(null); const embed = ref(''); const comments = ref<any[]>([]); const text = ref(''); const err = ref('')
async function load() {
  err.value = ''; embed.value = ''
  try { l.value = await api(`/lessons/${route.params.id}`) } catch (e: any) { err.value = e.message; return }
  if (l.value.kind === 'video' && l.value.video_status === 'ready') { try { embed.value = (await api<any>(`/lessons/${route.params.id}/play`)).embed_url } catch {} }
  comments.value = (await api<any>(`/lessons/${route.params.id}/comments`)).items
}
watch(() => route.params.id, load)
onMounted(load)
async function complete() { await api(`/lessons/${route.params.id}/progress`, { method: 'POST', body: { completed: true } }); l.value.completed = true; useToast().ok('Tuyệt vời! Đã hoàn thành bài học') }
async function post() { await api(`/lessons/${route.params.id}/comments`, { method: 'POST', body: { content: text.value } }); text.value = ''; load() }
async function dl(id: number) { const r = await api<any>(`/media/${id}/download`, { query: { redirect: false } }); window.open(r.url, '_blank') }
useHead({ title: () => l.value?.title || 'Bài học' })
</script>
<style scoped>
.player { aspect-ratio: 16/9; background: #2A1F18; border-radius: 20px; overflow: hidden; display: flex; align-items: center; justify-content: center; color: #fff; }
.player iframe { width: 100%; height: 100%; border: 0; }
.lt { font-size: 26px; margin: 0; }
.item { padding: 8px 0; color: var(--ink); }
.cm { padding: 10px 0; border-top: 1px solid var(--line); } .reply { margin-left: 24px; border: 0; background: var(--teacher-s); border-radius: 12px; padding: 10px; margin-top: 6px; }
</style>
