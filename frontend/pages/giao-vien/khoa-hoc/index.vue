<template>
  <div class="stack">
    <div class="page-head"><div><h1>Khoá học & video</h1><p>Tạo khoá học, đăng video bài giảng, gửi duyệt để mở bán.</p></div><button class="btn" @click="open = true"><Ico name="plus" :size="16" /> Khoá học mới</button></div>
    <div class="table-wrap"><table class="table"><thead><tr><th>Khoá học</th><th>Lớp</th><th>Bài</th><th>Học viên</th><th>Giá</th><th /></tr></thead><tbody>
      <tr v-for="c in list" :key="c.id"><td><b>{{ c.title }}</b></td><td>{{ c.grade }}</td><td>{{ c.lesson_count }}</td><td>{{ c.student_count }}</td><td>{{ money(c.effective_price) }}</td><td><NuxtLink :to="`/giao-vien/khoa-hoc/${c.id}`" class="btn sm soft">Soạn nội dung</NuxtLink></td></tr>
    </tbody></table></div>
    <Empty v-if="loaded && !list.length" title="Chưa có khoá học" icon="play" />
    <Modal :open="open" title="Khoá học mới" @close="open = false">
      <form class="stack" @submit.prevent="create">
        <label class="field"><span>Tên khoá học</span><input v-model="f.title" class="input" required minlength="5" /></label>
        <div class="grid g2"><label class="field"><span>Lớp</span><select v-model.number="f.grade" class="select"><option v-for="g in GRADES" :key="g" :value="g">Lớp {{ g }}</option></select></label>
          <label class="field"><span>Chủ đề</span><input v-model="f.topic" class="input" placeholder="Ôn thi vào 10, HSG…" /></label></div>
        <label class="field"><span>Mô tả ngắn</span><input v-model="f.short_description" class="input" /></label>
        <label class="field"><span>Giá đề xuất (đ)</span><input v-model.number="f.price" type="number" min="0" step="1000" class="input" /><span class="hint">Quản trị sẽ duyệt và chốt giá bán.</span></label>
        <button class="btn">Tạo khoá học</button>
      </form>
    </Modal>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['teacher', 'admin', 'assistant'] })
const { api } = useApi()
const list = ref<any[]>([]); const loaded = ref(false); const open = ref(false)
const f = reactive({ title: '', grade: 9, topic: '', short_description: '', price: 0 })
onMounted(async () => { list.value = (await api<any>('/teacher/courses', { query: { size: 100 } })).items; loaded.value = true })
async function create() { try { const c = await api<any>('/teacher/courses', { method: 'POST', body: f }); navigateTo(`/giao-vien/khoa-hoc/${c.id}`) } catch (e: any) { useToast().bad(e.message) } }
useHead({ title: 'Khoá học' })
</script>
