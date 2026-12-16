<script setup lang="ts">
import type { CartLine, CartProduct } from '~/composables/cartCore'

type ProductCardProduct = CartProduct & {
  badge?: string | null
  compare_at_price?: string | number | null
  rating_count?: number
  rating_average?: number | null
  has_variants?: boolean
}

const props = defineProps<{ product: ProductCardProduct }>()
const cart = useCart()
const { ids } = useViewedProducts()
const seenBefore = computed(() => ids.value.includes(props.product.id))
const productAnalytics = useProductAnalytics()
const { t, locale, localePath } = useLocale()
const categoryLabels: Record<string, string> = {
  'Water Heaters': 'menu.waterHeaters',
  Cookers: 'nav.cookers',
  'Cooling Appliances': 'nav.cooling',
  'Small Home Appliances': 'nav.smallAppliances',
  'Washing Machines': 'nav.washingMachines',
  Televisions: 'nav.televisions',
  'Air Conditioners': 'nav.airConditioners',
}
const money = (value: string | number) =>
  new Intl.NumberFormat('en-EG', { style: 'currency', currency: 'EGP', maximumFractionDigits: 0 }).format(
    Number(value),
  )
const productLines = computed(() => cart.lines.value.filter((line) => line.product.id === props.product.id))
const baseLine = computed(() => productLines.value.find((line) => !line.product.variant_id) || null)
const variantLines = computed(() => productLines.value.filter((line) => Boolean(line.product.variant_id)))
const totalInCart = computed(() => productLines.value.reduce((total, line) => total + line.quantity, 0))
const feedbackActive = ref(false)
let feedbackTimer: ReturnType<typeof setTimeout> | undefined

function addToCart(product: ProductCardProduct) {
  if (!cart.add(product)) return
  productAnalytics.track(product.id, 'add_to_cart')
  feedbackActive.value = true
  if (feedbackTimer) clearTimeout(feedbackTimer)
  feedbackTimer = setTimeout(() => {
    feedbackActive.value = false
  }, 1050)
}
function changeQuantity(line: CartLine, delta: number) {
  const next = line.quantity + delta
  if (next <= 0) cart.remove(cart.key(line.product))
  else cart.update(cart.key(line.product), next)
}
function removeLine(line: CartLine) {
  cart.remove(cart.key(line.product))
}
onBeforeUnmount(() => {
  if (feedbackTimer) clearTimeout(feedbackTimer)
})
</script>

<template>
  <article
    class="product-card"
    :class="{ 'cart-feedback-active': feedbackActive, 'product-card-in-cart': totalInCart > 0 }"
  >
    <CompareButton :slug="product.slug" /><SaveButton :slug="product.slug" />
    <NuxtLink :to="localePath(`/products/${product.slug}`)" class="product-card-media">
      <ProductLabels :seen="seenBefore" :badge="product.badge" />
      <ProductArtwork :category="product.category" :image-url="product.image_url" />
      <span class="quick-view">{{ t('common.viewDetails') }}</span>
      <Transition name="added-pop">
        <span v-if="feedbackActive" class="cart-added-indicator" role="status"
          >✓ {{ t('cartCard.added') }}</span
        >
      </Transition>
      <span v-if="totalInCart > 0" class="product-card-cart-badge" :aria-label="`${totalInCart} in cart`">{{
        t('cartCard.count', { count: totalInCart })
      }}</span>
    </NuxtLink>

    <div class="product-card-info">
      <small class="product-category">{{
        categoryLabels[product.category || ''] ? t(categoryLabels[product.category || '']!) : product.category
      }}</small>
      <NuxtLink :to="localePath(`/products/${product.slug}`)" class="product-name">{{
        product.name
      }}</NuxtLink>
      <NuxtLink
        class="rating-link card-rating"
        :to="{ path: localePath('/products/' + product.slug), hash: '#reviews' }"
      >
        <ReviewStars small :value="product.rating_average" />
        <span v-if="product.rating_count"
          >{{ product.rating_average?.toFixed(1) }} ({{ product.rating_count }})</span
        >
        <span v-else>{{ t('reviews.none') }}</span>
      </NuxtLink>
      <div class="price-line">
        <b>{{ money(product.price) }}</b><del v-if="product.compare_at_price">{{
          money(product.compare_at_price)
        }}</del>
      </div>

      <Transition name="cart-control" mode="out-in">
        <div v-if="!product.has_variants && baseLine" key="base-line" class="card-cart-state">
          <span class="card-cart-state-label">{{ t('cartCard.inCart') }}</span>
          <div class="card-quantity-control" role="group" :aria-label="t('cartCard.inCart')">
            <button
              type="button"
              :aria-label="t('cartCard.decrease')"
              :disabled="baseLine.quantity <= 1"
              @click="changeQuantity(baseLine, -1)"
            >
              −
            </button>
            <output aria-live="polite">{{ baseLine.quantity }}</output>
            <button
              type="button"
              :aria-label="t('cartCard.increase')"
              :disabled="baseLine.quantity >= (baseLine.product.stock_qty ?? 20)"
              @click="changeQuantity(baseLine, 1)"
            >
              +
            </button>
            <button
              type="button"
              class="card-quantity-remove"
              :aria-label="t('cartCard.remove')"
              @click="removeLine(baseLine)"
            >
              ×
            </button>
          </div>
        </div>
        <div v-else-if="variantLines.length" key="variant-lines" class="card-variant-cart-lines">
          <div v-for="line in variantLines" :key="cart.key(line.product)" class="card-variant-cart-line">
            <span class="card-variant-cart-name">{{
              line.product.variant_title || line.product.color_name || t('cartCard.variant')
            }}</span>
            <div
              class="card-quantity-control compact"
              role="group"
              :aria-label="`${t('cartCard.variant')} ${line.product.variant_title || line.product.color_name || ''}`"
            >
              <button
                type="button"
                :aria-label="t('cartCard.decrease')"
                :disabled="line.quantity <= 1"
                @click="changeQuantity(line, -1)"
              >
                −
              </button>
              <output aria-live="polite">{{ line.quantity }}</output>
              <button
                type="button"
                :aria-label="t('cartCard.increase')"
                :disabled="line.quantity >= (line.product.stock_qty ?? 20)"
                @click="changeQuantity(line, 1)"
              >
                +
              </button>
              <button
                type="button"
                class="card-quantity-remove"
                :aria-label="t('cartCard.remove')"
                @click="removeLine(line)"
              >
                ×
              </button>
            </div>
          </div>
          <NuxtLink :to="localePath(`/products/${product.slug}`)" class="card-choose-another"
            >{{ t('cartCard.chooseOptions') }} <span aria-hidden="true">→</span></NuxtLink
          >
        </div>
        <NuxtLink
          v-else-if="product.has_variants"
          key="choose-options"
          :to="localePath(`/products/${product.slug}`)"
          class="add-cart-btn choose-options"
          >{{ t('cartCard.chooseOptions') }} <span aria-hidden="true">→</span></NuxtLink
        >
        <button
          v-else
          key="add-button"
          class="add-cart-btn"
          :disabled="product.stock_qty === 0"
          @click="addToCart(product)"
        >
          {{
            product.stock_qty === 0 ? (locale === 'ar' ? 'نفد المخزون' : 'Out of stock') : t('cartCard.add')
          }}
          <span>{{ product.stock_qty === 0 ? '—' : '＋' }}</span>
        </button>
      </Transition>
    </div>
  </article>
</template>
