<script setup lang="ts">
import {
  buildProductGallery,
  clampOrderQuantity,
  maximumOrderQuantity,
  resolveSelectedVariant,
} from '~/composables/productVariantCore'

import { fallbackProducts, type ProductDetail, type ProductVariant } from '~/utils/catalog'
import { Box, Check, ZoomIn, Star } from '@lucide/vue'
import { models } from '~/utils/models'
const demo = useRuntimeConfig().public.demoCatalog
const comparison = useCompare()
const viewer = ref(false)
const { t, locale, localePath } = useLocale()
const route = useRoute()
const router = useRouter()
const storeApi = useStoreApi()
const slug = computed(() => String(route.params.slug))
const { data: product, error: detailError } = await useAsyncData<ProductDetail | null>(
  () => `product-${slug.value}`,
  () =>
    storeApi<ProductDetail>(`/products/${slug.value}`).catch((error) => {
      if (demo && (!error.response || error.response.status >= 500) && fallbackProducts[slug.value])
        return fallbackProducts[slug.value]!
      throw error
    }),
  { watch: [slug] },
)

async function refreshRatings() {
  clearNuxtData((key) => key === 'home-featured-products' || key.startsWith('products-'))
  await refreshNuxtData('product-' + slug.value)
}
const item = computed(() => product.value)
useHead(() => ({ title: item.value ? item.value.name + ' | Nova Home' : t('studio.unavailable') }))
if (!item.value)
  throw createError(
    detailError.value?.statusCode === 404
      ? { statusCode: 404, statusMessage: 'Product not found' }
      : { statusCode: 503, statusMessage: 'Catalog temporarily unavailable' },
  )

const { remember } = useViewedProducts()
const seenBefore = ref(false)
onMounted(() => {
  // Capture the prior visit once, independently of variant and review updates.
  watch(
    () => item.value?.id,
    (id) => {
      if (id) seenBefore.value = remember(id)
    },
    { immediate: true },
  )
})

const activeVariants = computed(() =>
  (item.value?.variants || []).filter((variant) => variant.is_active !== false),
)
const selectedVariantId = ref('')
watch(
  [activeVariants, () => route.query.variant],
  ([variants, queryVariant]) => {
    if (!variants.length) {
      selectedVariantId.value = ''
      return
    }
    const requested = typeof queryVariant === 'string' ? queryVariant : ''
    selectedVariantId.value = variants.some((variant) => variant.id === requested)
      ? requested
      : variants.find((variant) => variant.is_default)?.id || variants[0]!.id
  },
  { immediate: true },
)

const selectedVariant = computed(() => resolveSelectedVariant(activeVariants.value, selectedVariantId.value))
const displayed = computed(() => {
  const variant = selectedVariant.value
  if (!item.value) return null
  if (!variant) return item.value
  return {
    ...item.value,
    sku: variant.sku,
    price: variant.price,
    compare_at_price: variant.compare_at_price,
    stock_qty: variant.stock_qty,
    image_url: tileImage(variant) || item.value.image_url,
    description: variant.description?.trim() || item.value.description,
  }
})

const gallery = computed(() => {
  if (!item.value) return []
  return buildProductGallery(
    selectedVariant.value?.media || [],
    (item.value.images || []).filter(
      (asset) =>
        !activeVariants.value.some((v) => v.id !== selectedVariantId.value && v.image_url === asset.url),
    ),
    selectedVariant.value ? tileImage(selectedVariant.value) : item.value.image_url,
    item.value.name,
  )
})
const activeMediaIndex = ref(0)
const activeMedia = computed(() => gallery.value[activeMediaIndex.value] || gallery.value[0] || null)
watch(
  [selectedVariantId, gallery],
  () => {
    activeMediaIndex.value = 0
  },
  { flush: 'sync' },
)

// Browsing a swatch is temporary. The buy box, cart and URL always use selectedVariant.
const hovered = ref<ProductVariant | null>(null)
const focused = ref<ProductVariant | null>(null)
const preview = computed(() => hovered.value || focused.value)
const previewChoice = computed(() => preview.value || selectedVariant.value)
const colorChoices = computed(
  () =>
    activeVariants.value.every((v) => !!v.color_name) &&
    new Set(activeVariants.value.map((v) => v.color_name)).size > 1,
)
const photoView = ref<{ open: () => void }>()
function tileImage(v: ProductVariant) {
  return (
    v.image_url ||
    v.media
      ?.filter((asset) => asset.type === 'image' && asset.url)
      .sort((a, b) => (a.sort_order ?? 0) - (b.sort_order ?? 0))[0]?.url ||
    item.value?.image_url
  )
}
const shownMedia = computed(() => {
  const v = preview.value
  if (!v || v.id === selectedVariantId.value) return activeMedia.value
  const url = tileImage(v)
  return url ? { type: 'image' as const, url, alt: item.value?.name + ' · ' + v.title } : activeMedia.value
})
function resetPreview() {
  hovered.value = null
  focused.value = null
}
watch([slug, selectedVariantId], resetPreview)
function focusTile(event: FocusEvent, v: ProductVariant) {
  if ((event.currentTarget as HTMLElement).matches(':focus-visible')) focused.value = v
}
function hoverThumb(event: PointerEvent, index: number) {
  if (event.pointerType !== 'touch' && gallery.value[index]?.type === 'image') activeMediaIndex.value = index
}
const quantity = ref(1)
watch(
  () => displayed.value?.stock_qty,
  (stock) => {
    quantity.value = clampOrderQuantity(quantity.value, stock)
  },
)
const maximumQuantity = computed(() => maximumOrderQuantity(displayed.value?.stock_qty))
const cart = useCart()
const productAnalytics = useProductAnalytics()
const cartFeedbackActive = ref(false)
let cartFeedbackTimer: ReturnType<typeof setTimeout> | undefined
const available = computed(() => Number(displayed.value?.stock_qty || 0) > 0)
const savingsPercent = computed(() => {
  const current = Number(displayed.value?.price || 0)
  const old = Number(displayed.value?.compare_at_price || 0)
  return old > current && old > 0 ? Math.round((1 - current / old) * 100) : 0
})
const money = (value: string | number) =>
  new Intl.NumberFormat(locale.value === 'ar' ? 'ar-EG' : 'en-EG', {
    style: 'currency',
    currency: 'EGP',
    maximumFractionDigits: 0,
  }).format(Number(value))
const categoryLabels: Record<string, string> = {
  'Water Heaters': 'menu.waterHeaters',
  Cookers: 'nav.cookers',
  'Cooling Appliances': 'nav.cooling',
  'Small Home Appliances': 'nav.smallAppliances',
  'Washing Machines': 'nav.washingMachines',
  Televisions: 'nav.televisions',
  'Air Conditioners': 'nav.airConditioners',
}
const variantAttributes = computed(() =>
  Object.entries(selectedVariant.value?.attributes || (item.value && demoSpecs(item.value)) || {}),
)

function selectVariant(variant: ProductVariant) {
  resetPreview()
  if (item.value) comparison.select(item.value.slug, variant.id)
  selectedVariantId.value = variant.id
  router.replace({ query: { ...route.query, variant: variant.id } })
  quantity.value = 1
}
function cartProduct() {
  const current = displayed.value!
  return {
    id: current.id,
    slug: current.slug,
    name: current.name,
    category: current.category,
    price: current.price,
    stock_qty: current.stock_qty,
    image_url: activeVariantImage(),
    variant_id: selectedVariant.value?.id || null,
    variant_title: selectedVariant.value?.title || null,
    variant_sku: selectedVariant.value?.sku || null,
    color_name: selectedVariant.value?.color_name || null,
    color_hex: selectedVariant.value?.color_hex || null,
    attributes: selectedVariant.value?.attributes || {},
  }
}
function activeVariantImage() {
  return (
    selectedVariant.value?.image_url ||
    gallery.value.find((media) => media.type === 'image')?.url ||
    displayed.value?.image_url ||
    ''
  )
}
function addToCart(andCheckout = false) {
  if (!available.value || !displayed.value) return
  const added = cart.add(cartProduct(), quantity.value)
  if (!added) return
  productAnalytics.track(item.value!.id, 'add_to_cart', quantity.value)
  if (andCheckout) {
    navigateTo(localePath('/checkout'))
    return
  }
  cartFeedbackActive.value = true
  if (cartFeedbackTimer) clearTimeout(cartFeedbackTimer)
  cartFeedbackTimer = setTimeout(() => {
    cartFeedbackActive.value = false
  }, 1250)
}
watch(
  item,
  (value) => {
    if (value?.id) productAnalytics.track(value.id, 'view')
  },
  { immediate: true },
)
onBeforeUnmount(() => {
  if (cartFeedbackTimer) clearTimeout(cartFeedbackTimer)
})
</script>

<template>
  <section v-if="item && displayed" class="container market-product-page">
    <nav class="market-breadcrumbs" aria-label="Breadcrumb">
      <NuxtLink :to="localePath('/')">{{ locale === 'ar' ? 'الرئيسية' : 'Home' }}</NuxtLink><span>/</span>
      <NuxtLink :to="localePath('/products')">{{ locale === 'ar' ? 'تسوق' : 'Shop' }}</NuxtLink><span>/</span>
      <NuxtLink :to="localePath('/products')">{{
        categoryLabels[item.category] ? t(categoryLabels[item.category]!) : item.category
      }}</NuxtLink><span>/</span>
      <strong>{{ item.name }}</strong>
    </nav>

    <div class="market-product-layout">
      <section class="market-gallery" :aria-label="t('photos.gallery')">
        <div
          v-if="gallery.length > 1"
          class="market-thumbnails"
          role="list"
          :aria-label="locale === 'ar' ? 'صور وفيديوهات المنتج' : 'Product photos and videos'"
        >
          <button
            v-for="(media, index) in gallery"
            :key="`${media.url}-${index}`"
            type="button"
            class="market-thumbnail"
            :class="{ selected: activeMediaIndex === index }"
            :aria-label="
              media.type === 'video' ? `Play product video ${index + 1}` : `View product image ${index + 1}`
            "
            @pointerenter="hoverThumb($event, index)"
            @click="activeMediaIndex = index"
          >
            <img
              v-if="media.type === 'image'"
              :src="media.url"
              :alt="media.alt || item.name"
              loading="lazy"
            />
            <span v-else class="market-video-thumb"><span>▶</span></span>
          </button>
        </div>
        <div class="photo-column">
          <div class="market-media-stage">
            <CompareButton :slug="item.slug" :variant-id="selectedVariantId" /><SaveButton
              :slug="item.slug"
            />
            <button class="inspect" v-if="models[item.slug]" @click="viewer = true">
              <Box :size="17" />{{ t('studio.view') }}
            </button>
            <LazyStudioViewer
              v-if="viewer"
              :product="item"
              :variant-id="selectedVariantId"
              @select="selectVariant"
              @close="viewer = false"
            />
            <ProductLabels :seen="seenBefore" :badge="item.badge" detail />
            <ProductPhoto
              v-if="shownMedia?.type === 'image'"
              ref="photoView"
              :src="shownMedia.url"
              :alt="shownMedia.alt || item.name"
            />
            <video
              v-else-if="activeMedia?.type === 'video'"
              :key="activeMedia.url"
              :src="activeMedia.url"
              controls
              playsinline
              preload="metadata"
              class="market-main-video"
            >
              {{
                locale === 'ar'
                  ? 'المتصفح لا يدعم تشغيل الفيديو.'
                  : 'Your browser does not support video playback.'
              }}
            </video>
            <div v-else class="market-image-empty">
              {{ locale === 'ar' ? 'لا توجد صورة متاحة' : 'No product image available' }}
            </div>
            <small class="market-image-caption">{{ displayed.sku }}</small>
          </div>
          <button
            type="button"
            class="photo-hint"
            v-if="shownMedia?.type === 'image'"
            @click="photoView?.open()"
          >
            <ZoomIn :size="16" /><span class="mouse-hint">{{ t('photos.hover') }}</span
            ><span class="tap-hint">{{ t('photos.tap') }}</span>
          </button>
        </div>
      </section>

      <section class="market-product-info">
        <div class="market-brand-row">
          <span>{{ displayed.brand || item.brand || 'NOVA HOME' }}</span><span
            v-if="displayed.badge"
            class="market-info-badge"
            >{{ displayed.badge }}</span
          >
        </div>
        <h1>{{ item.name }}</h1>
        <div class="product-review-line">
          <a href="#reviews" class="rating-link">
            <b v-if="item.rating_count">{{ item.rating_average?.toFixed(1) }}</b>
            <ReviewStars :value="item.rating_average" />
            <span>{{
              item.rating_count
                ? t(item.rating_count === 1 ? 'reviews.single' : 'reviews.count', {
                    count: item.rating_count,
                  })
                : t('reviews.none')
            }}</span>
          </a>
          <ShareProduct :product="item" />
        </div>
        <div class="market-meta-line">
          <span
            >{{ locale === 'ar' ? 'رقم الموديل' : 'Model' }}: <b>{{ displayed.sku }}</b></span
          >
          <span
            >{{ locale === 'ar' ? 'الفئة' : 'Category' }}: <b>{{ item.category }}</b></span
          >
        </div>
        <div class="market-price-row">
          <strong>{{ money(displayed.price) }}</strong>
          <del v-if="displayed.compare_at_price">{{ money(displayed.compare_at_price) }}</del>
          <span v-if="savingsPercent" class="market-saving">{{
            locale === 'ar' ? `وفر ${savingsPercent}%` : `Save ${savingsPercent}%`
          }}</span>
        </div>
        <p class="market-tax-note">
          {{ locale === 'ar' ? 'السعر شامل الضرائب المطبقة.' : 'All prices include applicable taxes.' }}
        </p>
        <p class="market-description">{{ displayed.description }}</p>

        <section v-if="activeVariants.length" class="market-variant-section">
          <div class="market-variant-heading" id="choice-title">
            <span>{{ t(colorChoices ? 'photos.color' : 'photos.option') }}</span>
            <b>{{ previewChoice?.title }}</b>
          </div>
          <div
            class="market-variant-list"
            role="group"
            aria-labelledby="choice-title"
            @keydown.esc="resetPreview"
          >
            <div v-for="variant in activeVariants" :key="variant.id" class="variant-frame">
              <button
                type="button"
                class="market-variant-option"
                :class="{
                  selected: selectedVariantId === variant.id,
                  unavailable: variant.stock_qty <= 0,
                  previewing: preview?.id === variant.id,
                }"
                :aria-pressed="selectedVariantId === variant.id"
                :aria-disabled="variant.stock_qty <= 0"
                :aria-label="
                  [
                    variant.title,
                    money(variant.price),
                    variant.rating_count
                      ? t('reviews.score', { value: variant.rating_average?.toFixed(1) || 0 })
                      : t('reviews.none'),
                    t(variant.stock_qty <= 0 ? 'photos.sold' : 'photos.stock'),
                  ].join(' · ')
                "
                @pointerenter="$event.pointerType !== 'touch' && (hovered = variant)"
                @pointerleave="hovered = null"
                @pointercancel="hovered = null"
                @focus="focusTile($event, variant)"
                @blur="focused = null"
                @click="variant.stock_qty > 0 && selectVariant(variant)"
              >
                <span class="variant-photo">
                  <img v-if="tileImage(variant)" :src="tileImage(variant)" alt="" draggable="false" />
                  <i v-else-if="variant.color_hex" :style="{ backgroundColor: variant.color_hex }" />
                  <span class="tile-check" v-if="selectedVariantId === variant.id"
                    ><Check :size="12" :stroke-width="3"
                  /></span>
                </span>
                <span class="variant-copy">
                  <span class="tile-name">{{ variant.title }}</span>
                  <strong>{{ money(variant.price) }}</strong>
                  <small>{{
                    variant.stock_qty <= 0
                      ? t('photos.sold')
                      : variant.stock_qty <= 3
                        ? t('photos.low', { count: variant.stock_qty })
                        : t('photos.stock')
                  }}</small>
                </span>
                <span class="option-rating"
                  ><Star :size="13" fill="currentColor" /><b>{{
                    variant.rating_count ? variant.rating_average?.toFixed(1) : '—'
                  }}</b
                  ><span v-if="variant.rating_count">({{ variant.rating_count }})</span></span
                >
              </button>
              <ShareProduct :product="item" :variant="variant" />
            </div>
          </div>
          <div
            v-if="selectedVariant?.color_name && selectedVariant.color_name !== selectedVariant.title"
            class="market-selected-color"
          >
            <span>{{ locale === 'ar' ? 'اللون:' : 'Color:' }}</span><b>{{ selectedVariant.color_name }}</b
            ><i v-if="selectedVariant.color_hex" :style="{ backgroundColor: selectedVariant.color_hex }" />
          </div>
        </section>

        <section v-if="variantAttributes.length" class="market-attributes">
          <h2>{{ locale === 'ar' ? 'مواصفات الاختيار' : 'Selected option details' }}</h2>
          <dl>
            <template v-for="[key, value] in variantAttributes" :key="key"
              ><dt>{{ key }}</dt>
              <dd>{{ value }}</dd></template
            >
          </dl>
        </section>

        <div class="market-benefit-list">
          <div><span>✓</span>{{ locale === 'ar' ? 'دفع إلكتروني آمن' : 'Secure online payment' }}</div>
          <div>
            <span>✓</span
            >{{ locale === 'ar' ? 'خدمة توصيل في جميع أنحاء مصر' : 'Delivery support across Egypt' }}
          </div>
          <div>
            <span>✓</span>{{ locale === 'ar' ? 'دعم العملاء عند الحاجة' : 'Customer care when you need it' }}
          </div>
        </div>
      </section>

      <aside class="market-buybox">
        <div class="market-buybox-price">{{ money(displayed.price) }}</div>
        <del v-if="displayed.compare_at_price" class="market-buybox-old-price">{{
          money(displayed.compare_at_price)
        }}</del>
        <p class="market-buybox-tax">
          {{ locale === 'ar' ? 'شامل الضرائب' : 'All prices include VAT where applicable.' }}
        </p>
        <div class="market-stock" :class="{ 'market-out-of-stock': !available }">
          <span />{{
            available
              ? locale === 'ar'
                ? `متوفر (${displayed.stock_qty})`
                : `In stock · ${displayed.stock_qty} available`
              : locale === 'ar'
                ? 'غير متوفر حالياً'
                : 'Currently unavailable'
          }}
        </div>
        <label class="market-quantity-label"
          >{{ locale === 'ar' ? 'الكمية' : 'Quantity' }}
          <select v-model.number="quantity" :disabled="!available">
            <option v-for="number in maximumQuantity" :key="number" :value="number">{{ number }}</option>
          </select>
        </label>
        <button
          type="button"
          class="market-add-button"
          :class="{ 'market-add-button-added': cartFeedbackActive }"
          :disabled="!available"
          :aria-live="cartFeedbackActive ? 'polite' : undefined"
          @click="addToCart(false)"
        >
          {{
            cartFeedbackActive ? t('productDetail.added') : locale === 'ar' ? 'أضف إلى السلة' : 'Add to cart'
          }}
          <span>{{ cartFeedbackActive ? '✓' : '→' }}</span>
        </button>
        <button type="button" class="market-buy-button" :disabled="!available" @click="addToCart(true)">
          {{ locale === 'ar' ? 'اشترِ الآن' : 'Buy now' }}
        </button>
        <div class="market-delivery-info">
          <b>{{ locale === 'ar' ? 'التوصيل' : 'Delivery' }}</b>
          <p>
            {{
              locale === 'ar'
                ? 'تختلف مواعيد ورسوم التوصيل حسب العنوان.'
                : 'Delivery dates and fees are calculated for your address at checkout.'
            }}
          </p>
        </div>
        <div class="market-seller-info">
          <b>{{ locale === 'ar' ? 'البائع' : 'Sold by' }}</b><span>NOVA HOME</span>
        </div>
        <NuxtLink :to="localePath('/cart')" class="market-cart-link">{{
          locale === 'ar' ? 'عرض سلة التسوق' : 'View shopping cart'
        }}</NuxtLink>
      </aside>
    </div>

    <ProductReviews :key="item.id" :product="item" :variant="selectedVariant" @submitted="refreshRatings" />
    <section class="market-product-description">
      <h2>{{ locale === 'ar' ? 'وصف المنتج' : 'Product description' }}</h2>
      <p>{{ displayed.description }}</p>
      <div v-if="variantAttributes.length" class="market-specification-table">
        <h3>{{ locale === 'ar' ? 'المواصفات' : 'Specifications' }}</h3>
        <dl>
          <template v-for="[key, value] in variantAttributes" :key="`spec-${key}`"
            ><dt>{{ key }}</dt>
            <dd>{{ value }}</dd></template
          >
        </dl>
      </div>
      <div class="market-product-support">
        <span>✓</span>{{ locale === 'ar' ? 'لديك سؤال عن هذا المنتج؟' : 'Questions about this product?' }}
        <a href="https://wa.me/" target="_blank" rel="noreferrer"
          >{{ locale === 'ar' ? 'تواصل مع فريقنا' : 'Talk to our team' }} ↗</a
        >
      </div>
    </section>
    <ProductRecommendations :key="item.id" :product="item" />
  </section>
</template>
