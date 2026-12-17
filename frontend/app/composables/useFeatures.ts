/** Storefront features the admin can show or hide (Admin → Features). Missing or failing = hidden. */
export function useFeatures() {
  const api = useStoreApi()
  return useAsyncData<Record<string, boolean>>(
    'store-features',
    () => api<Record<string, boolean>>('/features').catch(() => ({})),
    { default: () => ({}) },
  )
}
