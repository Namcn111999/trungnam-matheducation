<template>
  <header class="ph">
    <div class="container row between ph-in">
      <AppLogo />
      <nav class="nav m-hide t-hide" aria-label="Điều hướng chính">
        <NuxtLink v-for="l in links" :key="l.to" :to="l.to">{{ l.label }}</NuxtLink>
      </nav>
      <div class="row">
        <NuxtLink to="/tim-kiem" class="icon-btn" aria-label="Tìm kiếm"><Ico name="search" /></NuxtLink>
        <ClientOnly>
          <NuxtLink v-if="user" :to="ROLE_HOME[user.role]" class="btn sm m-hide" :class="`role-${user.role}`">Vào trang của tôi</NuxtLink>
          <template v-else>
            <NuxtLink to="/dang-nhap" class="btn sm white m-hide">Đăng nhập</NuxtLink>
            <NuxtLink to="/dang-nhap?tab=register" class="btn sm brand m-hide">Học miễn phí</NuxtLink>
          </template>
          <template #fallback><NuxtLink to="/dang-nhap" class="btn sm white m-hide">Đăng nhập</NuxtLink></template>
        </ClientOnly>
        <button class="icon-btn tm" aria-label="Mở menu" @click="open = true"><Ico name="menu" /></button>
      </div>
    </div>
    <Teleport to="body">
      <div v-if="open" class="drawer-bg" @click.self="open = false">
        <aside class="drawer">
          <div class="row between mb"><AppLogo :size="34" /><button class="icon-btn" aria-label="Đóng menu" @click="open = false"><Ico name="x" /></button></div>
          <NuxtLink v-for="l in links" :key="l.to" :to="l.to" class="dl" @click="open = false">{{ l.label }}</NuxtLink>
          <div class="stack mt2">
            <NuxtLink v-if="user" :to="ROLE_HOME[user.role]" class="btn block" :class="`role-${user.role}`" @click="open = false">Vào trang của tôi</NuxtLink>
            <template v-else>
              <NuxtLink to="/dang-nhap?tab=register" class="btn block brand" @click="open = false">Học miễn phí</NuxtLink>
              <NuxtLink to="/dang-nhap" class="btn block white" @click="open = false">Đăng nhập</NuxtLink>
            </template>
          </div>
        </aside>
      </div>
    </Teleport>
  </header>
</template>
<script setup lang="ts">
import { ROLE_HOME } from '~/composables/useAuth'
const { user } = useAuth()
const open = ref(false)
const links = [
  { to: '/giai-bai-tap', label: 'Giải bài tập' },
  { to: '/khoa-hoc', label: 'Khoá học' },
  { to: '/de-thi', label: 'Đề thi' },
  { to: '/tai-lieu', label: 'Tài liệu' },
  { to: '/dau-truong', label: 'Đấu trường' },
  { to: '/hoi-dap', label: 'Hỏi đáp' },
  { to: '/bang-gia', label: 'Bảng giá' },
]
</script>
<style scoped>
.ph { position: sticky; top: 0; z-index: 50; background: rgba(255, 253, 250, .92); backdrop-filter: blur(10px); border-bottom: 1px solid var(--line); }
.ph-in { height: 72px; }
.nav { display: flex; gap: 4px; }
.nav a { padding: 8px 12px; border-radius: 999px; font-weight: 800; color: var(--body); font-size: 15px; }
.nav a:hover, .nav a.router-link-active { background: var(--brand-s); color: var(--brand-t); }
.tm { display: none; }
@media (max-width: 1100px) { .tm { display: inline-flex; } }
.drawer-bg { position: fixed; inset: 0; background: rgba(40, 28, 20, .4); z-index: 90; }
.drawer { position: absolute; right: 0; top: 0; bottom: 0; width: min(340px, 88vw); background: #fff; padding: 20px; overflow: auto; }
.dl { display: block; padding: 13px 10px; font-weight: 800; color: var(--ink); border-bottom: 1px solid var(--line); }
</style>
