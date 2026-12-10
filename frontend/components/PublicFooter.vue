<template>
  <footer class="pf">
    <div class="container grid g4">
      <div class="stack">
        <AppLogo />
        <p class="small muted">Học Toán vững từ lớp 1 đến lớp 12 — giải bài tập SGK, khoá học video, đề thi và đấu trường Toán.</p>
      </div>
      <div><h4>Học tập</h4><NuxtLink to="/giai-bai-tap">Giải bài tập SGK</NuxtLink><NuxtLink to="/khoa-hoc">Khoá học</NuxtLink><NuxtLink to="/de-thi">Đề thi</NuxtLink><NuxtLink to="/tai-lieu">Tài liệu</NuxtLink></div>
      <div><h4>Theo lớp</h4><NuxtLink v-for="g in [6, 7, 8, 9, 10, 12]" :key="g" :to="`/lop-${g}`">Toán lớp {{ g }}</NuxtLink></div>
      <div><h4>Trung Nam</h4><NuxtLink to="/bang-gia">Bảng giá & gói Pro</NuxtLink><NuxtLink to="/dau-truong">Đấu trường Toán</NuxtLink><NuxtLink to="/hoi-dap">Hỏi đáp</NuxtLink><NuxtLink to="/dang-nhap?tab=register&role=teacher">Dành cho giáo viên</NuxtLink></div>
    </div>
    <div class="container small muted copy">© {{ new Date().getFullYear() }} Trung Nam - Math Education.</div>
  </footer>
</template>
<style scoped>
.pf { border-top: 1px solid var(--line); background: #FFF8F0; padding: 48px 0 24px; margin-top: 40px; }
.pf h4 { font-size: 15px; margin-bottom: 10px; }
.pf a { display: block; color: var(--body); font-weight: 600; padding: 3px 0; font-size: 15px; }
.copy { margin-top: 32px; padding-top: 18px; border-top: 1px solid var(--line); }
</style>
