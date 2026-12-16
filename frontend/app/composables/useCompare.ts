type Choice = { slug: string; variantId?: string }
export function useCompare() {
  const choices = useState<Choice[]>('comparison', () => [])
  const ready = useState('comparison-ready', () => false)
  const visible = useState('comparison-notice', () => false)
  const key = 'nova-compare-v2'
  onMounted(() => {
    if (ready.value) return
    try {
      const raw = JSON.parse(localStorage.getItem(key) || '[]')
      if (Array.isArray(raw))
        choices.value = raw.filter((x) => typeof x?.slug === 'string' && /^[\w-]+$/.test(x.slug))
    } catch {
      /* session only */
    }
    ready.value = true
  })
  function save(items: Choice[]) {
    choices.value = items
    try {
      localStorage.setItem(key, JSON.stringify(items))
    } catch {
      /* session only */
    }
  }
  const contains = (slug: string) => choices.value.some((c) => c.slug === slug)
  function toggle(slug: string, variantId?: string, notice = true) {
    const remove = contains(slug)
    save(remove ? choices.value.filter((c) => c.slug !== slug) : [...choices.value, { slug, variantId }])
    visible.value = notice && choices.value.length > 0
  }
  function select(slug: string, variantId: string) {
    if (contains(slug)) save(choices.value.map((c) => (c.slug === slug ? { slug, variantId } : c)))
  }
  return { choices, ready, visible, toggle, select, contains, clear: () => save([]) }
}
