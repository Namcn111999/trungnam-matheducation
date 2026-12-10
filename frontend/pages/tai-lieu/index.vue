<template>
  <div class="container section">
    <div class="page-head"><div><h1>Tài liệu Toán</h1><p>Đề thi, chuyên đề, phiếu bài tập và tài liệu bồi dưỡng HSG.</p></div></div>
    <div class="row wrap mb">
      <button class="chip" :class="{ on: !cat }" @click="cat = ''">Tất cả</button>
      <button v-for="c in cats || []" :key="c.name" class="chip" :class="{ on: cat === c.name }" @click="cat = c.name">{{ c.name }} <span class="muted">{{ c.count }}</span></button>
      <select v-model.number="grade" class="select" style="max-width: 150px"><option :value="0">Mọi lớp</option><option v-for="g in GRADES" :key="g" :value="g">Lớp {{ g }}</option></select>
    </div>
    <div v-if="data?.items?.length" class="grid g3">
      <NuxtLink v-for="d in data.items" :key="d.id" :to="`/tai-lieu/${d.slug}`" class="card link doc">
        <span class="icbox"><Ico name="file" /></span>
        <div class="grow"><b class="t">{{ d.title }}</b>
          <div class="row wrap small mt"><span class="tag brand">{{ d.category }}</span><span v-if="d.grade" class="tag gray">Lớp {{ d.grade }}</span>
            <span class="tag" :class="d.access === 'free' ? 'ok' : d.access === 'pro' ? 'warn' : d.access === 'paid' ? 'bad' : 'gray'">{{ d.access === 'paid' ? money(d.price) : ACCESS[d.access] }}</span></div>
          <div class="tiny muted mt">{{ d.pages ? d.pages + ' trang · ' : '' }}{{ d.downloads }} lượt tải</div></div>
      </NuxtLink>
    </div>
    <Empty v-else title="Chưa có tài liệu" icon="file" />
    <Pager v-if="data" :page="page" :total="data.total" :size="21" @go="(p) => (page = p)" />
  </div>
</template>
<script setup lang="ts">
const { api } = useApi()
const cat = ref(''); const grade = ref(0); const page = ref(1)
watch([cat, grade], () => (page.value = 1))
const { data } = await useAsyncData('docs', () => api('/documents', { query: { category: cat.value, grade: grade.value || undefined, page: page.value, size: 21 }, anon: import.meta.server }), { watch: [cat, grade, page] })
const { data: cats } = await useAsyncData('doc-cats', () => api<any[]>('/documents/categories'))
useSeoMeta({ title: 'Tài liệu Toán: đề thi, chuyên đề, phiếu bài tập', description: 'Kho tài liệu Toán lớp 1–12: đề thi thử, chuyên đề, phiếu bài tập, tài liệu bồi dưỡng học sinh giỏi.' })
</script>
<style scoped>.doc { display: flex; gap: 14px; align-items: flex-start; } .t { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }</style>
