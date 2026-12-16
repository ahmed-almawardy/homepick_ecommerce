<script setup lang="ts">
import { RotateCcw, RotateCw, Focus, X, ArrowRight } from '@lucide/vue'
import { models } from '~/utils/models'
import { stage } from '../three/stage'

import type { ProductDetail, ProductVariant } from '~/utils/catalog'
import { resolveSelectedVariant } from '~/composables/productVariantCore'
const props = defineProps<{ product: ProductDetail; variantId?: string }>()
const emit = defineEmits<{ close: []; select: [variant: ProductVariant] }>()
const variants = computed(() => props.product.variants?.filter((v) => v.is_active !== false) || [])
const current = computed(() => resolveSelectedVariant(variants.value, props.variantId))
const model = computed(() => models[props.product.slug]!)
const { t, localePath } = useLocale()
const dialog = ref<HTMLDialogElement>()
const target = ref<HTMLDivElement>()
const failed = ref(false)
let view: ReturnType<typeof stage> | undefined
function show() {
  view?.dispose()
  view = undefined
  if (!target.value || failed.value) return
  try {
    view = stage(target.value, model.value)
    view.finish(current.value?.color_hex)
  } catch {
    failed.value = true
  }
}
onMounted(() => {
  dialog.value?.showModal()
  show()
})
watch(current, (v) => view?.finish(v?.color_hex))
watch(model, show, { flush: 'post' })
onBeforeUnmount(() => {
  view?.dispose()
  dialog.value?.close()
})
</script>
<template>
  <dialog
    ref="dialog"
    class="showroom"
    aria-labelledby="view-title"
    @cancel.prevent="emit('close')"
    @click.self="emit('close')"
    @keydown.left.prevent="view?.rotate(-0.36)"
    @keydown.right.prevent="view?.rotate(0.36)"
  >
    <div class="studio-interior">
      <button class="studio-close" autofocus :aria-label="t('studio.close')" @click="emit('close')">
        <X />
      </button>
      <h2 id="view-title">{{ product.name }}</h2>
      <p>{{ t(failed ? 'studio.fallback' : 'studio.hint') }}</p>
      <div ref="target" class="render" :aria-label="t('studio.view')" role="img">
        <img v-if="failed" :src="current?.image_url || product.image_url" alt="" />
      </div>
      <div v-if="!failed" class="viewer-tools" dir="ltr">
        <button :aria-label="t('studio.left')" @click="view?.rotate(-0.4)"><RotateCcw :size="18" /></button>
        <button :aria-label="t('studio.reset')" @click="view?.reset()"><Focus :size="18" /></button>
        <button :aria-label="t('studio.right')" @click="view?.rotate(0.4)"><RotateCw :size="18" /></button>
      </div>
      <div v-if="variants.length" class="model-row">
        <button
          v-for="opt in variants"
          :key="opt.id"
          :aria-pressed="current?.id === opt.id"
          @click="emit('select', opt)"
        >
          <i v-if="opt.color_hex" :style="{ backgroundColor: opt.color_hex }" />{{ opt.title }}
        </button>
      </div>
      <div class="viewer-price" aria-live="polite">
        {{ Number(current?.price ?? product.price).toLocaleString('en-EG') }} EGP · {{ t('compare.stock') }}
        {{ current?.stock_qty ?? product.stock_qty }}
      </div>
      <small>{{ t('studio.note') }}</small>
      <NuxtLink
        class="primary-pill"
        :to="{ path: localePath('/products/' + product.slug), query: { variant: current?.id } }"
        @click="emit('close')"
        >{{ t('common.viewDetails') }}<ArrowRight :size="17"
      /></NuxtLink>
    </div>
  </dialog>
</template>
<style>
body:has(.showroom[open]) {
  overflow: hidden;
}
.showroom {
  padding: 0;
  border: none;
  border-radius: 24px;
  color: var(--ink);
  width: min(720px, 94vw);
  max-width: none;
  max-height: 94dvh;
  background: #fffdf5;
  overscroll-behavior: contain;
}
.showroom::backdrop {
  background: #131e15aa;
  backdrop-filter: blur(7px);
}
.studio-interior {
  position: relative;
  padding: 24px;
  text-align: center;
  background: radial-gradient(ellipse at 50% 45%, white 14%, #ebeade 90%);
}
.studio-close {
  position: absolute;
  inset-inline-end: 16px;
  top: 15px;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: white;
}
.studio-interior h2 {
  font-size: 23px;
  margin: 0 32px;
}
.studio-interior p,
.studio-interior small {
  color: var(--muted);
  font-size: 13px;
  margin: 5px 0 0;
  display: block;
}
.render {
  height: clamp(225px, 45dvh, 480px);
  cursor: grab;
  background: radial-gradient(ellipse 35% 6% at 50% 91%, #26395829, transparent);
}
.render:active {
  cursor: grabbing;
}
.render img {
  height: 100%;
  max-width: 100%;
  object-fit: contain;
  mix-blend-mode: multiply;
}
.viewer-tools,
.model-row {
  display: flex;
  justify-content: safe center;
  gap: 8px;
  overflow: auto;
}
.viewer-tools button {
  width: 38px;
  height: 38px;
  background: white;
  border-radius: 50%;
}
.viewer-tools button:hover {
  background: var(--blue);
  color: white;
}
.model-row i {
  width: 15px;
  height: 15px;
  border: 1px solid #0002;
  border-radius: 100%;
}
.viewer-price {
  margin-top: 12px;
  font-size: 14px;
  font-weight: bold;
}
.model-row {
  flex-wrap: wrap;
  margin: 14px 0;
}
.model-row button {
  border: 2px solid transparent;
  border-radius: 12px;
  padding: 9px 12px;
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 650;
  font-size: 13px;
  background: #fff;
}
.model-row button[aria-pressed='true'] {
  border-color: var(--blue);
}
.model-row img {
  width: 49px;
  height: 49px;
  display: block;
  object-fit: contain;
  border-radius: 8px;
}
.studio-interior .primary-pill {
  width: fit-content;
  margin: 14px auto 0;
  height: 43px;
}
@media (max-width: 650px) {
  .studio-interior {
    padding: 18px 13px;
  }
  .studio-interior h2 {
    font-size: 19px;
  }
  .model-row img {
    width: 40px;
    height: 40px;
  }
  .studio-interior small {
    font-size: 11px;
  }
}
</style>
