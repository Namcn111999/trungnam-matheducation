<template>
  <div class="container section">
    <div class="card soft role-teacher hero">
      <div class="grow"><span class="tag">Chấm điểm tức thì</span><h1 class="mt">Luyện đề Toán có chấm điểm</h1>
        <p>Đề kiểm tra 15 phút, 1 tiết, học kỳ, thi vào 10 và THPT. Trắc nghiệm chấm ngay, tự luận được thầy cô chấm và nhận xét.</p>
        <div class="row wrap"><NuxtLink :to="user ? '/hoc-sinh/de-thi' : '/dang-nhap?next=/hoc-sinh/de-thi'" class="btn lg">Bắt đầu luyện đề</NuxtLink>
          <NuxtLink to="/tai-lieu?category=Đề thi" class="btn white">Tải đề PDF</NuxtLink></div></div>
      <div class="grid g2 m-hide" style="width: 360px">
        <div v-for="s in stats" :key="s[1]" class="card stat"><b>{{ s[0] }}</b><span>{{ s[1] }}</span></div>
      </div>
    </div>
    <div class="grid g3 mt2">
      <div v-for="k in kinds" :key="k.t" class="card"><span class="icbox role-teacher"><Ico :name="k.i" /></span><h3 class="mt">{{ k.t }}</h3><p class="small muted">{{ k.d }}</p></div>
    </div>
  </div>
</template>
<script setup lang="ts">
const { user } = useAuth()
const stats = [['12', 'lớp'], ['4', 'mức độ'], ['20″', 'chấm xong'], ['24/7', 'luyện tập']]
const kinds = [
  { i: 'bolt', t: 'Luyện nhanh 10 câu', d: 'Chọn lớp, chủ đề, mức độ — hệ thống tạo đề ngẫu nhiên từ ngân hàng câu hỏi.' },
  { i: 'clock', t: 'Thi thử tính giờ', d: 'Làm như thi thật, tự nộp khi hết giờ, xem điểm và lời giải chi tiết.' },
  { i: 'camera', t: 'Tự luận chụp ảnh', d: 'Chụp bài làm trên giấy, thầy cô chấm và nhận xét từng câu.' },
]
useSeoMeta({ title: 'Luyện đề thi Toán có chấm điểm', description: 'Luyện đề Toán lớp 1–12 trực tuyến: trắc nghiệm chấm tức thì, tự luận giáo viên chấm, đề thi vào 10 và THPT.' })
</script>
<style scoped>.hero { display: flex; gap: 30px; align-items: center; padding: 36px; }</style>
