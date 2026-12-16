<script setup lang="ts">
const { t, locale, localePath } = useLocale()
const route = useRoute()
const storeApi = useStoreApi()
const demo = useRuntimeConfig().public.demoCatalog
const search = ref(String(route.query.q || ''))
watch(
  () => route.query.q,
  (q) => {
    search.value = String(q || '')
  },
)
const selectedCategory = computed(() => String(route.query.category || ''))
const queryKey = computed(
  () =>
    `products-${route.query.offer}-${locale.value}-${route.query.q || ''}-${route.query.category || ''}-${route.query.page || 1}`,
)
const { data } = await useAsyncData(queryKey, () =>
  storeApi<{ items: any[]; total: number }>('/products', {
    query: {
      q: route.query.q,
      category: route.query.category,
      featured: route.query.offer ? true : undefined,
      page: route.query.page || 1,
      page_size: 24,
    },
  }).catch(() => null),
)
const filtered = computed(() =>
  demo
    ? samples
        .filter((p) => !route.query.offer || p.featured !== false)
        .filter((p) => !selectedCategory.value || p.category === selectedCategory.value)
        .filter(
          (p) =>
            !route.query.q ||
            [p.name, p.sku, p.description]
              .join(' ')
              .toLowerCase()
              .includes(String(route.query.q).trim().toLowerCase()),
        )
    : [],
)
const total = computed(() => data.value?.total ?? filtered.value.length)
const products = computed(() => {
  const start = (Number(route.query.page || 1) - 1) * 24
  return data.value?.items ?? filtered.value.slice(start, start + 24)
})
const categoryKeys: Record<string, string> = {
  'Water Heaters': 'menu.waterHeaters',
  Cookers: 'nav.cookers',
  'Cooling Appliances': 'nav.cooling',
  'Small Home Appliances': 'nav.smallAppliances',
  'Washing Machines': 'nav.washingMachines',
  Televisions: 'nav.televisions',
  'Air Conditioners': 'nav.airConditioners',
}
const title = computed(() =>
  selectedCategory.value
    ? t(categoryKeys[selectedCategory.value] || 'productsPage.shop')
    : route.query.q
      ? `${locale.value === 'ar' ? 'بحث عن' : 'Search'}: ${route.query.q}`
      : route.query.offer
        ? t('productsPage.special')
        : t('productsPage.allTitle'),
)
useHead(() => ({ title: title.value + ' | Nova Home' }))
const rooms: Record<string, string> = {
  'Washing Machines': 'washing-machine',
  'Cooling Appliances': 'refrigerator',
  Cookers: 'gas-cooker',
  Televisions: 'television',
  'Small Home Appliances': 'espresso-machine',
  'Air Conditioners': 'air-conditioner',
}
const categories = [
  ['Cookers', 'nav.cookers'],
  ['Cooling Appliances', 'nav.cooling'],
  ['Small Home Appliances', 'nav.smallAppliances'],
  ['Washing Machines', 'nav.washingMachines'],
  ['Televisions', 'nav.televisions'],
  ['Air Conditioners', 'nav.airConditioners'],
  ['Water Heaters', 'menu.waterHeaters'],
] as const
function applySearch() {
  navigateTo({
    path: localePath('/products'),
    query: {
      ...(search.value ? { q: search.value } : {}),
      ...(selectedCategory.value ? { category: selectedCategory.value } : {}),
    },
  })
}
</script>

<template>
  <section class="page-hero shop-shelf">
    <img
      v-if="selectedCategory !== 'Water Heaters'"
      alt=""
      :src="'/images/rooms/' + (rooms[selectedCategory] || 'gas-cooker') + '.webp'"
    />
    <div class="container">
      <div class="breadcrumbs">
        <NuxtLink :to="localePath('/')">{{ t('productsPage.home') }}</NuxtLink><span>/</span
        ><span>{{ t('productsPage.shop') }}</span>
      </div>
      <span class="eyebrow">{{ t('productsPage.eyebrow') }}</span>
      <h1>{{ title }}</h1>
      <p>{{ t('productsPage.intro') }}</p>
    </div>
  </section>
  <section class="section container listing-layout">
    <aside class="filter-panel">
      <h3>{{ t('productsPage.browse') }}</h3>
      <NuxtLink :class="{ active: !selectedCategory }" :to="localePath('/products')">{{
        t('productsPage.all')
      }}</NuxtLink><NuxtLink
        v-for="[category, key] in categories"
        :key="category"
        :to="{ path: localePath('/products'), query: { category } }"
        :class="{ active: category === selectedCategory }"
        >{{ t(key) }}</NuxtLink
      >
    </aside>
    <div class="listing-main" id="results">
      <div class="listing-toolbar">
        <span>{{ total }} {{ locale === 'ar' ? 'منتج' : 'products' }}</span>
        <form class="listing-search" @submit.prevent="applySearch">
          <input v-model="search" :placeholder="t('productsPage.search')" /><button>
            {{ t('productsPage.searchButton') }}
          </button>
        </form>
      </div>
      <div v-if="!data && !demo" role="alert">{{ t('studio.offline') }}</div>
      <div v-else-if="products.length" class="product-grid">
        <ProductCard v-for="product in products" :key="product.id" :product="product" />
      </div>
      <div v-else class="empty-state">
        <span>⌕</span>
        <h2>{{ t('productsPage.none') }}</h2>
        <p>{{ t('productsPage.noneText') }}</p>
        <NuxtLink :to="localePath('/products')" class="btn btn-primary">{{
          t('productsPage.clear')
        }}</NuxtLink>
      </div>
      <div class="page-links" v-if="total > 24">
        <NuxtLink
          v-if="Number(route.query.page) > 1"
          :to="{ query: { ...route.query, page: Number(route.query.page) - 1 } }"
          >{{ t('studio.prev') }}</NuxtLink
        >
        <NuxtLink
          v-if="Number(route.query.page || 1) * 24 < total"
          :to="{ query: { ...route.query, page: Number(route.query.page || 1) + 1 } }"
          >{{ t('studio.next') }}</NuxtLink
        >
      </div>
    </div>
  </section>
</template>
