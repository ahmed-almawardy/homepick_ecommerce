<script setup lang="ts">
import { ArrowRight } from '@lucide/vue'
const { t, localePath } = useLocale()
const categories = [
  ['cooling', 'Cooling Appliances', 'refrigerator'],
  ['washing', 'Washing Machines', 'washing-machine'],
  ['cookers', 'Cookers', 'gas-cooker'],
  ['air', 'Air Conditioners', 'air-conditioner'],
  ['televisions', 'Televisions', 'television'],
  ['small', 'Small Home Appliances', 'espresso-machine'],
] as const
const demo = useRuntimeConfig().public.demoCatalog
const storeApi = useStoreApi()
const { data } = await useAsyncData('home-featured-products', () =>
  storeApi<{ items: any[] }>('/products?page=1&page_size=8&featured=true').catch(() => null),
)
const products = computed(
  () => data.value?.items ?? (demo ? samples.filter((p) => p.featured !== false).slice(0, 8) : []),
)
</script>

<template>
  <div>
    <FeaturedOffersCarousel />
    <div class="container home-layout">
      <section id="categories" class="edit-section">
        <div class="edit-title">
          <h2>{{ t('home.categoryTitle') }}</h2>
          <NuxtLink :to="localePath('/products')">{{ t('studio.all') }} <ArrowRight :size="18" /></NuxtLink>
        </div>
        <div class="edit-grid">
          <NuxtLink
            v-for="[key, category, image] in categories"
            :key="key"
            :to="{ path: localePath('/products'), query: { category } }"
            class="edit-item"
          >
            <img :src="'/images/rooms/' + image + '.webp'" width="152" height="152" alt="" />
            <b>{{ t('home.categories.' + key) }}</b><ArrowRight :size="17" />
          </NuxtLink>
        </div>
      </section>
      <section v-if="products.length" class="edit-section">
        <div class="edit-title">
          <h2>{{ t('home.featuredProducts') }}</h2>
          <NuxtLink :to="localePath('/products')">{{ t('studio.all') }} <ArrowRight :size="18" /></NuxtLink>
        </div>
        <div class="product-grid">
          <ProductCard v-for="product in products" :key="product.id" :product="product" />
        </div>
      </section>
      <p v-else-if="!data" role="alert">{{ t('studio.offline') }}</p>
    </div>
  </div>
</template>
