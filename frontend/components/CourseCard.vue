<template>
  <NuxtLink :to="`/khoa-hoc/${c.slug}`" class="card link cc">
    <div class="thumb" :style="thumbStyle">
      <img v-if="c.thumbnail_url" :src="c.thumbnail_url" :alt="c.title" loading="lazy" />
      <div v-else class="thumb-art"><span>Lớp {{ c.grade }}</span><b>{{ c.topic || 'Toán' }}</b></div>
      <span v-if="c.is_featured" class="tag warn feat">Nổi bật</span>
    </div>
    <div class="body">
      <div class="row small muted"><span class="tag brand">Lớp {{ c.grade }}</span><span>{{ c.lesson_count }} bài</span><span>· {{ c.student_count }} học viên</span></div>
      <h3 class="title">{{ c.title }}</h3>
      <div class="small muted ellipsis">{{ c.teacher?.full_name }}</div>
      <div class="row between mt">
        <div><b class="price">{{ money(c.effective_price) }}</b>
          <s v-if="c.sale_price != null && c.sale_price < c.price" class="small muted"> {{ money(c.price) }}</s></div>
        <span class="btn sm soft">Xem</span>
      </div>
    </div>
  </NuxtLink>
</template>
<script setup lang="ts">
const props = defineProps<{ c: any }>()
const hues = ['#FBF1E6', '#E4F7F2', '#EEEBFF', '#FFEDE6', '#FFF4D6', '#E7F0FF']
const thumbStyle = computed(() => ({ background: hues[props.c.grade % hues.length] }))
</script>
<style scoped>
.cc { padding: 0; overflow: hidden; display: flex; flex-direction: column; }
.thumb { aspect-ratio: 16/9; position: relative; display: flex; }
.thumb img { width: 100%; height: 100%; object-fit: cover; }
.thumb-art { margin: auto; text-align: center; }
.thumb-art span { display: block; font-weight: 800; color: var(--muted); font-size: 13px; }
.thumb-art b { font-size: 22px; font-weight: 900; color: var(--brand-t); padding: 0 16px; display: block; }
.feat { position: absolute; top: 12px; left: 12px; }
.body { padding: 16px 18px 18px; display: flex; flex-direction: column; flex: 1; }
.title { font-size: 17px; margin: 10px 0 4px; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.price { font-size: 18px; font-weight: 900; color: var(--brand-t); }
</style>
