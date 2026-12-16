<script setup lang="ts">
defineProps<{ seen: boolean; badge?: string | null; detail?: boolean }>()
const { t } = useLocale()
</script>

<template>
  <div v-if="seen || badge" class="photo-labels" :class="{ 'has-history': seen }">
    <span v-if="seen" class="seen-before">{{ t('common.seenBefore') }}</span>
    <span v-if="badge" :class="detail ? 'market-product-badge' : 'product-badge'">{{ badge }}</span>
  </div>
</template>
