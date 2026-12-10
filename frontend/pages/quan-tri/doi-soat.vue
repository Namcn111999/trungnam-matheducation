<template>
  <div class="stack">
    <div class="page-head"><div><h1>Đối soát chuyển khoản</h1><p>Giao dịch tiền vào từ ngân hàng. Khớp tự động theo nội dung + số tiền; trường hợp lệch nằm ở “Cần xử lý”.</p></div></div>
    <div class="grid g4">
      <button v-for="s in stats" :key="s.k" class="card stat st" :class="{ on: status === s.k }" @click="status = s.k"><b>{{ sum[s.k]?.count || 0 }}</b><span>{{ s.l }} · {{ vnd(sum[s.k]?.amount || 0) }}</span></button>
    </div>
    <div class="table-wrap"><table class="table"><thead><tr><th>Thời gian</th><th>Số tiền</th><th>Nội dung chuyển khoản</th><th>Đơn</th><th>Ghi chú</th><th /></tr></thead><tbody>
      <tr v-for="t in list" :key="t.id"><td class="nowrap">{{ dateTimeVN(t.transacted_at || t.created_at) }}</td><td><b>{{ vnd(t.amount) }}</b></td><td class="small">{{ t.content }}</td>
        <td>{{ t.order_code || '—' }}</td><td class="small" :class="t.status === 'needs_review' ? 'warnc' : 'muted'">{{ t.reason }}</td>
        <td class="row"><template v-if="t.status === 'needs_review'"><button class="btn sm" @click="openAssign(t)">Gán đơn</button><button class="btn sm white" @click="ignore(t)">Bỏ qua</button></template></td></tr>
    </tbody></table></div>
    <Empty v-if="!list.length" title="Không có giao dịch" icon="qr" />
    <Modal :open="!!cur" title="Gán giao dịch cho đơn hàng" @close="cur = null">
      <form v-if="cur" class="stack" @submit.prevent="assign"><p class="small">{{ vnd(cur.amount) }} · “{{ cur.content }}”</p>
        <label class="field"><span>Mã đơn (TN…)</span><input v-model="code" class="input" required style="text-transform: uppercase" /></label>
        <label class="field"><span>Ghi chú</span><input v-model="note" class="input" placeholder="VD: khách ghi sai nội dung, đã xác minh qua Zalo" /></label>
        <p class="small muted">Đơn chưa thanh toán sẽ được kích hoạt ngay. Thao tác được ghi nhật ký.</p><button class="btn">Xác nhận</button></form>
    </Modal>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['admin'] })
const { api } = useApi()
const toast = useToast()
const status = ref('needs_review'); const list = ref<any[]>([]); const sum = ref<any>({}); const cur = ref<any>(null); const code = ref(''); const note = ref('')
const stats = [{ k: 'needs_review', l: 'Cần xử lý' }, { k: 'matched', l: 'Khớp tự động' }, { k: 'resolved', l: 'Đã gán tay' }, { k: 'ignored', l: 'Bỏ qua' }]
async function load() { list.value = (await api<any>('/admin/bank-transactions', { query: { status: status.value, size: 100 } })).items; sum.value = await api('/admin/bank-transactions/summary') }
watch(status, load); onMounted(load)
function openAssign(t: any) { cur.value = t; code.value = ''; note.value = '' }
async function assign() { try { await api(`/admin/bank-transactions/${cur.value.id}/assign`, { method: 'POST', body: { order_code: code.value, note: note.value } }); cur.value = null; toast.ok('Đã gán & kích hoạt'); load() } catch (e: any) { toast.bad(e.message) } }
async function ignore(t: any) { const n = prompt('Lý do bỏ qua?', 'Không liên quan đơn hàng'); if (!n) return; await api(`/admin/bank-transactions/${t.id}/ignore`, { method: 'POST', body: { note: n } }); load() }
useHead({ title: 'Đối soát' })
</script>
<style scoped>.st { text-align: left; cursor: pointer; } .st.on { border-color: var(--role); background: var(--role-s); } .warnc { color: var(--cta-t); font-weight: 700; }</style>
