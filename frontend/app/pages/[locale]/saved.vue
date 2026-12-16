<script setup lang="ts">
const { saved, ready, toggle } = useSaved()
const { t, localePath } = useLocale()
const api = useStoreApi()
const demo = useRuntimeConfig().public.demoCatalog
const records = ref<Record<string, any>>({})
watch(
  [ready, saved],
  async () => {
    for (const slug of saved.value) {
      if (!records.value[slug]) {
        const result = await api<any>('/products/' + encodeURIComponent(slug)).catch((error) =>
          demo && (!error.response || error.response.status >= 500) ? fallbackProducts[slug] : null,
        )
        records.value[slug] = result ? { ...result, has_variants: !!result.variants?.length } : null
      }
    }
  },
  { immediate: true },
)
</script>
<template>
  <section class="container section">
    <div class="edit-title">
      <h1>{{ t('studio.saved') }}</h1>
      <NuxtLink :to="localePath('/products')">{{ t('nav.shopAll') }}</NuxtLink>
    </div>
    <div class="product-grid" v-if="saved.length">
      <template v-for="slug in saved" :key="slug">
        <ProductCard v-if="records[slug]" :product="records[slug]" />
        <button v-else-if="records[slug] === null" class="btn" @click="toggle(slug)">
          {{ t('studio.unavailable') }} · {{ t('studio.remove') }}
        </button>
      </template>
    </div>
    <p v-else-if="ready">{{ t('studio.empty') }}</p>
  </section>
</template>
