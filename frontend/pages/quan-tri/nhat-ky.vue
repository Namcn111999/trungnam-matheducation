<template>
  <div class="stack">
    <div class="page-head"><div><h1>Nhật ký bảo mật</h1><p>Mọi thao tác nhạy cảm: tiền, giá, tài khoản nhận tiền, AI.</p></div></div>
    <div class="row wrap"><button v-for="a in acts" :key="a[0]" class="chip" :class="{ on: action === a[0] }" @click="action = a[0]">{{ a[1] }}</button></div>
    <div class="table-wrap"><table class="table"><thead><tr><th>Thời gian</th><th>Người thực hiện</th><th>Thao tác</th><th>Đối tượng</th><th>Chi tiết</th><th>IP</th></tr></thead><tbody>
      <tr v-for="l in list" :key="l.id"><td class="nowrap">{{ dateTimeVN(l.created_at) }}</td><td>#{{ l.actor_id }}</td><td><span class="tag gray">{{ l.action }}</span></td><td>{{ l.target }}</td><td class="tiny"><code>{{ JSON.stringify(l.data) }}</code></td><td class="tiny muted">{{ l.ip }}</td></tr>
    </tbody></table></div>
    <Pager :page="page" :total="total" :size="50" @go="(p) => { page = p; load() }" />
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['admin'] })
const { api } = useApi()
const acts = [['', 'Tất cả'], ['payment', 'Tài khoản nhận tiền'], ['bank_txn', 'Đối soát'], ['order', 'Đơn hàng'], ['course', 'Giá khoá học'], ['ai', 'AI']]
const action = ref(''); const list = ref<any[]>([]); const total = ref(0); const page = ref(1)
async function load() { const r = await api<any>('/admin/audit-logs', { query: { action: action.value, page: page.value, size: 50 } }); list.value = r.items; total.value = r.total }
watch(action, () => { page.value = 1; load() }); onMounted(load)
useHead({ title: 'Nhật ký' })
</script>
