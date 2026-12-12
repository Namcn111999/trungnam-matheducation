<template>
  <div class="stack">
    <div class="page-head"><div><h1>Chào {{ me?.full_name }}</h1><p>Theo dõi việc học của con mỗi ngày.</p></div><button class="btn" @click="link = true"><Ico name="plus" :size="16" /> Liên kết tài khoản con</button></div>
    <Empty v-if="loaded && !kids.length" title="Chưa liên kết tài khoản của con" text="Mở tài khoản học sinh của con → mục 'Mã liên kết phụ huynh', nhập mã vào đây." icon="users"><button class="btn" @click="link = true">Nhập mã liên kết</button></Empty>
    <div v-for="k in kids" :key="k.id" class="card stack">
      <div class="row between wrap">
        <div class="row"><span class="avatar" style="width: 52px; height: 52px; font-size: 20px">{{ initials(k.full_name) }}</span><div><h3 style="margin: 0">{{ k.full_name }}</h3><span class="small muted">{{ k.grade ? 'Lớp ' + k.grade : '' }}{{ k.school ? ' · ' + k.school : '' }}</span></div></div>
        <div class="row"><NuxtLink :to="`/phu-huynh/bao-cao/${k.id}`" class="btn soft sm">Báo cáo chi tiết</NuxtLink><NuxtLink :to="`/phu-huynh/mua-cho-con?for=${k.id}`" class="btn sm">Mua khoá học</NuxtLink></div>
      </div>
      <div class="grid g4 m-2col">
        <div class="card flat stat"><b>{{ k.report?.average_score_10 ?? '–' }}</b><span>Điểm TB</span></div>
        <div class="card flat stat"><b>{{ k.report?.lessons_completed_last_7_days ?? 0 }}</b><span>Bài học tuần này</span></div>
        <div class="card flat stat"><b>{{ k.todo }}</b><span>Bài tập chưa làm</span></div>
        <div class="card flat stat"><b>{{ k.report?.courses?.length ?? 0 }}</b><span>Khoá học</span></div>
      </div>
      <div v-if="k.assignments?.length"><b class="small">Bài tập gần đây</b>
        <div v-for="a in k.assignments.slice(0, 4)" :key="a.id" class="row between line"><span class="ellipsis grow">{{ a.title }} <span class="muted small">· {{ a.classroom_name }}</span></span>
          <span class="tag" :class="a.my_status === 'graded' ? 'ok' : a.my_status === 'late' ? 'bad' : a.my_status === 'todo' ? 'warn' : 'gray'">{{ a.my_score != null ? `${a.my_score}/${a.max_score}` : ST[a.my_status] }}</span></div></div>
    </div>
    <Modal :open="link" title="Liên kết tài khoản con" @close="link = false">
      <form class="stack" @submit.prevent="doLink"><p class="small muted">Nhập mã 8 ký tự trong mục “Tài khoản” của con.</p><input v-model="code" class="input" required style="text-transform: uppercase; letter-spacing: .15em; font-size: 20px" /><button class="btn">Liên kết</button></form>
    </Modal>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['parent'] })
const { api } = useApi()
const { user: me } = useAuth()
const kids = ref<any[]>([]); const loaded = ref(false); const link = ref(false); const code = ref('')
const ST: Record<string, string> = { todo: 'Chưa làm', late: 'Quá hạn', submitted: 'Đã nộp', graded: 'Đã chấm', returned: 'Làm lại' }
async function load() {
  const list = await api<any[]>('/parents/children')
  kids.value = await Promise.all(list.map(async (k) => {
    const [r, a] = await Promise.allSettled([api(`/reports/students/${k.id}`), api<any[]>('/assignments', { query: { student_id: k.id } })])
    const assignments = a.status === 'fulfilled' ? a.value : []
    return { ...k, report: r.status === 'fulfilled' ? r.value : null, assignments, todo: assignments.filter((x: any) => ['todo', 'late'].includes(x.my_status)).length }
  }))
  loaded.value = true
}
onMounted(load)
async function doLink() { try { await api('/parents/children', { method: 'POST', body: { parent_code: code.value.trim().toUpperCase() } }); link.value = false; code.value = ''; useToast().ok('Đã liên kết'); load() } catch (e: any) { useToast().bad(e.message) } }
useHead({ title: 'Phụ huynh' })
</script>
<style scoped>.line { padding: 8px 0; border-top: 1px solid var(--line); }</style>
