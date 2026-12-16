<script setup lang="ts">
import { exampleRows, type Recommendations, type Suggestion } from '~/utils/recommendations'

const props = defineProps<{ product: Suggestion }>()
const { ids } = useViewedProducts()
const { t } = useLocale()
const api = useStoreApi()
const demo = computed(() => props.product.id.startsWith('demo-'))
const rows = shallowRef<Recommendations>()
const failed = ref(false)
const retry = ref(0)
const recent = computed(() =>
  ids.value.filter((id) => id !== props.product.id && id.startsWith('demo-') === demo.value).slice(0, 12),
)
onMounted(() => {
  watch(
    [() => recent.value.join(','), retry],
    async (_, __, cleanup) => {
      failed.value = false
      if (demo.value) {
        rows.value = exampleRows(props.product, recent.value)
        return
      }
      const controller = new AbortController()
      cleanup(() => controller.abort())
      try {
        const result = await api<Recommendations>(
          '/products/' + encodeURIComponent(props.product.slug) + '/recommendations',
          {
            method: 'POST',
            body: { ids: recent.value },
            signal: controller.signal,
          },
        )
        if (!controller.signal.aborted) rows.value = result
      } catch {
        if (!controller.signal.aborted) failed.value = true
      }
    },
    { immediate: true },
  )
})
</script>

<template>
  <div class="product-suggestions">
    <button v-if="failed" class="primary-pill" @click="retry++">{{ t('discovery.retry') }}</button>
    <template v-else-if="rows">
      <RecommendationRow kind="related" :products="rows.related" />
      <RecommendationRow
        kind="alsoViewed"
        :products="rows.also_viewed"
        :note="demo ? t('discovery.examples') : rows.fallback ? t('discovery.fallback') : undefined"
      />
    </template>
  </div>
</template>
<style scoped>
.product-suggestions {
  margin-top: 42px;
}
</style>
