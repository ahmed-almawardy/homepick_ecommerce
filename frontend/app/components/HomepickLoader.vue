<script setup lang="ts">
// Branded loading indicator: the Homepick H inside a ring, with an arc and the orange
// "pick" circling it until the data is ready.
//   size="overlay" — large, with the wordmark (used by PageLoadingOverlay)
//   size="block"   — medium, centred in a content area, label shown (default)
//   size="inline"  — small, sits in a line of text
const props = withDefaults(
  defineProps<{ label?: string; size?: 'overlay' | 'block' | 'inline' }>(),
  { label: '', size: 'block' },
)
const { t } = useLocale()
const text = computed(() => props.label || t('common.loading'))
</script>

<template>
  <div class="hp-loader" :class="`hp-loader--${size}`" role="status" aria-live="polite">
    <svg class="hp-loader-art" viewBox="0 0 64 64" aria-hidden="true" focusable="false">
      <circle class="hp-loader-track" cx="32" cy="32" r="29" />
      <g class="hp-loader-orbit">
        <circle class="hp-loader-arc" cx="32" cy="32" r="29" />
        <circle class="hp-loader-pick" cx="61" cy="32" r="3.6" />
      </g>
      <path
        class="hp-loader-h"
        d="M24.19 20L24.07 20.02L23.82 20.07L23.7 20.1L23.47 20.2L23.36 20.26L23.15 20.4L22.96 20.56L22.8 20.75L22.72 20.85L22.66 20.96L22.55 21.19L22.47 21.42L22.44 21.55L22.4 21.79L22.4 44L27.8 44L27.8 34.52L36.2 37.88L36.2 44L41.6 44L41.6 26.51L36.2 24.2L36.2 32.48L27.8 29.12L27.8 21.92L27.8 21.79L27.76 21.55L27.7 21.3L27.65 21.19L27.6 21.07L27.48 20.85L27.32 20.65L27.15 20.48L26.95 20.32L26.84 20.26L26.73 20.2L26.5 20.1L26.25 20.04L26.01 20Z"
      />
    </svg>
    <HomepickMark v-if="size === 'overlay'" variant="word" class="hp-loader-word" aria-hidden="true" />
    <span class="hp-loader-label" :class="{ 'hp-visually-hidden': size === 'overlay' }">{{ text }}</span>
  </div>
</template>
