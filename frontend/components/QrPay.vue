<template>
  <div class="qrpay">
    <div class="qr-box">
      <img v-if="img" :src="img" alt="Mã QR chuyển khoản" width="240" height="240" />
      <div v-else class="skeleton" style="width: 240px; height: 240px" />
      <span class="tiny muted">Quét bằng app ngân hàng bất kỳ</span>
    </div>
    <div class="info">
      <div class="kv"><span>Ngân hàng</span><b>{{ extra.bank_name }}</b></div>
      <div class="kv"><span>Số tài khoản</span><b>{{ extra.account_no }}</b><button class="icon-btn sm" aria-label="Sao chép số tài khoản" @click="copy(extra.account_no)"><Ico name="copy" :size="16" /></button></div>
      <div class="kv"><span>Chủ tài khoản</span><b>{{ extra.account_name }}</b></div>
      <div class="kv"><span>Số tiền</span><b class="amt">{{ vnd(extra.amount) }}</b><button class="icon-btn sm" aria-label="Sao chép số tiền" @click="copy(String(extra.amount))"><Ico name="copy" :size="16" /></button></div>
      <div class="kv memo"><span>Nội dung CK</span><b>{{ extra.memo }}</b><button class="icon-btn sm" aria-label="Sao chép nội dung" @click="copy(extra.memo)"><Ico name="copy" :size="16" /></button></div>
      <p class="tiny muted">Giữ nguyên <b>nội dung chuyển khoản</b> để hệ thống tự kích hoạt. Mã QR còn hiệu lực đến {{ timeLeft }}.</p>
    </div>
  </div>
</template>
<script setup lang="ts">
import QRCode from 'qrcode'
const props = defineProps<{ extra: any }>()
const toast = useToast()
const img = ref('')
const now = ref(Date.now())
let t: any
watchEffect(async () => { if (props.extra?.qr_payload) img.value = await QRCode.toDataURL(props.extra.qr_payload, { width: 480, margin: 1, color: { dark: '#3A2A20' } }) })
onMounted(() => { t = setInterval(() => (now.value = Date.now()), 1000) })
onBeforeUnmount(() => clearInterval(t))
const timeLeft = computed(() => {
  const ms = new Date(props.extra.expires_at).getTime() - now.value
  if (ms <= 0) return 'đã hết hạn (vẫn nhận tiền nếu đã chuyển)'
  const m = Math.floor(ms / 60000), s = Math.floor((ms % 60000) / 1000)
  return `${m}:${String(s).padStart(2, '0')}`
})
async function copy(v: string) { try { await navigator.clipboard.writeText(v); toast.ok('Đã sao chép') } catch { toast.bad('Không sao chép được') } }
</script>
<style scoped>
.qrpay { display: grid; grid-template-columns: 260px 1fr; gap: 24px; align-items: center; }
.qr-box { display: flex; flex-direction: column; align-items: center; gap: 8px; padding: 10px; border: 2px dashed var(--line); border-radius: 20px; }
.qr-box img { border-radius: 10px; }
.kv { display: flex; align-items: center; gap: 10px; padding: 9px 0; border-bottom: 1px solid var(--line); }
.kv span { color: var(--muted); width: 120px; flex: none; font-size: 14px; }
.kv b { flex: 1; }
.amt { color: var(--brand-t); font-size: 20px; }
.memo b { color: var(--bad); font-size: 18px; letter-spacing: .04em; }
.icon-btn.sm { width: 32px; height: 32px; }
@media (max-width: 700px) { .qrpay { grid-template-columns: 1fr; justify-items: center; } .info { width: 100%; } .kv span { width: 96px; } }
</style>
