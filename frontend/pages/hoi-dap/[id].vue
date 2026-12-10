<template>
  <div class="container section" style="max-width: 860px">
    <NuxtLink to="/hoi-dap" class="small bold"><Ico name="back" :size="14" /> Hỏi đáp</NuxtLink>
    <div v-if="t" class="stack mt">
      <div class="card">
        <div class="row"><span class="avatar">{{ initials(t.author.full_name) }}</span><div><b>{{ t.author.full_name }}</b><div class="tiny muted">{{ ago(t.created_at) }}{{ t.grade ? ` · Lớp ${t.grade}` : '' }}</div></div></div>
        <h2 class="mt">{{ t.title }}</h2><MathText :text="t.content" />
        <MediaImg v-for="i in t.image_ids || []" :id="i" :key="i" alt="Ảnh đề bài" class="mt" />
      </div>
      <h3>{{ t.replies.length }} trả lời</h3>
      <div v-for="r in t.replies" :key="r.id" class="card" :class="{ best: r.id === t.accepted_reply_id, [`role-${r.author.role}`]: true }">
        <div class="row between"><div class="row"><span class="avatar">{{ initials(r.author.full_name) }}</span><div><b>{{ r.author.full_name }}</b> <span class="tag">{{ ROLE_NAME[r.author.role as keyof typeof ROLE_NAME] }}</span><div class="tiny muted">{{ ago(r.created_at) }}</div></div></div>
          <span v-if="r.id === t.accepted_reply_id" class="tag ok"><Ico name="star" :size="13" /> Hay nhất</span>
          <button v-else-if="user?.id === t.author.id" class="btn sm ghost" @click="accept(r.id)">Chọn hay nhất</button></div>
        <MathText :text="r.content" class="mt" />
      </div>
      <form class="card stack" @submit.prevent="reply">
        <b>Trả lời</b><textarea v-model="text" class="textarea" required placeholder="Viết lời giải, công thức trong $...$" />
        <MathText v-if="text" :text="text" class="small muted" />
        <button class="btn brand" style="align-self: flex-start" :disabled="busy">Gửi trả lời</button>
      </form>
    </div>
  </div>
</template>
<script setup lang="ts">
import { ROLE_NAME } from '~/composables/useAuth'
definePageMeta({ roles: [] })
const route = useRoute()
const { api, base } = useApi()
const { user } = useAuth()
const t = ref<any>(null); const text = ref(''); const busy = ref(false)
const load = async () => (t.value = await api(`/qa/${route.params.id}`))
onMounted(load)
async function reply() { busy.value = true; try { await api(`/qa/${route.params.id}/replies`, { method: 'POST', body: { content: text.value } }); text.value = ''; await load() } catch (e: any) { useToast().bad(e.message) } busy.value = false }
async function accept(id: number) { await api(`/qa/${route.params.id}/accept/${id}`, { method: 'POST' }); load() }
useSeoMeta({ title: 'Hỏi đáp', robots: 'noindex' })
</script>
<style scoped>.best { border: 2px solid var(--ok); }</style>
