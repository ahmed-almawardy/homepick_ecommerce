<script setup lang="ts">
import { X, ZoomIn, ZoomOut } from '@lucide/vue'
import { photoZoom, type PhotoBox } from '~/utils/photoZoom'
const props = defineProps<{ src: string; alt: string }>()
const { t, isRtl } = useLocale()
const photo = ref<HTMLImageElement>()
const trigger = ref<HTMLButtonElement>()
const zoom = shallowRef<ReturnType<typeof photoZoom>>(null)
const full = ref(false)
const dialog = ref<HTMLDialogElement>()
const pane = ref<HTMLDivElement>()
const enlarged = ref(false)
function box(b: PhotoBox) {
  return { left: b.left + 'px', top: b.top + 'px', width: b.width + 'px', height: b.height + 'px' }
}
let frame = 0
let cursor: { x: number; y: number } | undefined
function stop() {
  if (frame) cancelAnimationFrame(frame)
  frame = 0
  cursor = undefined
  zoom.value = null
}
function position() {
  frame = 0
  const image = photo.value
  const stage = image?.closest('.market-media-stage')
  const layout = image?.closest('.market-product-layout')
  if (!image || !stage || !layout || !cursor || full.value) return stop()
  const rect = image.getBoundingClientRect()
  if (cursor.x < rect.left || cursor.x > rect.right || cursor.y < rect.top || cursor.y > rect.bottom)
    return stop()
  zoom.value = photoZoom(
    rect,
    stage.getBoundingClientRect(),
    layout.getBoundingClientRect(),
    { width: image.naturalWidth, height: image.naturalHeight },
    cursor,
    { width: document.documentElement.clientWidth, height: window.innerHeight },
    isRtl.value,
  )
}
function schedule() {
  if (cursor && !frame) frame = requestAnimationFrame(position)
}
function move(e: PointerEvent) {
  if (e.pointerType === 'touch' || full.value || !matchMedia('(any-hover: hover)').matches) return
  cursor = { x: e.clientX, y: e.clientY }
  schedule()
}
onMounted(() => {
  window.addEventListener('scroll', schedule, { passive: true })
  window.addEventListener('resize', stop)
  window.addEventListener('blur', stop)
})
onBeforeUnmount(() => {
  stop()
  window.removeEventListener('scroll', schedule)
  window.removeEventListener('resize', stop)
  window.removeEventListener('blur', stop)
  dialog.value?.close()
})
watch(() => props.src, stop)
function finish() {
  full.value = false
  trigger.value?.focus({ preventScroll: true })
}
async function open() {
  stop()
  enlarged.value = false
  full.value = true
  await nextTick()
  dialog.value?.showModal()
}
defineExpose({ open })
async function toggle(event?: MouseEvent) {
  const viewport = pane.value
  if (!viewport) return
  const bounds = viewport.getBoundingClientRect()
  const x = event?.detail ? (event.clientX - bounds.left) / bounds.width : 0.5
  const y = event?.detail ? (event.clientY - bounds.top) / bounds.height : 0.5
  enlarged.value = !enlarged.value
  await nextTick()
  viewport.scrollLeft = viewport.scrollWidth * x - viewport.clientWidth / 2
  viewport.scrollTop = viewport.scrollHeight * y - viewport.clientHeight / 2
}
let drag: { x: number; y: number; left: number; top: number } | undefined
let dragged = false
function startDrag(e: PointerEvent) {
  dragged = false
  if (!enlarged.value || e.pointerType !== 'mouse' || !pane.value || e.button !== 0) return
  drag = { x: e.clientX, y: e.clientY, left: pane.value.scrollLeft, top: pane.value.scrollTop }
}
function pan(e: PointerEvent) {
  const viewport = pane.value
  if (!drag || !viewport || !(e.buttons & 1)) return
  const x = drag.x - e.clientX,
    y = drag.y - e.clientY
  if (Math.hypot(x, y) > 3) {
    dragged = true
    ;(e.currentTarget as HTMLElement).setPointerCapture(e.pointerId)
    viewport.scrollLeft = drag.left + x
    viewport.scrollTop = drag.top + y
  }
}
function clickZoom(e: MouseEvent) {
  if (!dragged || !e.detail) void toggle(e)
  dragged = false
}
</script>
<template>
  <button
    ref="trigger"
    class="photo-trigger"
    type="button"
    :aria-label="t('photos.open')"
    aria-haspopup="dialog"
    @pointerenter="move"
    @pointermove="move"
    @pointerleave="stop"
    @pointercancel="stop"
    @keydown.esc="stop"
    @click="open"
  >
    <img
      ref="photo"
      class="market-main-image"
      :src="src"
      :alt="alt"
      draggable="false"
      @load="schedule"
      @error="stop"
    />
    <span v-if="zoom" class="photo-lens" :style="box(zoom.lens)" aria-hidden="true" />
  </button>
  <Teleport v-if="zoom" to="body">
    <div class="photo-preview" aria-hidden="true" :style="box(zoom.panel)">
      <img :src="src" alt="" :style="box(zoom.expanded)" draggable="false" />
    </div>
  </Teleport>
  <dialog
    v-if="full"
    ref="dialog"
    class="photo-dialog"
    :aria-label="alt"
    @close="finish"
    @click.self="dialog?.close()"
  >
    <div class="photo-toolbar">
      <strong>{{ alt }}</strong>
      <button type="button" :aria-label="t(enlarged ? 'photos.out' : 'photos.in')" @click="toggle()">
        <component :is="enlarged ? ZoomOut : ZoomIn" :size="21" />
      </button>
      <button type="button" autofocus :aria-label="t('photos.close')" @click="dialog?.close()">
        <X :size="22" />
      </button>
    </div>
    <div ref="pane" class="photo-pane" dir="ltr" tabindex="0" :aria-label="t('photos.pan')">
      <button
        type="button"
        class="photo-large"
        :class="{ enlarged }"
        :aria-label="t(enlarged ? 'photos.out' : 'photos.in')"
        @pointerdown="startDrag"
        @pointermove="pan"
        @pointerup="drag = undefined"
        @pointercancel="drag = undefined"
        @click="clickZoom"
      >
        <img :src="src" :alt="alt" draggable="false" />
      </button>
    </div>
  </dialog>
</template>
<style scoped>
.photo-trigger {
  position: absolute;
  inset: 11% 6% 15%;
  border: 0;
  background: transparent;
  padding: 0;
  cursor: zoom-in;
  mix-blend-mode: multiply;
}
.photo-trigger .market-main-image {
  display: block;
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: contain;
  padding: 0 !important;
  pointer-events: none;
  user-select: none;
}
.photo-lens {
  position: absolute;
  pointer-events: none;
  border: 1px solid #416fa482;
  background:
    radial-gradient(#27568b78 0.8px, transparent 1px) 0 0/4px 4px,
    #92bfea42;
}
.photo-preview {
  position: fixed;
  z-index: 80;
  overflow: hidden;
  pointer-events: none;
  background: white;
  box-shadow:
    0 5px 28px #142a1b26,
    0 0 0 1px #27382b26;
  border-radius: 12px;
}
.photo-preview img {
  position: absolute;
  display: block;
  max-width: none;
  max-height: none;
}
:global(body:has(.photo-dialog[open])) {
  overflow: hidden;
}
.photo-dialog {
  width: min(1100px, 96vw);
  height: min(950px, 94dvh);
  max-width: none;
  max-height: none;
  padding: 0;
  border: 0;
  border-radius: 20px;
  color: var(--ink);
  overflow: hidden;
  background: white;
}
.photo-dialog::backdrop {
  background: #101f17aa;
  backdrop-filter: blur(5px);
}
.photo-toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 16px;
  height: 68px;
  background: var(--paper);
  border-bottom: 1px solid var(--line);
}
.photo-toolbar strong {
  margin-inline-end: auto;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.photo-toolbar button {
  display: grid;
  place-items: center;
  border-radius: 50%;
  background: #fff;
  border: 1px solid var(--line);
  width: 40px;
  height: 40px;
  flex: none;
  color: var(--forest);
}
.photo-toolbar button:hover {
  background: var(--lime);
}
.photo-pane {
  width: 100%;
  height: calc(100% - 68px);
  overflow: auto;
  overscroll-behavior: contain;
}
.photo-large {
  display: block;
  padding: 0;
  border: 0;
  background: white;
  width: 100%;
  height: 100%;
  cursor: zoom-in;
  user-select: none;
}
.photo-large.enlarged {
  width: 250%;
  height: 250%;
  cursor: grab;
}
.photo-large.enlarged:active {
  cursor: grabbing;
}
.photo-large img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: contain;
  pointer-events: none;
}
</style>
