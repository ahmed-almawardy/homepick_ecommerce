<script setup lang="ts">
import { X, Plus, ArrowUpRight, Scale } from '@lucide/vue'
import { resolveSelectedVariant } from '~/composables/productVariantCore'
import { fallbackProducts, demoSpecs, type ProductDetail } from '~/utils/catalog'
const { t, localePath, locale } = useLocale()
useHead(() => ({ title: t('compare.title') + ' | Homepick' }))
const { choices, ready, select, toggle, clear, visible, contains } = useCompare()
const demo = useRuntimeConfig().public.demoCatalog
const api = useStoreApi()
const details = ref<Record<string, ProductDetail | null>>({})
const differences = ref(false)
const picking = ref(false)
const search = ref('')
const list = ref<ProductDetail[]>([])
const offline = ref(false)
const loading = ref(false)
const searchInput = ref<HTMLInputElement>()
const showPicker = computed(() => ready.value && (choices.value.length < 2 || picking.value))
onMounted(() => {
  visible.value = false
})
watch(
  [ready, () => choices.value.map((c) => c.slug)],
  async () => {
    if (!ready.value) return
    await Promise.all(
      choices.value.map(async ({ slug }) => {
        if (Object.hasOwn(details.value, slug)) return
        const item = await api<ProductDetail>('/products/' + encodeURIComponent(slug)).catch((e) =>
          demo && (!e.response || e.response.status >= 500) ? fallbackProducts[slug] : null,
        )
        details.value[slug] = item || null
      }),
    )
  },
  { immediate: true },
)
watch(
  [showPicker, search],
  ([open, q], _, cleanup) => {
    if (!open) return
    let active = true
    loading.value = true
    const timer = setTimeout(
      async () => {
        const response = await api<{ items: ProductDetail[] }>('/products', {
          query: { page_size: 60, q: q.trim() || undefined },
        }).catch(() => null)
        if (!active) return
        offline.value = !response && !demo
        list.value =
          response?.items ??
          (demo
            ? samples.filter((p) => (p.name + ' ' + p.sku).toLowerCase().includes(q.trim().toLowerCase()))
            : [])
        loading.value = false
      },
      q ? 220 : 0,
    )
    cleanup(() => {
      active = false
      clearTimeout(timer)
    })
  },
  { immediate: true },
)
const suggestions = computed(() =>
  list.value
    .filter((p) => !contains(p.slug))
    .sort(
      (a, b) =>
        Number(b.category === columns.value[0]?.p?.category) -
        Number(a.category === columns.value[0]?.p?.category),
    ),
)
function add(slug: string) {
  toggle(slug, undefined, false)
  search.value = ''
  picking.value = false
}
function pick() {
  picking.value = true
  nextTick(() => searchInput.value?.focus())
}
const money = (val: number | string) => Number(val).toLocaleString('en-EG') + ' EGP'
const columns = computed(() =>
  choices.value.map((c) => {
    const p = details.value[c.slug]
    const variants = p?.variants?.filter((v) => v.is_active !== false) || []
    const v = resolveSelectedVariant(variants, c.variantId)
    const attributes: Record<string, string> = p
      ? {
          [t('compare.stock')]: String(v?.stock_qty ?? p.stock_qty),
          [t('compare.brand')]: p.brand || '—',
          [t('compare.category')]: p.category,
          ...demoSpecs(p),
          ...p.specifications,
          ...v?.attributes,
          [t('compare.code')]: v?.sku || p.sku,
          [t('compare.description')]: v?.description || p.description,
        }
      : {}
    return { slug: c.slug, p, v, variants, attributes }
  }),
)
const rows = computed(() =>
  Array.from(new Set(columns.value.flatMap((c) => Object.keys(c.attributes))))
    .map((key) => ({ key, values: columns.value.map((c) => c.attributes[key] || '—') }))
    .filter((r) => !differences.value || columns.value.length < 2 || new Set(r.values).size > 1),
)
const labels: Record<string, string> = {
  Capacity: 'السعة',
  Warranty: 'الضمان',
  Feature: 'المزايا',
  'Pump pressure': 'ضغط المضخة',
  'Noise level': 'مستوى الضوضاء',
  'Spin speed': 'سرعة الدوران',
  Finish: 'اللون',
  'Fuel type': 'نوع الوقود',
  Burners: 'الشعلات',
  'Refresh rate': 'معدل التحديث',
  Mode: 'الوضع',
  Power: 'القدرة',
  Bundle: 'الباقة',
}
</script>
<template>
  <section class="container comparison">
    <div class="edit-title">
      <h1>{{ t('compare.title') }}</h1>
      <button v-if="choices.length" class="clear-compare" @click="clear()">{{ t('compare.clear') }}</button>
    </div>
    <div v-if="showPicker" class="choice-picker">
      <div>
        <label for="compare-search">{{ t('compare.prompt') }}</label>
        <button v-if="choices.length >= 2" :aria-label="t('compare.close')" @click="picking = false">
          <X :size="20" />
        </button>
      </div>
      <input
        id="compare-search"
        ref="searchInput"
        v-model="search"
        type="search"
        :placeholder="t('nav.search')"
      />
      <HomepickLoader v-if="loading" size="inline" :label="t('compare.loading')" />
      <div v-else-if="!suggestions.length">{{ t(offline ? 'studio.offline' : 'productsPage.none') }}</div>
      <div v-else class="suggestions">
        <button v-for="p in suggestions" :key="p.slug" @click="add(p.slug)">
          <img :src="p.image_url" alt="" loading="lazy" />{{ p.name }}<Plus :size="17" />
        </button>
      </div>
    </div>
    <div v-if="choices.length >= 2" class="compare-controls">
      <label><input type="checkbox" v-model="differences" /> {{ t('compare.filter') }}</label>
      <button class="primary-pill" @click="pick"><Plus :size="17" />{{ t('compare.add') }}</button>
    </div>
    <div v-if="columns.length" class="compare-scroll" tabindex="0" :aria-label="t('compare.title')">
      <table>
        <thead>
          <tr>
            <th scope="col"><Scale :size="25" /><br />{{ t('compare.details') }}</th>
            <th v-for="{ slug, p, v, variants } in columns" :key="slug" scope="col">
              <button
                class="compare-remove"
                :aria-label="t('compare.remove') + ' ' + (p?.name || slug)"
                @click="toggle(slug, undefined, false)"
              >
                <X :size="17" />
              </button>
              <template v-if="p">
                <NuxtLink :to="{ path: localePath('/products/' + slug), query: { variant: v?.id } }"
                  ><img :src="v?.image_url || p.image_url" alt="" />{{ p.name }} <ArrowUpRight :size="16"
                /></NuxtLink>
                <select
                  v-if="v"
                  :value="v.id"
                  :aria-label="p.name"
                  @change="select(slug, ($event.target as HTMLSelectElement).value)"
                >
                  <option v-for="opt in variants" :key="opt.id" :value="opt.id">{{ opt.title }}</option>
                </select>
                <b>{{ money(v?.price ?? p.price) }}</b>
              </template>
              <span v-else-if="p === null">{{ t('studio.unavailable') }}</span>
              <HomepickLoader v-else size="inline" :label="t('compare.loading')" />
            </th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in rows" :key="row.key">
            <th scope="row">{{ locale === 'ar' ? labels[row.key] || row.key : row.key }}</th>
            <td v-for="(value, i) in row.values" :key="i" dir="auto">{{ value }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
