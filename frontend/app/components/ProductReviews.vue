<script setup lang="ts">
import { BadgeCheck, MessageSquareText, Star, PenLine } from '@lucide/vue'
import type { ProductDetail, ProductVariant } from '~/utils/catalog'
import { demoReviews, type ReviewPage } from '~/utils/reviews'
const props = defineProps<{ product: ProductDetail; variant: ProductVariant | null }>()
const emit = defineEmits<{ submitted: [] }>()
const { t, locale, localePath } = useLocale()
const api = useStoreApi()
const auth = useAuth()
const route = useRoute()
const demo = props.product.id.startsWith('demo-')
const endpoint = '/products/' + encodeURIComponent(props.product.slug) + '/reviews'
const selected = computed(() => props.variant?.id ?? null)
const narrow = ref(false)
const page = ref(1)
const filter = computed(() => (narrow.value ? selected.value : null))
const key = computed(() => 'reviews-' + props.product.id + '-' + (filter.value ?? 'all') + '-' + page.value)
const {
  data: reviews,
  status,
  refresh,
} = await useAsyncData<ReviewPage>(key, async () => {
  if (demo) {
    const items = demoReviews(props.product).filter((row) => !filter.value || row.variant_id === filter.value)
    return { items: items.slice(6 * (page.value - 1), 6 * page.value), total: items.length }
  }
  return api<ReviewPage>(endpoint, { query: { page: page.value, variant_id: filter.value || undefined } })
})
const checking = ref(!demo)
const guest = ref(false)
const checkFailed = ref(false)
const purchases = ref<Array<string | null>>([])
const written = ref<Array<string | null>>([])
const posted = ref(false)
const composing = ref(false)
const sending = ref(false)
const error = ref('')
const stars = ref(0)
const note = ref('')
const hover = ref(0)
const allowed = computed(
  () =>
    !demo &&
    !checking.value &&
    !guest.value &&
    !checkFailed.value &&
    purchases.value.includes(selected.value) &&
    !written.value.includes(selected.value),
)
const login = computed(() => ({
  path: localePath('/auth/login'),
  query: {
    next: route.path + (selected.value ? '?variant=' + encodeURIComponent(selected.value) : '') + '#reviews',
  },
}))
type Access = { purchased: Array<string | null>; reviewed: Array<string | null> }
async function check() {
  if (demo) return
  checking.value = true
  checkFailed.value = false
  guest.value = false
  const get = () => api<Access>(endpoint + '/eligibility', { credentials: 'include' })
  try {
    let result: Access
    try {
      result = await get()
    } catch (e: any) {
      if (e.response?.status !== 401) throw e
      if (!(await auth.refreshMe())) {
        guest.value = true
        return
      }
      result = await get()
    }
    purchases.value = result.purchased
    written.value = result.reviewed
  } catch {
    checkFailed.value = true
  } finally {
    checking.value = false
  }
}
onMounted(check)
function reset() {
  composing.value = false
  stars.value = 0
  hover.value = 0
  note.value = ''
  error.value = ''
}
watch(selected, () => {
  reset()
  posted.value = false
  page.value = 1
})
function changeFilter(value: boolean) {
  page.value = 1
  narrow.value = value
}
async function post() {
  if (!allowed.value || sending.value || !stars.value || !note.value.trim()) return
  const variantId = selected.value
  sending.value = true
  error.value = ''
  try {
    await api(endpoint, {
      method: 'POST',
      credentials: 'include',
      body: { variant_id: variantId, rating: stars.value, comment: note.value.trim() },
    })
    written.value = [...written.value, variantId]
    if (variantId === selected.value) {
      reset()
      posted.value = true
    }
    emit('submitted')
    page.value = 1
    await nextTick()
    await refresh()
  } catch (e: any) {
    const code = e.response?.status
    if ([401, 403, 409].includes(code)) {
      reset()
      if (code === 401) guest.value = true
      else if (code === 409) written.value = [...written.value, variantId]
      else purchases.value = purchases.value.filter((id) => id !== variantId)
    } else error.value = t('reviews.postError')
  } finally {
    sending.value = false
  }
}
function date(value: string) {
  return new Intl.DateTimeFormat(locale.value === 'ar' ? 'ar-EG' : 'en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    timeZone: 'UTC',
  }).format(new Date(value))
}
</script>
<template>
  <section id="reviews" class="reviews" aria-labelledby="review-heading">
    <div class="score-panel">
      <h2 id="review-heading">{{ t('reviews.heading') }}</h2>
      <div class="score-line">
        <b>{{ product.rating_count ? product.rating_average?.toFixed(1) : '—' }}</b>
        <div>
          <ReviewStars :value="product.rating_average" /><small>{{
            product.rating_count
              ? t(product.rating_count === 1 ? 'reviews.single' : 'reviews.count', {
                  count: product.rating_count,
                })
              : t('reviews.none')
          }}</small>
        </div>
      </div>
      <div v-if="variant" class="option-score">
        <span>{{ variant.title }}</span>
        <span v-if="variant.rating_count"
          ><Star :size="15" fill="currentColor" />{{ variant.rating_average?.toFixed(1) }} ({{
            variant.rating_count
          }})</span
        ><span v-else>{{ t('reviews.none') }}</span>
      </div>
      <p v-if="demo">{{ t('reviews.demo') }}</p>
      <HomepickLoader v-else-if="checking" size="inline" :label="t('compare.loading')" />
      <p v-else-if="checkFailed">
        {{ t('reviews.checkError') }}
        <button class="review-link" @click="check">{{ t('reviews.retry') }}</button>
      </p>
      <p v-else-if="guest">
        {{ t('reviews.policy') }}
        <NuxtLink class="review-link" :to="login">{{ t('reviews.signin') }}</NuxtLink>
      </p>
      <p v-else-if="posted || written.includes(selected)" class="published" role="status">
        <BadgeCheck :size="19" />{{ t(posted ? 'reviews.thanks' : 'reviews.already') }}
      </p>
      <template v-else-if="allowed">
        <button v-if="!composing" class="primary-pill write-review" @click="composing = true">
          <PenLine :size="17" />{{ t('reviews.write') }}
        </button>
        <form v-else class="review-form" @submit.prevent="post">
          <fieldset :disabled="sending">
            <legend>{{ t('reviews.rating') }}</legend>
            <div class="choose-stars" @pointerleave="hover = 0">
              <label v-for="n in 5" :key="n" @pointerenter="hover = n">
                <input
                  v-model="stars"
                  type="radio"
                  name="review-stars"
                  :aria-label="t('reviews.score', { value: n })"
                  :value="n"
                  required
                  @change="hover = 0"
                />
                <Star
                  :size="28"
                  :class="{ lit: n <= (hover || stars) }"
                  fill="currentColor"
                  :stroke-width="1"
                />
              </label>
            </div>
            <label for="review-comment">{{ t('reviews.comment') }}</label>
            <textarea
              id="review-comment"
              v-model="note"
              required
              maxlength="2000"
              rows="4"
              :placeholder="t('reviews.hint')"
            />
            <small>{{ note.length }} / 2000</small>
            <p>{{ t('reviews.privacy') }}</p>
            <p v-if="error" role="alert">{{ error }}</p>
            <div class="review-actions">
              <button class="primary-pill" type="submit" :disabled="!stars || !note.trim() || sending">
                {{ t(sending ? 'reviews.sending' : 'reviews.post') }}
              </button>
              <button type="button" class="review-link" @click="reset">{{ t('reviews.cancel') }}</button>
            </div>
          </fieldset>
        </form>
      </template>
      <p v-else>{{ t(purchases.length ? 'reviews.other' : 'reviews.policy') }}</p>
    </div>
    <div class="review-feed">
      <div v-if="variant" class="review-filters">
        <button type="button" :aria-pressed="!narrow" @click="changeFilter(false)">
          {{ t('reviews.all') }} ({{ product.rating_count || 0 }})
        </button>
        <button type="button" :aria-pressed="narrow" @click="changeFilter(true)">
          {{ variant.title }} ({{ variant.rating_count || 0 }})
        </button>
      </div>
      <HomepickLoader v-if="status === 'pending'" :label="t('compare.loading')" />
      <p v-else-if="status === 'error'">
        {{ t('reviews.error') }}
        <button class="review-link" @click="refresh()">{{ t('reviews.retry') }}</button>
      </p>
      <template v-else-if="reviews?.items.length">
        <article v-for="row in reviews.items" :key="row.id" class="customer-review">
          <header>
            <ReviewStars :value="row.rating" /><span
              ><BadgeCheck v-if="!demo" :size="15" />{{
                t(demo ? 'reviews.example' : 'reviews.verified')
              }}</span
            ><time :datetime="row.created_at">{{ date(row.created_at) }}</time>
          </header>
          <small v-if="row.variant_title">{{ row.variant_title }}</small>
          <p dir="auto">{{ row.comment }}</p>
        </article>
        <div v-if="reviews.total > 6" class="review-actions">
          <button class="review-link" :disabled="page <= 1" @click="page--">{{ t('studio.prev') }}</button>
          <span>{{ page }} / {{ Math.ceil(reviews.total / 6) }}</span>
          <button class="review-link" :disabled="page * 6 >= reviews.total" @click="page++">
            {{ t('studio.next') }}
          </button>
        </div>
      </template>
      <div class="no-comments" v-else>
        <MessageSquareText :size="27" />{{ t(narrow ? 'reviews.empty' : 'reviews.none') }}
      </div>
    </div>
  </section>
</template>
<style scoped>
.reviews {
  display: grid;
  grid-template-columns: minmax(275px, 32%) minmax(0, 1fr);
  gap: clamp(24px, 4vw, 70px);
  margin: 44px 0;
  scroll-margin: 24px;
  align-items: start;
}
.score-panel {
  background: #f0f1e7;
  border-radius: 22px;
  padding: clamp(18px, 2vw, 32px);
  overflow-wrap: anywhere;
}
.score-panel h2 {
  font-size: clamp(21px, 1.8vw, 30px);
  font-weight: 750;
  letter-spacing: -0.04em;
  margin: 0;
}
.score-line,
.option-score,
.option-score span,
.published,
.review-filters,
.customer-review header,
.customer-review header span,
.review-actions,
.choose-stars {
  display: flex;
  align-items: center;
  gap: 10px;
}
.score-line {
  gap: 16px;
  margin: 12px 0 20px;
}
.score-line b {
  font-size: 44px;
  line-height: 1.25;
  letter-spacing: -0.05em;
}
.score-line small,
.review-form small,
.customer-review small {
  display: block;
  font-size: 13px;
  color: var(--muted);
}
.option-score {
  padding: 14px 0;
  border-block: 1px solid #d5dacb;
  justify-content: space-between;
  font-size: 14px;
  font-weight: 700;
}
.option-score span:last-child {
  gap: 4px;
  flex: none;
  font-size: 13px;
}
.option-score svg {
  color: #d48d0c;
}
.score-panel p,
.review-feed > p {
  line-height: 1.65;
  font-size: 14px;
  color: var(--muted);
  margin: 16px 0 0;
}
.score-panel .published {
  color: #1f623a;
  font-weight: 700;
}
.review-link {
  color: var(--forest);
  font-weight: 700;
  text-decoration: underline;
  text-underline-offset: 3px;
  background: none;
  border: none;
  padding: 0;
}
.review-link:disabled,
.primary-pill:disabled {
  opacity: 0.46;
  cursor: default;
}
.write-review,
.review-form {
  margin-top: 20px;
}
.review-form fieldset {
  padding: 0;
  margin: 0;
  border: 0;
  min-width: 0;
  font-weight: 700;
  font-size: 14px;
}
.choose-stars {
  gap: 1px;
  margin: 6px 0 12px;
}
.choose-stars label {
  position: relative;
  padding: 3px;
  color: #c8ccbe;
  cursor: pointer;
}
.choose-stars input {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  opacity: 0;
  cursor: pointer;
  margin: 0;
}
.choose-stars .lit {
  color: #da9116;
}
.choose-stars label:focus-within {
  outline: 2px solid var(--forest);
  border-radius: 6px;
}
.review-form textarea {
  width: 100%;
  padding: 12px;
  border: 1px solid #d2daca;
  border-radius: 12px;
  resize: vertical;
  background: white;
  font: inherit;
  font-weight: 500;
  margin: 8px 0;
}
.review-form p {
  font-size: 13px;
  font-weight: 500;
  margin-top: 6px;
}
.review-actions {
  margin-top: 18px;
  gap: 16px;
  flex-wrap: wrap;
  font-size: 14px;
}
.review-actions .primary-pill {
  height: 42px;
  padding-inline: 16px;
}
.review-filters {
  flex-wrap: wrap;
  margin-bottom: 9px;
}
.review-filters button {
  padding: 9px 16px;
  border-radius: 24px;
  border: 1px solid var(--line);
  background: white;
  color: var(--ink);
  font-size: 13px;
  font-weight: 700;
  overflow-wrap: anywhere;
}
.review-filters button[aria-pressed='true'] {
  background: var(--forest);
  color: white;
  border-color: var(--forest);
}
.customer-review {
  padding: 22px 0;
  border-bottom: 1px solid var(--line);
}
.customer-review header {
  font-size: 12px;
  flex-wrap: wrap;
  gap: 12px;
}
.customer-review header span {
  color: #31643a;
  font-weight: 700;
  gap: 5px;
}
.customer-review time {
  color: var(--muted);
  margin-inline-start: auto;
}
.customer-review small {
  margin-top: 9px;
}
.customer-review p {
  margin: 10px 0 0;
  line-height: 1.7;
  font-size: 15px;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.no-comments {
  display: grid;
  justify-items: center;
  gap: 12px;
  padding: 48px 0;
  color: var(--muted);
  font-size: 15px;
}
@media (max-width: 760px) {
  .reviews {
    grid-template-columns: 1fr;
    margin: 30px 0;
    gap: 18px;
  }
  .customer-review header {
    gap: 7px;
  }
  .review-filters button {
    padding-inline: 12px;
  }
}
</style>
