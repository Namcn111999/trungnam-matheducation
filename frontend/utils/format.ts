export const money = (n?: number | null) => (n === 0 ? 'Miễn phí' : n == null ? '' : n.toLocaleString('vi-VN') + 'đ')
export const vnd = (n?: number | null) => (n ?? 0).toLocaleString('vi-VN') + 'đ'
export const dateVN = (s?: string | null) => (s ? new Date(s).toLocaleDateString('vi-VN') : '')
export const dateTimeVN = (s?: string | null) =>
  s ? new Date(s).toLocaleString('vi-VN', { hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit', year: 'numeric' }) : ''
export const initials = (name?: string) => (name || '?').trim().split(/\s+/).slice(-1)[0].slice(0, 1).toUpperCase()
export const ago = (s?: string | null) => {
  if (!s) return ''
  const diff = (Date.now() - new Date(s).getTime()) / 1000
  if (diff < 60) return 'vừa xong'
  if (diff < 3600) return `${Math.floor(diff / 60)} phút trước`
  if (diff < 86400) return `${Math.floor(diff / 3600)} giờ trước`
  if (diff < 86400 * 30) return `${Math.floor(diff / 86400)} ngày trước`
  return dateVN(s)
}
export const duration = (sec?: number) => {
  if (!sec) return ''
  const m = Math.floor(sec / 60), s = sec % 60
  return `${m}:${String(s).padStart(2, '0')}`
}
export const GRADES = Array.from({ length: 12 }, (_, i) => i + 1)
export const LEVEL: Record<string, string> = { easy: 'Nhận biết', medium: 'Thông hiểu', hard: 'Vận dụng', expert: 'Vận dụng cao' }
export const ACCESS: Record<string, string> = { free: 'Miễn phí', login: 'Thành viên', pro: 'Pro', paid: 'Trả phí' }
