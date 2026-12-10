<template>
  <div class="stack">
    <div class="page-head"><div><h1>Lớp học</h1><p>Học sinh vào lớp bằng mã 6 ký tự.</p></div><button class="btn" @click="open = true"><Ico name="plus" :size="16" /> Tạo lớp</button></div>
    <div class="grid g3">
      <NuxtLink v-for="c in list" :key="c.id" :to="`/giao-vien/lop/${c.id}`" class="card link stack">
        <div class="row between"><h3 style="margin: 0">{{ c.name }}</h3><span class="tag">Lớp {{ c.grade }}</span></div>
        <span class="small muted">{{ c.description }}</span>
        <div class="row between"><span>{{ c.member_count }} học sinh · {{ c.open_assignments }} bài đang mở</span></div>
        <div class="code">{{ c.join_code }}</div>
      </NuxtLink>
    </div>
    <Empty v-if="loaded && !list.length" title="Chưa có lớp học" icon="users"><button class="btn" @click="open = true">Tạo lớp</button></Empty>
    <Modal :open="open" title="Tạo lớp mới" @close="open = false">
      <form class="stack" @submit.prevent="create">
        <label class="field"><span>Tên lớp</span><input v-model="f.name" class="input" required placeholder="VD: 9A1 – Ôn thi vào 10" /></label>
        <label class="field"><span>Khối</span><select v-model.number="f.grade" class="select"><option v-for="g in GRADES" :key="g" :value="g">Lớp {{ g }}</option></select></label>
        <label class="field"><span>Mô tả</span><input v-model="f.description" class="input" /></label>
        <button class="btn">Tạo lớp</button>
      </form>
    </Modal>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['teacher', 'admin'] })
const { api } = useApi()
const list = ref<any[]>([]); const loaded = ref(false); const open = ref(false)
const f = reactive({ name: '', grade: 9, description: '' })
const load = async () => { list.value = await api('/teacher/classes'); loaded.value = true }
onMounted(load)
async function create() { try { const c = await api<any>('/teacher/classes', { method: 'POST', body: f }); open.value = false; navigateTo(`/giao-vien/lop/${c.id}`) } catch (e: any) { useToast().bad(e.message) } }
useHead({ title: 'Lớp học' })
</script>
<style scoped>.code { font-size: 22px; font-weight: 900; letter-spacing: .2em; text-align: center; background: var(--role-s); color: var(--role-t); border-radius: 12px; padding: 8px; }</style>
