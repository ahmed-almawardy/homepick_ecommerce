<script setup lang="ts">
// Full-screen Homepick loader while a page change waits for its data.
// Nuxt's loading indicator only turns on after 200 ms, so fast page changes never flash it.
// Once visible, it stays at least 400 ms so it doesn't blink on and off.
const { isLoading } = useLoadingIndicator({ throttle: 200, hideDelay: 100 })
const visible = ref(false)
let shownAt = 0
let hideTimer: ReturnType<typeof setTimeout> | undefined

watch(isLoading, (loading) => {
  clearTimeout(hideTimer)
  if (loading) {
    shownAt = Date.now()
    visible.value = true
  } else {
    hideTimer = setTimeout(() => (visible.value = false), Math.max(0, 400 - (Date.now() - shownAt)))
  }
})
onBeforeUnmount(() => clearTimeout(hideTimer))
</script>

<template>
  <Transition name="hp-overlay">
    <div v-if="visible" class="hp-page-loading">
      <HomepickLoader size="overlay" />
    </div>
  </Transition>
</template>
