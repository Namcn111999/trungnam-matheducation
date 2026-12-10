<template>
  <div class="card ai stack">
    <div class="row"><span class="icbox"><Ico name="spark" /></span><div><b>Trợ lý AI</b><div class="tiny muted">Soạn {{ kind === 'exam' ? 'đề' : 'giáo án' }} đúng định dạng hệ thống đọc được</div></div></div>
    <div class="grid g2">
      <label class="field"><span>Lớp</span><select v-model.number="f.grade" class="select"><option v-for="g in GRADES" :key="g" :value="g">Lớp {{ g }}</option></select></label>
      <label v-if="kind === 'exam'" class="field"><span>Số câu</span><input v-model.number="f.count" type="number" min="1" max="50" class="input" /></label>
      <label v-else class="field"><span>Số tiết</span><input v-model.number="f.periods" type="number" min="1" max="10" class="input" /></label>
    </div>
    <label class="field"><span>{{ kind === 'exam' ? 'Chủ đề' : 'Tên bài dạy' }}</span><input v-model="f.topic" class="input" :placeholder="kind === 'exam' ? 'VD: Hệ hai phương trình bậc nhất' : 'VD: Bài 2. Giải hệ hai phương trình…'" /></label>
    <label class="field"><span>Yêu cầu thêm</span><input v-model="f.notes" class="input" placeholder="VD: có 2 câu thực tế, bám sát đề thi vào 10 Hà Nội" /></label>
    <div class="row wrap"><button class="btn" :disabled="busy || !f.topic" @click="run(true)">{{ busy ? 'AI đang soạn…' : 'Soạn bằng AI' }}</button><button class="btn white" :disabled="!f.topic" @click="run(false)">Chỉ lấy câu lệnh</button></div>
    <div v-if="prompt && !aiOn" class="stack">
      <p class="small">Máy chủ chưa bật khoá AI. Sao chép câu lệnh dưới đây, dán vào ChatGPT/Claude/Gemini, rồi dán kết quả vào ô bên cạnh.</p>
      <textarea class="textarea mono" :value="prompt" readonly rows="6" /><button class="btn soft sm" style="align-self: flex-start" @click="copy">Sao chép câu lệnh</button>
    </div>
  </div>
</template>
<script setup lang="ts">
const props = defineProps<{ kind: 'exam' | 'lesson_plan' }>()
const emit = defineEmits<{ (e: 'text', v: string): void }>()
const { api } = useApi()
const { user } = useAuth()
const f = reactive({ grade: user.value?.grade || 9, count: 10, periods: 1, topic: '', notes: '' })
const busy = ref(false); const prompt = ref(''); const aiOn = ref(true)
async function run(exec: boolean) {
  busy.value = exec
  try {
    const r = await api<any>('/teacher/ai/assist', { method: 'POST', body: { kind: props.kind, ...f, run: exec } })
    prompt.value = r.prompt; aiOn.value = r.ai_enabled && !!r.text
    if (r.text) { emit('text', r.text); useToast().ok('AI đã soạn xong, kiểm tra lại trước khi lưu') }
  } catch (e: any) { useToast().bad(e.message) }
  busy.value = false
}
async function copy() { await navigator.clipboard.writeText(prompt.value); useToast().ok('Đã sao chép') }
</script>
<style scoped>.ai { background: linear-gradient(160deg, var(--role-s), #fff); }</style>
