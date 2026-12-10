<template>
  <div class="stack">
    <div class="page-head"><div><h1>Mã giảm giá</h1></div><button class="btn" @click="open = true"><Ico name="plus" :size="16" /> Mã mới</button></div>
    <div class="table-wrap"><table class="table"><thead><tr><th>Mã</th><th>Giảm</th><th>Đơn tối thiểu</th><th>Đã dùng</th><th>Hiệu lực</th><th /></tr></thead><tbody>
      <tr v-for="c in list" :key="c.id"><td class="bold">{{ c.code }}</td><td>{{ c.discount_type === 'percent' ? c.value + '%' : vnd(c.value) }}</td><td>{{ vnd(c.min_order) }}</td><td>{{ c.used_count }}{{ c.max_uses ? '/' + c.max_uses : '' }}</td>
        <td class="small">{{ c.ends_at ? 'đến ' + dateVN(c.ends_at) : 'Không hạn' }}</td><td><button class="btn sm white" @click="toggle(c)">{{ c.is_active ? 'Tắt' : 'Bật' }}</button></td></tr>
    </tbody></table></div>
    <Modal :open="open" title="Mã giảm giá mới" @close="open = false">
      <form class="stack" @submit.prevent="create">
        <label class="field"><span>Mã</span><input v-model="f.code" class="input" required style="text-transform: uppercase" /></label>
        <div class="grid g2"><label class="field"><span>Loại</span><select v-model="f.discount_type" class="select"><option value="percent">Phần trăm</option><option value="fixed">Số tiền</option></select></label><label class="field"><span>Giá trị</span><input v-model.number="f.value" type="number" min="1" class="input" required /></label></div>
        <div class="grid g2"><label class="field"><span>Đơn tối thiểu</span><input v-model.number="f.min_order" type="number" min="0" class="input" /></label><label class="field"><span>Số lượt tối đa</span><input v-model.number="f.max_uses" type="number" min="1" class="input" /></label></div>
        <label class="field"><span>Hết hạn</span><input v-model="f.ends_at" type="date" class="input" /></label>
        <button class="btn">Tạo mã</button>
      </form>
    </Modal>
  </div>
</template>
<script setup lang="ts">
definePageMeta({ layout: 'app', roles: ['admin'] })
const { api } = useApi()
const list = ref<any[]>([]); const open = ref(false)
const f = reactive<any>({ code: '', discount_type: 'percent', value: 10, min_order: 0, max_uses: null, ends_at: '' })
const load = async () => (list.value = await api('/admin/coupons'))
onMounted(load)
async function create() { try { await api('/admin/coupons', { method: 'POST', body: { ...f, max_uses: f.max_uses || null, ends_at: f.ends_at ? new Date(f.ends_at + 'T23:59:59').toISOString() : null } }); open.value = false; load() } catch (e: any) { useToast().bad(e.message) } }
async function toggle(c: any) { await api(`/admin/coupons/${c.id}`, { method: 'PATCH', body: { is_active: !c.is_active } }); load() }
useHead({ title: 'Mã giảm giá' })
</script>
