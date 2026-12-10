<template>
  <div class="stack">
    <div class="page-head"><div><h1>Lịch sử thanh toán</h1></div></div>
    <div class="table-wrap"><table class="table"><thead><tr><th>Mã đơn</th><th>Sản phẩm</th><th>Ngày</th><th>Số tiền</th><th>Trạng thái</th></tr></thead><tbody>
      <tr v-for="o in orders" :key="o.id"><td><NuxtLink :to="`/don-hang/${o.code}`" class="bold">{{ o.code }}</NuxtLink></td><td>{{ o.items.map((i: any) => i.title).join(', ') }}</td><td>{{ dateTimeVN(o.created_at) }}</td><td><b>{{ vnd(o.total) }}</b></td>
        <td><span class="tag" :class="{ ok: o.status === 'paid', warn: o.status === 'pending', gray: !['paid', 'pending'].includes(o.status) }">{{ ST[o.status] }}</span></td></tr>
    </tbody></table></div>
    <Empty v-if="loaded && !orders.length" title="Chưa có giao dịch" icon="wallet" />
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: [] })
const { api } = useApi()
const orders = ref<any[]>([]); const loaded = ref(false)
const ST: Record<string, string> = { pending: 'Chờ thanh toán', paid: 'Đã thanh toán', cancelled: 'Đã huỷ', expired: 'Hết hạn', refunded: 'Đã hoàn tiền' }
onMounted(async () => { orders.value = (await api<any>('/orders', { query: { size: 50 } })).items; loaded.value = true })
useHead({ title: 'Lịch sử thanh toán' })
</script>
