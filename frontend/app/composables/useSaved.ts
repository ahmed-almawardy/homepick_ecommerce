export function useSaved() {
  const saved = useState<string[]>('saved-products', () => [])
  const ready = useState('saved-loaded', () => false)
  onMounted(() => {
    if (ready.value) return
    try {
      const raw = JSON.parse(localStorage.getItem('nova-saved') || '[]')
      if (Array.isArray(raw)) saved.value = raw.filter((x) => typeof x === 'string')
    } catch {
      /* storage disabled */
    }
    ready.value = true
  })
  function toggle(slug: string) {
    saved.value = saved.value.includes(slug) ? saved.value.filter((x) => x !== slug) : [slug, ...saved.value]
    try {
      localStorage.setItem('nova-saved', JSON.stringify(saved.value))
    } catch {
      /* session only */
    }
  }
  return { saved, ready, toggle }
}
