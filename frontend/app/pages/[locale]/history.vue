<script setup lang="ts">
import { X } from '@lucide/vue'
import type { Suggestion } from '~/utils/recommendations'
import { samples } from '~/utils/catalog'

const { t, localePath } = useLocale()
const { ids, remove } = useViewedProducts()
const demo = useRuntimeConfig().public.demoCatalog
const api = useStoreApi()
const records = shallowRef<Suggestion[]>([])
const retry = ref(0)
const loading = ref(true)
const failed = ref(false)
useHead(() => ({ title: t('discovery.history') + ' | Nova Home' }))
function clearAll() {
  if (window.confirm(t('discovery.confirm'))) remove()
}
onMounted(() => {
  watch(
    [ids, retry],
    async ([current], _, cleanup) => {
      const controller = new AbortController()
      cleanup(() => controller.abort())
      failed.value = false
      loading.value = true
      const live = current.filter((id) => !id.startsWith('demo-'))
      try {
        const products = live.length
          ? await api<Suggestion[]>('/products/history', {
              method: 'POST',
              body: { ids: live },
              signal: controller.signal,
            })
          : []
        if (controller.signal.aborted) return
        const available = new Map<string, Suggestion>()
        if (demo) for (const p of samples) available.set(p.id, p)
        for (const p of products) available.set(p.id, p)
        records.value = current.flatMap((id) => available.get(id) ?? [])
      } catch {
        if (!controller.signal.aborted) failed.value = true
      } finally {
        if (!controller.signal.aborted) loading.value = false
      }
    },
    { immediate: true },
  )
})
</script>
<template>
  <section class="container section history">
    <header>
      <div>
        <h1>{{ t('discovery.history') }}</h1>
        <p>{{ t('discovery.historyNote') }}</p>
      </div>
      <button v-if="ids.length" class="clear" @click="clearAll">{{ t('discovery.clear') }}</button>
    </header>
    <button v-if="failed" class="primary-pill" @click="retry++">{{ t('discovery.retry') }}</button>
    <div v-else-if="records.length" class="product-grid">
      <div v-for="p in records" :key="p.id" class="record">
        <ProductCard :product="p" />
        <button
          class="remove"
          :aria-label="t('discovery.remove', { product: p.name })"
          :title="t('discovery.remove', { product: p.name })"
          @click="remove(p.id)"
        >
          <X :size="16" />
        </button>
      </div>
    </div>
    <p v-else-if="loading" role="status">{{ t('common.loading') }}</p>
    <div v-else class="empty-state">
      <p>{{ t('discovery.empty') }}</p>
      <NuxtLink :to="localePath('/products')" class="primary-pill">{{ t('nav.shopAll') }}</NuxtLink>
    </div>
  </section>
</template>
<style scoped>
.history {
  min-height: 55vh;
}
header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 14px;
  padding-bottom: 26px;
  margin-bottom: 28px;
  border-bottom: 1px solid var(--line);
}
h1 {
  font-size: clamp(28px, 3.2vw, 44px);
  margin: 0;
  color: var(--forest);
}
header p {
  font-size: 14px;
  color: var(--muted);
  margin: 6px 0 0;
}
.clear {
  color: var(--forest);
  text-decoration: underline;
  text-underline-offset: 4px;
  font-weight: 700;
}
.record {
  position: relative;
  min-width: 0;
}
.remove {
  background: white;
  color: var(--forest);
  border-radius: 50%;
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  border: 1px solid var(--line);
  position: absolute;
  top: 54px;
  right: 12px;
  z-index: 5;
}
.remove:hover {
  background: var(--lime);
}
@media (max-width: 760px) {
  .remove {
    top: 43px;
    right: 6px;
    width: 29px;
    height: 29px;
  }
}
</style>
