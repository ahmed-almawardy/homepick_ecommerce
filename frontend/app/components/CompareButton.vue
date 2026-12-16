<script setup lang="ts">
import { Scale, Check } from '@lucide/vue'
defineProps<{ slug: string; variantId?: string }>()
const { contains, toggle } = useCompare()
const { t } = useLocale()
</script>
<template>
  <button class="compare-btn" :aria-pressed="contains(slug)" @click="toggle(slug, variantId)">
    <component :is="contains(slug) ? Check : Scale" :size="16" />{{
      t(contains(slug) ? 'compare.added' : 'compare.action')
    }}
  </button>
</template>
