<script setup lang="ts">
import { Share2, X, Check, Copy } from '@lucide/vue'
import type { ProductDetail, ProductVariant } from '~/utils/catalog'
const props = defineProps<{ product: ProductDetail; variant?: ProductVariant }>()
const { t, localePath } = useLocale()
const url = ref('')
const dialog = ref<HTMLDialogElement>()
const link = ref<HTMLInputElement>()
const state = ref<'ready' | 'copied' | 'manual'>('ready')
const native = ref(false)
const title = computed(() => [props.product.name, props.variant?.title].filter(Boolean).join(' · '))
async function show() {
  const address = new URL(
    localePath('/products/' + encodeURIComponent(props.product.slug)),
    window.location.origin,
  )
  if (props.variant) address.searchParams.set('variant', props.variant.id)
  url.value = address.href
  state.value = 'ready'
  native.value = typeof navigator.share === 'function'
  await nextTick()
  dialog.value?.showModal()
}
async function copy() {
  try {
    await navigator.clipboard.writeText(url.value)
    state.value = 'copied'
  } catch {
    state.value = 'manual'
    link.value?.focus()
    link.value?.select()
  }
}
async function share() {
  try {
    await navigator.share({ title: title.value, url: url.value })
    dialog.value?.close()
  } catch (error) {
    if ((error as Error).name !== 'AbortError') await copy()
  }
}
</script>
<template>
  <button
    class="share-icon"
    type="button"
    :title="t('reviews.share')"
    :aria-label="t('reviews.share') + ' · ' + (variant?.title || product.name)"
    aria-haspopup="dialog"
    @click.stop="show"
  >
    <Share2 :size="15" />
  </button>
  <dialog
    v-if="url"
    ref="dialog"
    class="share-dialog"
    :aria-label="t('reviews.share')"
    @close="url = ''"
    @click.self="dialog?.close()"
  >
    <section>
      <header>
        <strong>{{ t('reviews.share') }}</strong
        ><button type="button" autofocus @click="dialog?.close()" :aria-label="t('reviews.close')">
          <X :size="20" />
        </button>
      </header>
      <div>
        <img
          :src="
            variant?.image_url || variant?.media?.find((m) => m.type === 'image')?.url || product.image_url
          "
          alt=""
        /><b>{{ title }}</b>
      </div>
      <input
        ref="link"
        :aria-label="t('reviews.link')"
        :value="url"
        dir="ltr"
        readonly
        @click="link?.select()"
      />
      <footer>
        <button type="button" class="primary-pill copy-link" @click="copy">
          <component :is="state === 'copied' ? Check : Copy" :size="17" />{{
            t(state === 'copied' ? 'reviews.copied' : 'reviews.copy')
          }}
        </button>
        <button type="button" class="primary-pill native-link" v-if="native" @click="share">
          <Share2 :size="17" />{{ t('reviews.more') }}
        </button>
      </footer>
      <small role="status" v-if="state === 'manual'">{{ t('reviews.manual') }}</small>
    </section>
  </dialog>
</template>
<style scoped>
.share-icon,
.share-dialog header button {
  display: grid;
  place-items: center;
  flex: none;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  border: 1px solid #dde1d7;
  background: white;
  color: var(--forest);
  padding: 0;
}
.share-icon:hover,
.share-icon:focus-visible {
  background: var(--lime);
}
.share-dialog {
  border: 0;
  background: var(--paper);
  color: var(--ink);
  padding: 0;
  border-radius: 20px;
  width: min(440px, 94vw);
  max-width: none;
  box-shadow: 0 12px 48px #0b25162b;
}
.share-dialog::backdrop {
  background: #0b1a11a8;
  backdrop-filter: blur(4px);
}
.share-dialog section {
  padding: 23px;
}
.share-dialog :is(header, section > div, footer) {
  display: flex;
  align-items: center;
  gap: 14px;
}
.share-dialog header {
  justify-content: space-between;
  font-size: 21px;
  letter-spacing: -0.03em;
}
.share-dialog section > div {
  margin: 18px 0;
  font-size: 15px;
}
.share-dialog img {
  width: 76px;
  height: 76px;
  object-fit: contain;
  mix-blend-mode: multiply;
}
.share-dialog input {
  background: white;
  border: 1px solid var(--line);
  width: 100%;
  padding: 12px;
  border-radius: 10px;
  color: var(--muted);
  font-size: 14px;
}
.share-dialog footer {
  margin-top: 15px;
  gap: 8px;
  flex-wrap: wrap;
}
.share-dialog footer button {
  flex: 1;
  white-space: nowrap;
  padding: 0 15px;
  height: 42px;
}
.share-dialog .native-link {
  background: var(--lime);
  color: var(--forest);
}
.share-dialog small {
  display: block;
  margin-top: 12px;
}
</style>
