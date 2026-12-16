const historyKey = 'nova-viewed-products'
const limit = 200

export function useViewedProducts() {
  const ids = useState<string[]>('viewed-products', () => [])

  function restore() {
    try {
      const saved: unknown = JSON.parse(localStorage.getItem(historyKey) || '[]')
      ids.value = Array.isArray(saved)
        ? saved.filter((id): id is string => typeof id === 'string').slice(0, limit)
        : []
    } catch {
      // Keep in-memory history when the browser blocks storage.
    }
  }

  function remember(id: string) {
    restore()
    const alreadySeen = ids.value.includes(id)
    ids.value = [id, ...ids.value.filter((other) => other !== id)].slice(0, limit)
    persist()
    return alreadySeen
  }

  function persist() {
    try {
      localStorage.setItem(historyKey, JSON.stringify(ids.value))
    } catch {
      // Shopping still works with in-memory history.
    }
  }

  function remove(id?: string) {
    restore()
    ids.value = id ? ids.value.filter((other) => other !== id) : []
    persist()
  }

  function sync(event: StorageEvent) {
    if (event.key === historyKey || event.key === null) restore()
  }

  return { ids, remember, restore, sync, remove }
}
