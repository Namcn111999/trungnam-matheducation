<template>
  <div class="stack">
    <div class="page-head"><div><h1>Đơn hàng</h1></div></div>
    <div class="row wrap"><button v-for="s in sts" :key="s[0]" class="chip" :class="{ on: status === s[0] }" @click="status = s[0]">{{ s[1] }}</button>
      <input v-model="q" class="input" style="max-width: 260px" placeholder="Mã đơn / email / SĐT" @keyup.enter="load" /></div>
    <div class="table-wrap"><table class="table"><thead><tr><th>Mã</th><th>Sản phẩm</th><th>Tổng</th><th>Cổng</th><th>Ngày</th><th>Trạng thái</th><th /></tr></thead><tbody>
      <tr v-for="o in list" :key="o.id"><td class="bold">{{ o.code }}</td><td class="small">{{ o.items.map((i: any) => i.title).join(', ') }}</td><td><b>{{ vnd(o.total) }}</b></td><td>{{ o.provider || '—' }}</td><td class="nowrap">{{ dateTimeVN(o.created_at) }}</td>
        <td><span class="tag" :class="{ ok: o.status === 'paid', warn: o.status === 'pending', bad: o.status === 'refunded' }">{{ o.status }}</span></td>
        <td class="row"><button v-if="o.status !== 'paid' && o.status !== 'refunded'" class="btn sm" @click="markPaid(o)">Xác nhận đã nhận tiền</button><button v-if="o.status === 'paid'" class="btn sm white" @click="refund(o)">Hoàn tiền</button></td></tr>
    </tbody></table></div>
    <Pager :page="page" :total="total" :size="50" @go="(p) => { page = p; load() }" />
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['admin'] })
const { api } = useApi()
const toast = useToast()
const sts = [['', 'Tất cả'], ['pending', 'Chờ thanh toán'], ['paid', 'Đã thanh toán'], ['expired', 'Hết hạn'], ['refunded', 'Hoàn tiền']]
const status = ref(''); const q = ref(''); const list = ref<any[]>([]); const total = ref(0); const page = ref(1)
async function load() { const r = await api<any>('/admin/orders', { query: { status: status.value, q: q.value, page: page.value, size: 50 } }); list.value = r.items; total.value = r.total }
watch(status, () => { page.value = 1; load() }); onMounted(load)
async function markPaid(o: any) { const note = prompt(`Xác nhận đã nhận ${vnd(o.total)} cho đơn ${o.code}? Ghi chú:`, 'Chuyển khoản trực tiếp'); if (note === null) return; try { await api(`/admin/orders/${o.code}/mark-paid`, { method: 'POST', body: { note } }); toast.ok('Đã kích hoạt'); load() } catch (e: any) { toast.bad(e.message) } }
async function refund(o: any) { const note = prompt(`Đánh dấu hoàn tiền ${vnd(o.total)} và thu hồi quyền học của đơn ${o.code}? Lý do:`); if (!note) return; await api(`/admin/orders/${o.code}/refund`, { method: 'POST', body: { note } }); load() }
useHead({ title: 'Đơn hàng' })
</script>
