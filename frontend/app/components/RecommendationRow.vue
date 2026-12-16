<script setup lang="ts">
import { ChevronLeft, ChevronRight, ArrowUpRight } from '@lucide/vue'
import type { Suggestion } from '~/utils/recommendations'

const props = defineProps<{ kind: 'related' | 'alsoViewed'; products: Suggestion[]; note?: string }>()
const { localePath, t, isRtl } = useLocale()
const { ids } = useViewedProducts()
const container = ref<HTMLElement>()
const size = ref(6)
const page = ref(1)
const pages = computed(() => Math.max(1, Math.ceil(props.products.length / size.value)))
const visible = computed(() => props.products.slice((page.value - 1) * size.value, page.value * size.value))
watch(
  () => props.products,
  () => {
    page.value = 1
  },
)
let observer: ResizeObserver | undefined
onMounted(() => {
  if (!container.value) return
  observer = new ResizeObserver(([entry]) => {
    if (!entry) return
    const width = entry.contentRect.width
    const nextSize = Math.max(2, Math.min(7, Math.floor((width - (width < 640 ? 0 : 84)) / 176)))
    if (nextSize !== size.value) {
      page.value = Math.floor(((page.value - 1) * size.value) / nextSize) + 1
      size.value = nextSize
    }
  })
  observer.observe(container.value)
})
onBeforeUnmount(() => observer?.disconnect())
function move(step: number) {
  page.value = ((page.value - 1 + step + pages.value) % pages.value) + 1
}
let start: [number, number] | undefined
function touchStart(e: TouchEvent) {
  const p = e.touches[0]
  start = p && e.touches.length === 1 ? [p.clientX, p.clientY] : undefined
}
function touchEnd(e: TouchEvent) {
  const p = e.changedTouches[0]
  if (!p || !start) return
  const dx = p.clientX - start[0],
    dy = p.clientY - start[1]
  start = undefined
  if (Math.abs(dx) > 48 && Math.abs(dx) > Math.abs(dy) * 1.5) move((dx < 0 ? 1 : -1) * (isRtl.value ? -1 : 1))
}
const money = new Intl.NumberFormat('en-EG', { maximumFractionDigits: 2 })
function discount(p: Suggestion) {
  const old = Number(p.compare_at_price)
  return old > Number(p.price) ? Math.round(100 * (1 - Number(p.price) / old)) : 0
}
</script>
<template>
  <section
    v-show="products.length"
    :data-row="kind"
    class="reco"
    ref="container"
    :aria-labelledby="'title-' + kind"
    @keydown.left.prevent="move(isRtl ? 1 : -1)"
    @keydown.right.prevent="move(isRtl ? -1 : 1)"
  >
    <header>
      <h2 :id="'title-' + kind">{{ t('discovery.' + kind) }}</h2>
      <NuxtLink v-if="kind === 'related'" :to="localePath('/history')" class="more"
        >{{ t('discovery.more') }} <ArrowUpRight :size="15"
      /></NuxtLink>
      <small v-if="note">{{ note }}</small>
    </header>
    <span class="counter" aria-live="polite" aria-atomic="true">{{
      t('discovery.page', { page, total: pages })
    }}</span>
    <button
      class="step prev"
      type="button"
      :aria-label="t('discovery.prev')"
      :disabled="pages === 1"
      @click="move(-1)"
    >
      <ChevronLeft :size="20" />
    </button>
    <ul
      :style="{ gridTemplateColumns: 'repeat(' + size + ',minmax(0,1fr))' }"
      @touchstart.passive="touchStart"
      @touchend.passive="touchEnd"
    >
      <li v-for="p in visible" :key="p.id">
        <NuxtLink :to="localePath('/products/' + p.slug)" class="item-link">
          <div class="reco-photo">
            <ProductArtwork :category="p.category" :image-url="p.image_url" />
            <span v-if="ids.includes(p.id)" class="seen-before">{{ t('common.seenBefore') }}</span>
          </div>
          <b>{{ p.name }}</b>
        </NuxtLink>
        <NuxtLink :to="{ path: localePath('/products/' + p.slug), hash: '#reviews' }" class="rating">
          <ReviewStars v-if="p.rating_count" :value="p.rating_average" small />
          <span>{{ p.rating_count ? '(' + p.rating_count + ')' : t('reviews.none') }}</span>
        </NuxtLink>
        <div class="cost">
          <strong dir="ltr"><small>EGP</small> {{ money.format(Number(p.price)) }}</strong>
          <span v-if="discount(p)" class="reduction" dir="ltr">−{{ discount(p) }}%</span>
        </div>
        <del v-if="discount(p)" dir="ltr">EGP {{ money.format(Number(p.compare_at_price)) }}</del>
        <div class="stock" :class="{ sold: !p.stock_qty }">
          {{ t(p.stock_qty ? 'discovery.available' : 'discovery.sold') }}
        </div>
      </li>
    </ul>
    <button
      class="step next"
      type="button"
      :aria-label="t('discovery.next')"
      :disabled="pages === 1"
      @click="move(1)"
    >
      <ChevronRight :size="20" />
    </button>
  </section>
</template>
<style scoped>
.reco {
  display: grid;
  grid-template-columns: 38px minmax(0, 1fr) auto 38px;
  grid-template-areas: 'title title count count' 'prev cards cards next';
  align-items: center;
  gap: 22px 14px;
  border-top: 1px solid var(--line);
  padding: 30px 0 38px;
  color: var(--forest);
}
header {
  grid-area: title;
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 6px 16px;
}
h2 {
  font-size: clamp(20px, 1.8vw, 27px);
  margin: 0;
  line-height: 1.3;
  letter-spacing: -0.035em;
}
.more {
  color: var(--forest);
  font-size: 14px;
  font-weight: 700;
  display: inline-flex;
  align-items: center;
  gap: 3px;
  border-bottom: 1px solid currentColor;
}
.more:hover {
  color: var(--orange);
}
.counter,
header small {
  color: var(--muted);
  font-size: 13px;
}
.counter {
  grid-area: count;
  justify-self: end;
  white-space: nowrap;
}
.step {
  width: 38px;
  height: 46px;
  border: 1px solid #cdd3c8;
  border-radius: 12px;
  display: grid;
  place-items: center;
  background: white;
  color: var(--forest);
  align-self: start;
  margin-top: clamp(45px, 5vw, 80px);
}
.step:enabled:hover {
  background: var(--lime);
  border-color: var(--lime);
}
.step:disabled {
  opacity: 0.35;
  cursor: default;
}
.prev {
  grid-area: prev;
}
.next {
  grid-area: next;
}
ul {
  grid-area: cards;
  min-width: 0;
  display: grid;
  gap: clamp(12px, 1.4vw, 24px);
  list-style: none;
  padding: 0;
  margin: 0;
  touch-action: pan-y pinch-zoom;
}
li {
  min-width: 0;
}
.item-link {
  display: block;
}
.reco-photo {
  aspect-ratio: 1.04;
  background: #f0f0e9;
  border-radius: 16px;
  overflow: hidden;
  position: relative;
}
.reco-photo .product-art-photo {
  width: 100%;
  height: 100%;
  background: none;
}
.reco-photo :deep(.art-glow) {
  display: none;
}
.reco-photo :deep(img) {
  filter: none;
  width: 100%;
  height: 100%;
  object-fit: contain;
  mix-blend-mode: multiply;
  padding: 10%;
  transition: transform 0.25s;
}
.reco-photo .seen-before {
  z-index: 2;
  position: absolute;
  left: 8px;
  top: 8px;
  font-size: 10px;
  padding: 3px 6px;
}
.item-link b {
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  overflow: hidden;
  font-size: 15px;
  line-height: 1.4;
  min-height: 2.8em;
  margin-top: 12px;
  text-wrap: balance;
  overflow-wrap: anywhere;
}
.item-link:hover b,
.rating:hover {
  text-decoration: underline;
}
.rating {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: var(--muted);
  margin: 6px 0;
  min-height: 18px;
}
.cost {
  display: flex;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
  font-size: 17px;
}
.cost small {
  font-size: 11px;
}
.reduction {
  font-size: 11px;
  font-weight: 800;
  padding: 3px 5px;
  background: var(--lime);
  border-radius: 6px;
}
del {
  font-size: 12px;
  color: var(--muted);
}
.stock {
  color: #237054;
  font-size: 12px;
  font-weight: 650;
  margin-top: 6px;
}
.stock.sold {
  color: #97472c;
}
.reco:dir(rtl) :is(.step, .more) svg {
  transform: scaleX(-1);
}
.reco:dir(rtl) h2 {
  letter-spacing: 0;
}
@media (prefers-reduced-motion: no-preference) and (hover: hover) {
  .item-link:hover :deep(img) {
    transform: scale(1.05);
  }
}
@media (max-width: 710px) {
  .reco {
    grid-template-columns: 1fr 40px 40px;
    grid-template-areas: 'title title title' 'cards cards cards' 'count prev next';
    gap: 16px 8px;
    padding: 24px 0;
  }
  .step {
    height: 38px;
    margin: 0;
  }
  .counter {
    justify-self: start;
  }
  .item-link b {
    font-size: 14px;
  }
  .cost {
    font-size: 15px;
  }
}
</style>
