// Trung Nam - Math Education — Nuxt 3 SSR (SEO) + SPA cho khu vực đăng nhập
export default defineNuxtConfig({
  compatibilityDate: '2024-11-01',
  devtools: { enabled: false },
  css: ['katex/dist/katex.min.css', '~/assets/main.css'],
  runtimeConfig: {
    apiInternal: process.env.NUXT_API_INTERNAL || 'http://localhost:8000', // SSR gọi thẳng API trong mạng nội bộ
    public: {
      apiBase: process.env.NUXT_PUBLIC_API_BASE || 'http://localhost:8000',
      siteUrl: process.env.NUXT_PUBLIC_SITE_URL || 'http://localhost:3000',
      siteName: 'Trung Nam - Math Education',
    },
  },
  app: {
    head: {
      htmlAttrs: { lang: 'vi' },
      titleTemplate: '%s · Trung Nam Math',
      meta: [
        { name: 'viewport', content: 'width=device-width, initial-scale=1' },
        { name: 'theme-color', content: '#A0653A' },
        { name: 'description', content: 'Học Toán lớp 1–12 cùng Trung Nam: khoá học video, giải bài tập SGK, đề thi, đấu trường Toán và lớp học trực tuyến.' },
        { property: 'og:site_name', content: 'Trung Nam - Math Education' },
        { property: 'og:type', content: 'website' },
      ],
      link: [
        { rel: 'icon', type: 'image/svg+xml', href: '/logo.svg' },
        { rel: 'preconnect', href: 'https://fonts.googleapis.com' },
        { rel: 'preconnect', href: 'https://fonts.gstatic.com', crossorigin: '' },
        { rel: 'stylesheet', href: 'https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700;800;900&display=swap' },
      ],
    },
  },
  // Trang công khai: render sẵn + cache (chịu tải cao, SEO tốt). Khu vực cá nhân: chỉ chạy trên trình duyệt.
  routeRules: {
    '/': { swr: 300 },
    '/khoa-hoc/**': { swr: 300 },
    '/tai-lieu/**': { swr: 300 },
    '/giai-bai-tap/**': { swr: 600 },
    '/lop-*/**': { swr: 600 },
    '/bang-gia': { swr: 600 },
    '/hoc-sinh/**': { ssr: false },
    '/phu-huynh/**': { ssr: false },
    '/giao-vien/**': { ssr: false },
    '/quan-tri/**': { ssr: false },
    '/thanh-toan': { ssr: false },
    '/don-hang/**': { ssr: false },
    '/dau-truong/tran': { ssr: false },
    '/phong/**': { ssr: false },
    '/hoi-dap/**': { ssr: false },
    '/hoi-dap': { ssr: false },
  },
  nitro: { compressPublicAssets: true },
  experimental: { payloadExtraction: true },
})
