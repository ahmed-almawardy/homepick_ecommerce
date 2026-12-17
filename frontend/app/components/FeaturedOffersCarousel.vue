<script setup lang="ts">
import { offerSlides, offerTrackOffset, wrapOfferIndex } from '../composables/offerCarouselCore'

import { ChevronLeft, ChevronRight, Pause, Play, ArrowRight, Box, Plus } from '@lucide/vue'
import { fallbackProducts, type ProductDetail } from '~/utils/catalog'
const demo = useRuntimeConfig().public.demoCatalog
const viewer = ref(false)
const variantId = ref('')
const hovering = ref(false)
const stopped = ref(false)
const featuredSlug = 'nova-forma-espresso-machine'
let startX = 0
function swipe(e: TouchEvent) {
  const delta = (e.changedTouches[0]?.clientX ?? startX) - startX
  if (Math.abs(delta) > 56) delta < 0 ? next() : previous()
}
function isStudio(slide: CarouselSlide) {
  return !slide.dynamic && slide.image === '/images/offers/forma.webp'
}
const { t, isRtl, locale, localePath } = useLocale()
const storeApi = useStoreApi()
const { data: heroProduct } = await useAsyncData('forma-presentation', () =>
  storeApi<ProductDetail>('/products/' + featuredSlug).catch((error) =>
    demo && (!error.response || error.response.status >= 500) ? fallbackProducts[featuredSlug]! : null,
  ),
)
const { data: offerResponse } = await useAsyncData('storefront-active-offers', () =>
  storeApi<{
    items: Array<{
      id: string
      title: string
      subtitle: string
      title_ar: string | null
      subtitle_ar: string | null
      image_url: string
      link_url: string
      badge: string | null
    }>
  }>('/offers/active').catch(() => ({ items: [] })),
)
type CarouselSlide = {
  id: string
  image: string
  title: string
  description: string
  position: string
  link?: string
  dynamic: boolean
}
// Match original bilingual seed records exactly so edited promotions always win.
const seedCampaigns = [
  {
    title: 'A little more for your home',
    subtitle: 'Discover useful appliances and everyday value.',
    title_ar: 'المزيد من الراحة لمنزلك',
    subtitle_ar: 'اكتشف أجهزة عملية وقيمة يومية لمنزلك.',
    image_url: '/images/offers/offer-1.webp',
    badge: 'FEATURED',
  },
  {
    title: 'Cooling made comfortable',
    subtitle: 'Find the right comfort for every room.',
    title_ar: 'راحة وانتعاش في كل غرفة',
    subtitle_ar: 'اكتشف حلول التبريد المناسبة لكل غرفة.',
    image_url: '/images/offers/offer-2.webp',
    badge: 'COOLING',
  },
  {
    title: 'Everyday kitchen essentials',
    subtitle: 'Smart helpers for the heart of your home.',
    title_ar: 'أساسيات مطبخك اليومية',
    subtitle_ar: 'أجهزة ذكية تساعدك في قلب منزلك.',
    image_url: '/images/offers/offer-3.webp',
    badge: 'KITCHEN',
  },
  {
    title: 'Better living starts here',
    subtitle: 'Explore our curated home appliance collection.',
    title_ar: 'حياة أفضل تبدأ من هنا',
    subtitle_ar: 'تسوق مجموعتنا المختارة من الأجهزة المنزلية.',
    image_url: '/images/offers/offer-4.webp',
    badge: 'HOMEPICK SELECT',
  },
]
const slides = computed<CarouselSlide[]>(() => {
  const campaigns = (offerResponse.value?.items || []).slice(0, 4).map((offer) => {
    const index = seedCampaigns.findIndex(
      (seed) =>
        offer.link_url === '/en/products' &&
        seed.title === offer.title &&
        seed.subtitle === offer.subtitle &&
        seed.title_ar === offer.title_ar &&
        seed.subtitle_ar === offer.subtitle_ar &&
        seed.image_url === offer.image_url &&
        seed.badge === offer.badge,
    )
    if (index >= 0) return { ...offerSlides[index]!, dynamic: false }
    return {
      id: offer.id,
      image: offer.image_url,
      title: locale.value === 'ar' && offer.title_ar ? offer.title_ar : offer.title,
      description: locale.value === 'ar' && offer.subtitle_ar ? offer.subtitle_ar : offer.subtitle,
      position: 'center',
      link: offer.link_url,
      dynamic: true,
    }
  })
  const remaining = offerSlides.filter((slide) => !campaigns.some((c) => c.id === slide.id))
  return [...campaigns, ...remaining.map((slide) => ({ ...slide, dynamic: false }))].slice(0, 4)
})
function slideHref(slide: CarouselSlide) {
  if (isStudio(slide) && heroProduct.value)
    return { path: localePath('/products/' + featuredSlug), query: { variant: variantId.value || undefined } }
  if (!slide.dynamic) {
    const category = (
      {
        'cooling-and-kitchen': 'Air Conditioners',
        'kitchen-essentials': 'Small Home Appliances',
        'everyday-home': 'Washing Machines',
      } as Record<string, string>
    )[slide.id]
    return { path: localePath('/products'), query: { category } }
  }
  if (!slide.link) return { path: localePath('/products'), query: { offer: '1' } }
  const localPath = slide.link.replace(/^\/(en|ar)(?=\/|$)/, '') || '/'
  return localPath.startsWith('/') ? localePath(localPath) : localePath('/products')
}
const activeIndex = ref(0)
const paused = ref(false)
const skipTransition = ref(false)
let autoplayTimer: ReturnType<typeof setInterval> | undefined
let reducedMotion = false

function goTo(index: number, withoutAnimation = false) {
  const nextIndex = wrapOfferIndex(index, slides.value.length)
  if (withoutAnimation) {
    skipTransition.value = true
    activeIndex.value = nextIndex
    void nextTick(() => {
      requestAnimationFrame(() => {
        skipTransition.value = false
      })
    })
    return
  }
  activeIndex.value = nextIndex
}
function previous() {
  if (activeIndex.value === 0) goTo(slides.value.length - 1, true)
  else goTo(activeIndex.value - 1)
}
function next() {
  // Reset instantly at the loop boundary; otherwise the track would animate
  // backwards across three slides instead of continuing its leftward movement.
  if (activeIndex.value === slides.value.length - 1) goTo(0, true)
  else goTo(activeIndex.value + 1)
}
function resumeOnFocusOut(event: FocusEvent) {
  const root = event.currentTarget as HTMLElement | null
  if (root && event.relatedTarget instanceof Node && root.contains(event.relatedTarget)) return
  paused.value = false
}

onMounted(() => {
  reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  stopped.value = reducedMotion
  autoplayTimer = setInterval(() => {
    if (!paused.value && !hovering.value && !stopped.value && !viewer.value && !document.hidden) next()
  }, 5000)
})
onBeforeUnmount(() => {
  if (autoplayTimer) clearInterval(autoplayTimer)
})
</script>

<template>
  <section
    class="featured-offers studio-hero"
    role="region"
    aria-roledescription="carousel"
    :aria-label="t('offers.eyebrow')"
    @mouseenter="hovering = true"
    @mouseleave="hovering = false"
    @focusin="paused = true"
    @focusout="resumeOnFocusOut"
    @touchstart.passive="startX = $event.changedTouches[0]?.clientX || 0"
    @touchend.passive="swipe"
  >
    <div
      class="featured-offers-track"
      :class="{ 'no-transition': skipTransition }"
      :style="{ transform: offerTrackOffset(activeIndex, slides.length) }"
    >
      <article
        v-for="(slide, index) in slides"
        :key="slide.id"
        class="featured-offer-slide studio-scene"
        :class="{ collection: isStudio(slide) }"
        role="group"
        aria-roledescription="slide"
        :aria-hidden="activeIndex !== index"
        :inert="activeIndex !== index"
        :aria-label="index + 1 + ' / 4'"
        :dir="isRtl ? 'rtl' : 'ltr'"
      >
        <div class="scene-photo" dir="ltr">
          <img
            :src="slide.image"
            alt=""
            :fetchpriority="index === 0 ? 'high' : 'auto'"
            :loading="index === 0 ? 'eager' : 'lazy'"
          />
          <button
            v-if="isStudio(slide) && heroProduct"
            class="pin"
            :aria-label="heroProduct.name + ' · ' + t('studio.view')"
            @click="viewer = true"
          >
            <Plus :size="18" /><span>{{ heroProduct.name }}</span>
          </button>
        </div>
        <div class="scene-copy">
          <div class="scene-label">
            <i />{{ t(isStudio(slide) ? 'studio.collection' : 'offers.eyebrow') }}
          </div>
          <h1 v-if="isStudio(slide)">
            {{ t('home.heroTitle') }} <br /><em>{{ t('home.heroTitleAccent') }}</em>
          </h1>
          <h2 v-else>{{ slide.dynamic ? slide.title : t(slide.title) }}</h2>
          <p>
            {{
              isStudio(slide) ? t('studio.copy') : slide.dynamic ? slide.description : t(slide.description)
            }}
          </p>
          <div class="scene-actions">
            <NuxtLink class="primary-pill" :to="slideHref(slide)">
              {{ t(isStudio(slide) && heroProduct ? 'studio.shop' : 'offers.cta') }}<ArrowRight :size="18" />
            </NuxtLink>
            <button v-if="isStudio(slide) && heroProduct" class="ghost-pill" @click="viewer = true">
              <Box :size="18" />{{ t('studio.view') }}
            </button>
          </div>
        </div>
      </article>
    </div>
    <div class="controls-wrap container">
      <div class="offer-controls" dir="ltr">
        <div class="hero-arrows" dir="ltr">
          <button type="button" :aria-label="t('offers.previous')" @click="previous">
            <ChevronLeft :size="19" />
          </button>
          <button type="button" :aria-label="t('offers.next')" @click="next">
            <ChevronRight :size="19" />
          </button>
        </div>
        <strong>0{{ activeIndex + 1 }}</strong>
        <div class="hero-dots" dir="ltr" :aria-label="t('offers.paginationLabel')">
          <button
            v-for="(_, index) in slides"
            :key="index"
            class="offer-dot"
            :class="{ active: activeIndex === index }"
            :aria-label="t('offers.goTo', { number: index + 1 })"
            :aria-current="activeIndex === index ? 'true' : undefined"
            @click="goTo(index)"
          />
        </div>
        <strong class="slide-total">04</strong>
      </div>
      <button
        type="button"
        class="stop-slide"
        :aria-label="t(stopped ? 'studio.play' : 'studio.pause')"
        @click="stopped = !stopped"
      >
        <component :is="stopped ? Play : Pause" :size="15" fill="currentColor" />
      </button>
    </div>
  </section>
  <LazyStudioViewer
    v-if="viewer && heroProduct"
    :product="heroProduct"
    :variant-id="variantId"
    @select="variantId = $event.id"
    @close="viewer = false"
  />
</template>
