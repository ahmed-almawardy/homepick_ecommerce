<script setup lang="ts">
import { Star } from '@lucide/vue'
const props = defineProps<{ value?: number | null; small?: boolean }>()
const { t } = useLocale()
const rating = computed(() => Math.max(0, Math.min(5, props.value ?? 0)))
</script>
<template>
  <span
    class="rating-stars"
    role="img"
    :aria-label="rating ? t('reviews.score', { value: rating.toFixed(1) }) : t('reviews.none')"
    dir="ltr"
  >
    <span v-for="n in 5" :key="n">
      <Star :size="small ? 13 : 17" stroke-width="1" fill="currentColor" />
      <i :style="{ width: Math.max(0, Math.min(1, rating - n + 1)) * 100 + '%' }"
        ><Star :size="small ? 13 : 17" stroke-width="1" fill="currentColor"
      /></i> </span
  ></span>
</template>
<style scoped>
.rating-stars,
.rating-stars > span {
  position: relative;
  display: inline-flex;
  flex: none;
  align-items: center;
  color: #dcded6;
}
.rating-stars i {
  position: absolute;
  inset: 0;
  overflow: hidden;
  color: #dc9216;
  display: flex;
}
.rating-stars svg {
  flex: none;
  max-width: none;
}
</style>
