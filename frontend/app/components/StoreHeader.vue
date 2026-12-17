<script setup lang="ts">
import { storeNavigation as navItems } from '../composables/storeNavigation'
import {
  Search,
  Scale,
  X,
  Globe,
  Heart,
  UserRound,
  ShoppingCart,
  LayoutGrid,
  Tags,
  ChevronDown,
  ArrowRight,
} from '@lucide/vue'
const { user } = useAuth()
const { choices, visible } = useCompare()
const { saved } = useSaved()
const route = useRoute()
const cart = useCart()
const { t, locale, localePath, switchLocalePath, availableLocales, localeLabel } = useLocale()
const searchText = ref(String(route.query.q || ''))
const openMenu = ref<string | null>(null)
const cartPulsing = ref(false)
let cartPulseTimer: ReturnType<typeof setTimeout> | undefined
watch(
  () => cart.pulse.value,
  () => {
    cartPulsing.value = true
    if (cartPulseTimer) clearTimeout(cartPulseTimer)
    cartPulseTimer = setTimeout(() => {
      cartPulsing.value = false
    }, 650)
  },
)
onBeforeUnmount(() => {
  if (cartPulseTimer) clearTimeout(cartPulseTimer)
})
watch(
  () => route.fullPath,
  () => {
    close()
    searchText.value = String(route.query.q || '')
  },
)

function open(item: string) {
  openMenu.value = item
}
function onNavItemMouseEnter(item: string) {
  if (
    typeof window !== 'undefined' &&
    window.innerWidth > 760 &&
    window.matchMedia('(hover: hover) and (pointer: fine)').matches
  ) {
    open(item)
  }
}
function close() {
  openMenu.value = null
}
function toggleMenu(item: string) {
  openMenu.value = openMenu.value === item ? null : item
}
function onNavFocusOut(event: FocusEvent) {
  const root = event.currentTarget as HTMLElement | null
  const next = event.relatedTarget
  if (root && next instanceof Node && root.contains(next)) return
  close()
}
function categoryHref(category: string, search?: string) {
  return { path: localePath('/products'), query: { category, ...(search ? { q: search } : {}) } }
}
function search() {
  navigateTo({
    path: localePath('/products'),
    query: searchText.value.trim() ? { q: searchText.value.trim() } : {},
  })
}
</script>

<template>
  <header class="store-header">
    <div class="container shop-head">
      <NuxtLink :to="localePath('/')" aria-label="Homepick home page"><HomepickMark /></NuxtLink>
      <form class="nova-search" role="search" @submit.prevent="search">
        <Search :size="21" />
        <input
          v-model="searchText"
          type="search"
          :placeholder="t('nav.search')"
          :aria-label="t('nav.search')"
        />
        <button type="submit" :aria-label="t('productsPage.searchButton')"><ArrowRight :size="18" /></button>
      </form>
      <div class="shop-actions">
        <NuxtLink
          v-for="code in availableLocales.filter((code) => code !== locale)"
          :key="code"
          :to="{ path: switchLocalePath(code), query: route.query }"
          class="lang"
          ><Globe :size="18" />{{ localeLabel(code) }}</NuxtLink
        >
        <NuxtLink :to="localePath('/account')" :aria-label="t('nav.account')"
          ><UserRound :size="22" /><span>{{ user?.name.split(' ')[0] || t('nav.account') }}</span></NuxtLink
        >
        <NuxtLink :to="localePath('/compare')" :aria-label="t('compare.action')" @click="visible = false"
          ><Scale :size="22" /><span>{{ t('compare.action') }}</span
          ><i v-if="choices.length">{{ choices.length }}</i></NuxtLink
        >
        <NuxtLink :to="localePath('/saved')" :aria-label="t('studio.saved')"
          ><Heart :size="22" /><i v-if="saved.length">{{ saved.length }}</i></NuxtLink
        >
        <NuxtLink
          :to="localePath('/cart')"
          :aria-label="t('nav.cart')"
          :class="{ 'cart-icon-pulse': cartPulsing }"
          ><ShoppingCart :size="20" /><span>{{ t('nav.cart') }}</span
          ><i>{{ cart.count.value }}</i></NuxtLink
        >
      </div>
    </div>
    <nav class="category-nav" :aria-label="t('nav.shopAll')">
      <div class="nav-shell" @mouseleave="close" @focusout="onNavFocusOut" @keydown.esc.prevent="close">
        <div class="container nova-nav">
          <NuxtLink :to="localePath('/products')" class="browse-link" @mouseenter="close" @focus="close"
            ><LayoutGrid :size="17" />{{ t('nav.shopAll') }}</NuxtLink
          >
          <div
            v-for="item in navItems"
            :key="item.key"
            class="nova-group"
            @mouseenter="onNavItemMouseEnter(item.key)"
          >
            <NuxtLink
              :to="categoryHref(item.category)"
              :id="`nav-${item.key}`"
              :aria-expanded="openMenu === item.key"
              :aria-controls="openMenu === item.key ? `mega-menu-${item.key}` : undefined"
              aria-haspopup="true"
              @focus="open(item.key)"
              >{{ t(`nav.${item.key}`) }}</NuxtLink
            >
            <button
              class="expand-btn"
              type="button"
              :aria-label="t('nav.expandCategory', { category: t(`nav.${item.key}`) })"
              :aria-expanded="openMenu === item.key"
              :aria-controls="`mega-menu-${item.key}`"
              @click.stop="toggleMenu(item.key)"
            >
              <ChevronDown :size="14" />
            </button>
          </div>
          <NuxtLink
            :to="{ path: localePath('/products'), query: { offer: '1' } }"
            class="deals-link"
            @mouseenter="close"
            @focus="close"
            ><Tags :size="18" />{{ t('nav.offers') }}</NuxtLink
          >
        </div>

        <Transition name="unfold">
          <section
            v-if="openMenu"
            :id="`mega-menu-${openMenu}`"
            class="mega-menu"
            :class="{ 'mega-menu-small': openMenu === 'smallAppliances' }"
            :aria-labelledby="`nav-${openMenu}`"
          >
            <div class="mega-menu-grid">
              <div
                v-for="group in navItems.find((item) => item.key === openMenu)?.groups"
                :key="group.title"
                class="mega-menu-group"
              >
                <h3>
                  <NuxtLink :to="categoryHref(navItems.find((item) => item.key === openMenu)!.category)">{{
                    t(group.title)
                  }}</NuxtLink>
                </h3>
                <figure class="mega-menu-group-feature">
                  <img :src="group.image" :alt="t(group.title)" loading="lazy" width="72" height="56" />
                  <figcaption>{{ t(group.description) }}</figcaption>
                </figure>
                <NuxtLink
                  v-for="entry in group.items"
                  :key="entry.key"
                  :to="categoryHref(entry.category, entry.search || t(entry.key))"
                  @click="close"
                  >{{ t(entry.key) }}</NuxtLink
                >
              </div>
            </div>
          </section>
        </Transition>
      </div>
    </nav>
  </header>
  <Transition name="unfold">
    <aside v-if="visible && choices.length && !route.path.endsWith('/compare')" class="compare-tray">
      <Scale :size="20" /><strong>{{ choices.length }}</strong
      ><NuxtLink :to="localePath('/compare')" @click="visible = false"
        >{{ t(choices.length > 1 ? 'compare.title' : 'compare.more') }}<ArrowRight :size="16"
      /></NuxtLink>
      <button :aria-label="t('compare.close')" @click="visible = false"><X :size="17" /></button></aside
  ></Transition>
</template>
