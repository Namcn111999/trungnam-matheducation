<template>
  <div>
    <section class="hero">
      <div class="container hero-in">
        <div class="hero-text">
          <span class="tag warn"><Ico name="spark" :size="14" /> Toán lớp 1 – 12 · Thi HSG · Ôn thi vào 10 & THPT</span>
          <h1>Học Toán vững vàng,<br /><span class="hl">tự tin mỗi ngày</span></h1>
          <p class="lead">Giải bài tập SGK chi tiết, khoá học video ngắn gọn, đề thi có chấm điểm, lớp học cùng thầy cô và đấu trường Toán đối kháng thời gian thực.</p>
          <form class="search" role="search" @submit.prevent="go">
            <Ico name="search" />
            <input v-model="q" class="grow" placeholder="Tìm bài tập, ví dụ: Bài 1.3 trang 9 Toán 7" aria-label="Tìm kiếm" />
            <button class="btn brand">Tìm</button>
          </form>
          <div class="row wrap mt">
            <span class="small bold muted">Chọn lớp:</span>
            <NuxtLink v-for="g in GRADES" :key="g" :to="`/lop-${g}`" class="chip">{{ g }}</NuxtLink>
          </div>
        </div>
        <div class="hero-art m-hide" aria-hidden="true">
          <div class="board">
            <div class="row between"><span class="tag student">Bài 2.4 · trang 31</span><span class="tag ok"><Ico name="check" :size="13" /> Đã giải</span></div>
            <div class="eq">Giải hệ: <MathText inline text="$\begin{cases} x + y = 5 \\ 2x - y = 1 \end{cases}$" /></div>
            <div class="steps">
              <div><i>1</i> Cộng hai phương trình: <MathText inline text="$3x = 6$" /></div>
              <div><i>2</i> Suy ra <MathText inline text="$x = 2$" />, thay vào: <MathText inline text="$y = 3$" /></div>
            </div>
            <div class="ans">Kết luận: <MathText inline text="$(x; y) = (2; 3)$" /></div>
          </div>
          <div class="float f1 card"><Ico name="trophy" /> <div><b>Hạng Vàng</b><span class="tiny muted">+24 điểm Elo</span></div></div>
          <div class="float f2 card"><span class="avatar" style="--role-s: #EEEBFF; --role-t: #5446C9">T</span><div><b>Cô Thu đã chấm</b><span class="tiny muted">9.5 điểm · Rất tốt!</span></div></div>
        </div>
      </div>
    </section>

    <section class="container section">
      <div class="grid g4">
        <NuxtLink v-for="f in features" :key="f.to" :to="f.to" class="card link feat" :class="f.cls">
          <span class="icbox"><Ico :name="f.icon" /></span>
          <h3>{{ f.title }}</h3>
          <p class="small muted">{{ f.text }}</p>
        </NuxtLink>
      </div>
    </section>

    <section class="container section">
      <div class="page-head"><div><h2>Khoá học nổi bật</h2><p>Video ngắn, bài tập có chấm, học trên mọi thiết bị.</p></div>
        <NuxtLink to="/khoa-hoc" class="btn ghost">Xem tất cả <Ico name="arrow" :size="16" /></NuxtLink></div>
      <div v-if="courses?.items?.length" class="grid g4 m-scroll"><CourseCard v-for="c in courses.items" :key="c.id" :c="c" /></div>
      <Empty v-else title="Khoá học đang được cập nhật" icon="play" />
    </section>

    <section class="container section">
      <div class="page-head"><div><h2>Giải bài tập SGK theo lớp</h2><p>Lời giải từng bài, từng trang — bám sát sách giáo khoa mới.</p></div>
        <NuxtLink to="/giai-bai-tap" class="btn ghost">Thư viện sách</NuxtLink></div>
      <div class="grid g4">
        <NuxtLink v-for="b in (books || []).slice(0, 8)" :key="b.id" :to="`/${b.path}`" class="card link book">
          <div class="cover" :style="{ background: coverBg(b.grade) }"><b>{{ b.grade }}</b><span>Toán</span></div>
          <div><b>{{ b.title }}</b><div class="small muted">{{ b.series }}</div></div>
        </NuxtLink>
      </div>
    </section>

    <section class="container section">
      <div class="arena card role-arena">
        <div class="grow">
          <span class="tag">Mới · Thời gian thực</span>
          <h2 class="mt">Đấu trường Toán</h2>
          <p class="muted">Ghép cặp với bạn cùng lớp trên toàn quốc, 5 câu – 20 giây mỗi câu. Thắng để leo hạng Đồng → Bạc → Vàng → Kim cương → Cao thủ.</p>
          <div class="row wrap"><NuxtLink to="/dau-truong" class="btn cta lg"><Ico name="swords" /> Vào đấu ngay</NuxtLink>
            <NuxtLink to="/dau-truong#bxh" class="btn white">Bảng xếp hạng</NuxtLink></div>
        </div>
        <div class="tiers m-hide"><span v-for="t in ['Đồng', 'Bạc', 'Vàng', 'Bạch kim', 'Kim cương', 'Cao thủ']" :key="t" class="tag">{{ t }}</span></div>
      </div>
    </section>

    <section class="container section">
      <h2 class="center">Một nền tảng cho cả gia đình và nhà trường</h2>
      <div class="grid g3 mt2">
        <div v-for="r in roles" :key="r.name" class="card" :class="r.cls">
          <span class="icbox"><Ico :name="r.icon" /></span>
          <h3 class="mt">{{ r.name }}</h3>
          <ul class="ul"><li v-for="x in r.items" :key="x"><Ico name="check" :size="16" /> {{ x }}</li></ul>
          <NuxtLink :to="r.to" class="btn soft mt">{{ r.cta }}</NuxtLink>
        </div>
      </div>
    </section>
  </div>
</template>
<script setup lang="ts">
const { api } = useApi()
const q = ref('')
const go = () => navigateTo({ path: '/tim-kiem', query: { q: q.value } })
const { data: courses } = await useAsyncData('home-courses', () => api('/courses', { query: { size: 8, sort: 'popular' } }).catch(() => ({ items: [] })))
const { data: books } = await useAsyncData('home-books', () => api('/books').catch(() => []))
const coverBg = (g: number) => ['#A0653A', '#2BB39A', '#7C6CF2', '#FF8A65', '#3B82F6', '#E0A21C'][g % 6]
useSeoMeta({
  title: 'Học Toán lớp 1–12, giải bài tập SGK, đề thi',
  description: 'Trung Nam - Math Education: giải bài tập SGK Toán chi tiết, khoá học video, đề thi có chấm điểm, lớp học trực tuyến và đấu trường Toán.',
  ogTitle: 'Trung Nam - Math Education',
})
const features = [
  { to: '/giai-bai-tap', icon: 'book', title: 'Giải bài tập SGK', text: 'Lời giải từng bài, có gợi ý và video.', cls: 'role-student' },
  { to: '/khoa-hoc', icon: 'play', title: 'Khoá học video', text: 'Bài giảng ngắn, luyện tập ngay sau mỗi bài.', cls: '' },
  { to: '/de-thi', icon: 'file', title: 'Luyện đề có chấm', text: 'Trắc nghiệm chấm tức thì, tự luận thầy cô chấm.', cls: 'role-teacher' },
  { to: '/dau-truong', icon: 'swords', title: 'Đấu trường', text: 'Thi đấu 1-1, leo hạng mỗi ngày.', cls: 'role-arena' },
]
const roles = [
  { name: 'Học sinh', icon: 'user', cls: 'role-student', to: '/dang-nhap?tab=register', cta: 'Đăng ký học sinh',
    items: ['Học video, làm bài, xem lời giải', 'Nhận bài tập và điểm từ thầy cô', 'Hỏi đáp, thi đấu với bạn bè'] },
  { name: 'Phụ huynh', icon: 'users', cls: 'role-parent', to: '/dang-nhap?tab=register&role=parent', cta: 'Đăng ký phụ huynh',
    items: ['Theo dõi tiến độ, điểm số của con', 'Thanh toán QR an toàn cho con', 'Gói gia đình dùng chung cho nhiều con'] },
  { name: 'Giáo viên', icon: 'edit', cls: 'role-teacher', to: '/dang-nhap?tab=register&role=teacher', cta: 'Đăng ký giáo viên',
    items: ['Tạo lớp, giao bài, chấm bài', 'Soạn giáo án 5512 & đề thi với trợ lý AI', 'Đăng video, tài liệu, mở phòng thi trực tiếp'] },
]
</script>
<style scoped>
.hero { background: radial-gradient(1200px 500px at 80% -10%, #FFF1DC 0, transparent 60%), radial-gradient(900px 400px at 0% 100%, #E9F8F3 0, transparent 60%); }
.hero-in { display: grid; grid-template-columns: 1.1fr .9fr; gap: 40px; align-items: center; padding-top: 56px; padding-bottom: 56px; }
.hero h1 { font-size: 52px; margin: 16px 0 14px; }
.hl { color: var(--brand); }
.lead { font-size: 18px; color: var(--body); max-width: 560px; }
.search { display: flex; align-items: center; gap: 10px; background: #fff; border: 1.5px solid var(--line); border-radius: 999px; padding: 6px 6px 6px 18px; max-width: 560px; box-shadow: var(--shadow); margin-top: 20px; }
.search input { border: 0; outline: none; padding: 8px 0; background: transparent; min-width: 0; }
.hero-art { position: relative; padding: 30px 10px; }
.board { background: #fff; border-radius: 26px; border: 1px solid var(--line); box-shadow: 0 30px 60px rgba(58, 42, 32, .12); padding: 26px; }
.eq { font-size: 20px; font-weight: 800; margin: 18px 0; }
.steps div { display: flex; gap: 10px; align-items: center; padding: 10px 0; border-top: 1px dashed var(--line); }
.steps i { width: 26px; height: 26px; border-radius: 99px; background: var(--student-s); color: var(--student-b); font-style: normal; font-weight: 900; display: flex; align-items: center; justify-content: center; flex: none; }
.ans { margin-top: 12px; padding: 12px 16px; border-radius: 14px; background: var(--cta-s); font-weight: 800; }
.float { position: absolute; display: flex; gap: 10px; align-items: center; padding: 12px 16px; }
.float div { display: flex; flex-direction: column; line-height: 1.2; }
.f1 { top: 0; right: -10px; color: var(--cta-t); }
.f2 { bottom: -6px; left: -16px; }
.feat h3 { margin-top: 14px; }
.book { display: flex; gap: 14px; align-items: center; }
.cover { width: 56px; height: 72px; border-radius: 10px; color: #fff; display: flex; flex-direction: column; align-items: center; justify-content: center; flex: none; line-height: 1; }
.cover b { font-size: 24px; font-weight: 900; } .cover span { font-size: 11px; font-weight: 800; }
.arena { display: flex; gap: 30px; align-items: center; background: linear-gradient(120deg, #FFF4D6, #FFFDF6); border-color: #FBE3A8; padding: 36px; }
.tiers { display: grid; grid-template-columns: repeat(2, auto); gap: 10px; }
.ul { list-style: none; padding: 0; margin: 10px 0 0; } .ul li { display: flex; gap: 8px; align-items: center; padding: 4px 0; color: var(--body); }
.ul svg { color: var(--role-t); }
@media (max-width: 1100px) { .hero-in { grid-template-columns: 1fr; } .hero h1 { font-size: 40px; } }
@media (max-width: 700px) { .hero h1 { font-size: 32px; } .hero-in { padding-top: 32px; padding-bottom: 32px; } .arena { padding: 22px; } }
</style>
