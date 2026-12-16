<script setup lang="ts">
import { Heart } from '@lucide/vue'
defineProps<{ slug: string }>()
const { saved, toggle } = useSaved()
const { t } = useLocale()
</script>
<template>
  <button
    type="button"
    class="save-btn"
    :aria-label="t(saved.includes(slug) ? 'studio.remove' : 'studio.save')"
    :aria-pressed="saved.includes(slug)"
    @click="toggle(slug)"
  >
    <Heart :size="19" :fill="saved.includes(slug) ? 'currentColor' : 'none'" />
  </button>
</template>
