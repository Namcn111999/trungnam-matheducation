<template>
  <NuxtLayout>
    <div class="container section center" style="min-height: 60vh">
      <div class="icbox" style="margin: 0 auto 16px; width: 72px; height: 72px; border-radius: 24px"><Ico :name="error?.statusCode === 404 ? 'search' : 'info'" :size="34" /></div>
      <h1>{{ error?.statusCode === 404 ? 'Không tìm thấy trang' : 'Có lỗi xảy ra' }}</h1>
      <p class="muted">{{ error?.statusCode === 404 ? 'Trang bạn tìm có thể đã được chuyển hoặc không tồn tại.' : error?.statusMessage }}</p>
      <div class="row" style="justify-content: center"><button class="btn brand" @click="clearError({ redirect: '/' })">Về trang chủ</button><NuxtLink to="/giai-bai-tap" class="btn white">Giải bài tập</NuxtLink></div>
    </div>
  </NuxtLayout>
</template>
<script setup lang="ts">
defineProps<{ error: any }>()
</script>
