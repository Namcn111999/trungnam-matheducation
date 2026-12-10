export function useToast() {
  const items = useState<{ id: number; text: string; kind: string }[]>('toasts', () => [])
  function show(text: string, kind: 'info' | 'ok' | 'bad' = 'info') {
    const id = Date.now() + Math.random()
    items.value.push({ id, text, kind })
    setTimeout(() => { items.value = items.value.filter((t) => t.id !== id) }, 3200)
  }
  return { items, show, ok: (t: string) => show(t, 'ok'), bad: (t: string) => show(t, 'bad') }
}
