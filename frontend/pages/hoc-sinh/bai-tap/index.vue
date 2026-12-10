<template>
  <div class="stack">
    <div class="page-head"><div><h1>Bài tập được giao</h1><p>Từ các lớp bạn đang tham gia.</p></div></div>
    <div class="row wrap"><button v-for="t in tabs" :key="t.k" class="chip" :class="{ on: filter === t.k }" @click="filter = t.k">{{ t.l }} <span class="muted">{{ count(t.k) }}</span></button></div>
    <NuxtLink v-for="a in shown" :key="a.id" :to="`/hoc-sinh/bai-tap/${a.id}`" class="card link row">
      <span class="icbox"><Ico :name="a.kind === 'exam' ? 'file' : a.kind === 'upload' ? 'camera' : 'edit'" /></span>
      <div class="grow"><b>{{ a.title }}</b><div class="small muted">{{ a.classroom_name }}{{ a.due_at ? ' · Hạn: ' + dateTimeVN(a.due_at) : ' · Không hạn' }}</div></div>
      <span class="tag" :class="ST[a.my_status][1]">{{ ST[a.my_status][0] }}{{ a.my_score != null ? ` · ${a.my_score}/${a.max_score}` : '' }}</span>
    </NuxtLink>
    <Empty v-if="loaded && !shown.length" title="Không có bài tập" icon="check" />
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['student'] })
const { api } = useApi()
const list = ref<any[]>([]); const loaded = ref(false); const filter = ref('todo')
const ST: Record<string, [string, string]> = { todo: ['Cần làm', 'warn'], late: ['Quá hạn', 'bad'], submitted: ['Đã nộp', 'gray'], graded: ['Đã chấm', 'ok'], returned: ['Làm lại', 'bad'] }
const tabs = [{ k: 'todo', l: 'Cần làm' }, { k: 'submitted', l: 'Đã nộp' }, { k: 'graded', l: 'Đã chấm' }, { k: 'all', l: 'Tất cả' }]
const match = (a: any, k: string) => k === 'all' || (k === 'todo' ? ['todo', 'late', 'returned'].includes(a.my_status) : a.my_status === k)
const count = (k: string) => list.value.filter((a) => match(a, k)).length
const shown = computed(() => list.value.filter((a) => match(a, filter.value)))
onMounted(async () => { list.value = await api('/assignments'); loaded.value = true })
useHead({ title: 'Bài tập' })
</script>
