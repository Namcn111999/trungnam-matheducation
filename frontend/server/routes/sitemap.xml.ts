// sitemap.xml: trang tĩnh + lớp + sách + toàn bộ lời giải + khoá học + tài liệu (cache 1 giờ)
export default defineCachedEventHandler(async (event) => {
  const cfg = useRuntimeConfig()
  const api = cfg.apiInternal + '/api/v1'
  const site = cfg.public.siteUrl
  const urls: string[] = ['/', '/giai-bai-tap', '/khoa-hoc', '/tai-lieu', '/de-thi', '/dau-truong', '/bang-gia', ...Array.from({ length: 12 }, (_, i) => `/lop-${i + 1}`)]
  const safe = async <T>(p: string, fb: T): Promise<T> => { try { return await $fetch<T>(api + p) } catch { return fb } }
  const books = await safe<any[]>('/books', [])
  urls.push(...books.map((b) => '/' + b.path))
  urls.push(...(await safe<string[]>('/sitemap/solutions', [])))
  urls.push(...(await safe<any>('/courses?size=100', { items: [] })).items.map((c: any) => `/khoa-hoc/${c.slug}`))
  urls.push(...(await safe<any>('/documents?size=100', { items: [] })).items.map((d: any) => `/tai-lieu/${d.slug}`))
  setHeader(event, 'content-type', 'application/xml; charset=utf-8')
  const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;')
  return `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.map((u) => `<url><loc>${esc(site + u)}</loc></url>`).join('\n')}\n</urlset>`
}, { maxAge: 3600 })
