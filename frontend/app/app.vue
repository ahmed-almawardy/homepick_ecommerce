<script setup lang="ts">
const route = useRoute()
const viewed = useViewedProducts()
onMounted(() => {
  viewed.restore()
  window.addEventListener('storage', viewed.sync)
  window.addEventListener('pageshow', viewed.restore)
})
onBeforeUnmount(() => {
  window.removeEventListener('storage', viewed.sync)
  window.removeEventListener('pageshow', viewed.restore)
})
const isAdminRoute = computed(() => route.path === '/admin' || route.path.startsWith('/admin/'))
const { locale, isRtl } = useLocale()
// Optional features switched on in Admin → Features (e.g. the AI assistant).
const { data: features } = await useFeatures()
const showAssistant = computed(() => !isAdminRoute.value && Boolean(features.value?.ai_assistant))
useHead(() => ({
  htmlAttrs: {
    lang: isAdminRoute.value ? 'en' : locale.value,
    dir: isAdminRoute.value ? 'ltr' : isRtl.value ? 'rtl' : 'ltr',
  },
}))
</script>

<template>
  <div v-if="isAdminRoute" class="admin-app-root"><NuxtPage /></div>
  <div v-else class="site-shell" :dir="isRtl ? 'rtl' : 'ltr'">
    <StoreHeader />
    <main><NuxtPage /></main>
    <StoreFooter />
    <LazyAssistantWidget v-if="showAssistant" />
  </div>
  <PageLoadingOverlay />
</template>
