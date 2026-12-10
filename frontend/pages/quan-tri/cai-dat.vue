<template>
  <div v-if="s" class="stack" style="max-width: 900px">
    <div class="page-head"><div><h1>Tài khoản nhận tiền</h1><p>Mọi thanh toán QR chuyển thẳng vào một tài khoản ngân hàng duy nhất.</p></div></div>
    <div class="card stack" :class="s.configured ? '' : 'warnb'">
      <b>Đang dùng</b>
      <template v-if="s.configured"><div class="grid g2"><div class="kv"><span>Ngân hàng</span><b>{{ s.bank_name }} ({{ s.bank_bin }})</b></div><div class="kv"><span>Số tài khoản</span><b>{{ s.account_no }}</b></div><div class="kv"><span>Chủ tài khoản</span><b>{{ s.account_name }}</b></div><div class="kv"><span>Hiệu lực QR</span><b>{{ s.qr_ttl_minutes }} phút · tiền tố {{ s.memo_prefix }}</b></div></div></template>
      <p v-else class="error">Chưa cấu hình — học viên chưa thể thanh toán.</p>
    </div>
    <div v-if="s.pending_change" class="card warnb stack"><b><Ico name="shield" :size="18" /> Thay đổi đang chờ hiệu lực</b>
      <p class="small" style="margin: 0">{{ s.pending_change.bank_name }} · {{ s.pending_change.account_no }} · {{ s.pending_change.account_name }} — có hiệu lực lúc <b>{{ dateTimeVN(s.pending_effective_at) }}</b>. Nếu bạn không thực hiện thay đổi này, huỷ ngay và đổi mật khẩu.</p>
      <button class="btn danger sm" style="align-self: flex-start" @click="cancelPending">Huỷ thay đổi</button></div>
    <form class="card stack" @submit.prevent="saveAccount">
      <b>{{ s.configured ? 'Đổi tài khoản nhận tiền' : 'Thiết lập tài khoản' }}</b>
      <p v-if="s.configured" class="small muted" style="margin: 0">Vì an toàn, tài khoản mới chỉ có hiệu lực sau 24 giờ. Mọi thay đổi đều được ghi nhật ký.</p>
      <div class="grid g2"><label class="field"><span>Ngân hàng</span><select v-model="bank" class="select"><option v-for="b in BANKS" :key="b[0]" :value="b">{{ b[1] }}</option></select></label>
        <label class="field"><span>Số tài khoản</span><input v-model="f.account_no" class="input" required pattern="[0-9A-Za-z]{4,30}" /></label></div>
      <label class="field"><span>Tên chủ tài khoản (không dấu)</span><input v-model="f.account_name" class="input" required style="text-transform: uppercase" /></label>
      <button class="btn" style="align-self: flex-start">Lưu</button>
    </form>
    <form class="card stack" @submit.prevent="saveOpts"><b>Tuỳ chọn</b>
      <div class="grid g2"><label class="field"><span>Tiền tố nội dung CK</span><input v-model="o.memo_prefix" class="input" pattern="[A-Z]{2,4}" /></label><label class="field"><span>Hiệu lực mã QR (phút)</span><input v-model.number="o.qr_ttl_minutes" type="number" min="5" max="120" class="input" /></label></div>
      <button class="btn white" style="align-self: flex-start">Lưu tuỳ chọn</button></form>
    <div class="card small"><b>Kết nối tự động đối soát</b><p class="muted">Đăng ký SePay hoặc Casso, liên kết tài khoản trên, rồi đặt webhook về <code>{{ apiUrl }}/payments/bank/webhook</code> với khoá API trùng biến môi trường <code>BANK_WEBHOOK_API_KEY</code> trên máy chủ.</p></div>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['admin'] })
const { api, base } = useApi()
const toast = useToast()
const apiUrl = base
const BANKS: [string, string][] = [['970436', 'Vietcombank'], ['970415', 'VietinBank'], ['970418', 'BIDV'], ['970405', 'Agribank'], ['970422', 'MB Bank'], ['970407', 'Techcombank'], ['970416', 'ACB'], ['970432', 'VPBank'], ['970423', 'TPBank'], ['970403', 'Sacombank'], ['970437', 'HDBank'], ['970441', 'VIB'], ['970443', 'SHB'], ['970448', 'OCB'], ['970426', 'MSB']]
const s = ref<any>(null); const bank = ref<[string, string]>(BANKS[0]); const f = reactive({ account_no: '', account_name: '' }); const o = reactive({ memo_prefix: 'TNM', qr_ttl_minutes: 15 })
async function load() { s.value = await api('/admin/payment-settings'); o.memo_prefix = s.value.memo_prefix; o.qr_ttl_minutes = s.value.qr_ttl_minutes }
onMounted(load)
async function saveAccount() { if (!confirm(`Xác nhận tài khoản ${bank.value[1]} – ${f.account_no} – ${f.account_name.toUpperCase()}?`)) return
  try { s.value = await api('/admin/payment-settings/account', { method: 'PUT', body: { bank_bin: bank.value[0], bank_name: bank.value[1], ...f } }); toast.ok(s.value.pending_change ? 'Đã lên lịch thay đổi sau 24 giờ' : 'Đã thiết lập'); f.account_no = ''; f.account_name = '' } catch (e: any) { toast.bad(e.message) } }
async function cancelPending() { s.value = await api('/admin/payment-settings/account/pending', { method: 'DELETE' }); toast.ok('Đã huỷ thay đổi') }
async function saveOpts() { try { s.value = await api('/admin/payment-settings', { method: 'PATCH', body: o }); toast.ok('Đã lưu') } catch (e: any) { toast.bad(e.message) } }
useHead({ title: 'Tài khoản nhận tiền' })
</script>
<style scoped>.kv { display: flex; flex-direction: column; } .kv span { font-size: 13px; color: var(--muted); } .warnb { border: 2px solid var(--cta); background: var(--cta-s); }</style>
