<script setup lang="ts">
import type { AssistantMessage } from '../composables/useAssistant'
import { cardKey, formatMoney, returnPath } from '../utils/assistantCore'

const props = defineProps<{ message: AssistantMessage }>()
const emit = defineEmits<{ confirm: []; cancel: []; ask: [text: string] }>()
const { t, locale, localePath } = useLocale()
const route = useRoute()

const action = computed(() => props.message.action)
const money = (value: string | number | undefined, currency = 'EGP') => (value === undefined ? '' : formatMoney(value, locale.value, currency))
const signInLink = computed(() => `${localePath('/auth/login')}?next=${encodeURIComponent(returnPath(route.fullPath))}`)
const offerTitle = (card: any) => (locale.value === 'ar' && card.title_ar) || card.title
const offerSubtitle = (card: any) => (locale.value === 'ar' && card.subtitle_ar) || card.subtitle
const offerLink = (url: string) => (url.startsWith('/') ? localePath(url.replace(/^\/(en|ar)(?=\/|$)/, '') || '/') : url)
</script>

<template>
  <div class="hp-msg" :class="[`hp-msg--${message.role}`, { 'hp-msg--error': message.error }]">
    <span class="hp-visually-hidden">{{ message.role === 'user' ? t('assistant.you') : t('assistant.assistant') }}:</span>
    <div v-if="message.image" class="hp-msg-photo">
      <img v-if="message.image.startsWith('data:')" :src="message.image" :alt="t('assistant.photoSent')">
      <span v-else>📷 {{ t('assistant.photoSent') }}</span>
    </div>
    <p v-if="message.text" class="hp-msg-text" dir="auto">{{ message.text }}</p>

    <div v-if="message.cards?.length" class="hp-cards">
      <template v-for="card in message.cards" :key="cardKey(card)">
        <NuxtLink v-if="card.type === 'product'" :to="localePath(`/products/${card.slug}`)" class="hp-card hp-card--product">
          <img :src="card.image_url" :alt="card.name" loading="lazy">
          <b>{{ card.name }}</b>
          <span class="hp-card-price">{{ money(card.price) }} <del v-if="card.compare_at_price">{{ money(card.compare_at_price) }}</del></span>
          <small :class="card.in_stock ? 'is-in' : 'is-out'">{{ card.in_stock ? t('assistant.inStock') : t('assistant.outOfStock') }}</small>
        </NuxtLink>

        <NuxtLink v-else-if="card.type === 'offer'" :to="offerLink(card.link_url)" class="hp-card hp-card--offer">
          <img :src="card.image_url" :alt="offerTitle(card)" loading="lazy">
          <span v-if="card.badge" class="hp-card-badge">{{ card.badge }}</span>
          <b>{{ offerTitle(card) }}</b>
          <small>{{ offerSubtitle(card) }}</small>
        </NuxtLink>

        <div v-else-if="card.type === 'order'" class="hp-card hp-card--order">
          <b>{{ card.order_number }}</b>
          <dl>
            <dt>{{ t('assistant.orderStatus') }}</dt><dd>{{ card.status_text }}</dd>
            <dt>{{ t('assistant.orderTotal') }}</dt><dd>{{ money(card.total, card.currency) }}</dd>
          </dl>
          <ul>
            <li v-for="(item, index) in card.items.slice(0, 3)" :key="index">{{ item.quantity }} × {{ item.name }}<template v-if="item.variant"> · {{ item.variant }}</template></li>
          </ul>
          <small v-for="addition in card.additions.filter(a => a.status === 'pending')" :key="addition.reference" class="hp-card-note">
            {{ t('assistant.pendingAddition', { amount: money(addition.amount, card.currency) }) }}
          </small>
          <button v-if="card.can_add_products" type="button" class="hp-chip" @click="emit('ask', t('assistant.addProductsPrompt', { order: card.order_number }))">
            {{ t('assistant.addProducts') }}
          </button>
        </div>
      </template>
    </div>

    <section v-if="action" class="hp-confirm" :class="`is-${message.actionState}`" :aria-label="action.kind === 'new_order' ? t('assistant.confirmNewOrder') : t('assistant.confirmAddition', { order: action.order_number || '' })">
      <h3>{{ action.kind === 'new_order' ? t('assistant.confirmNewOrder') : t('assistant.confirmAddition', { order: action.order_number || '' }) }}</h3>
      <ul class="hp-confirm-lines">
        <li v-for="(line, index) in action.lines" :key="index">
          <span>{{ line.quantity }} × {{ line.product_name }}<small v-if="line.variant_title"> · {{ line.variant_title }}</small></span>
          <b>{{ money(line.line_total, action.currency) }}</b>
        </li>
      </ul>
      <dl class="hp-confirm-totals">
        <template v-if="action.kind === 'new_order'">
          <dt>{{ t('assistant.subtotal') }}</dt><dd>{{ money(action.subtotal, action.currency) }}</dd>
          <dt>{{ t('assistant.shipping') }}</dt><dd>{{ Number(action.shipping_fee) === 0 ? t('assistant.free') : money(action.shipping_fee, action.currency) }}</dd>
        </template>
        <template v-else>
          <dt>{{ t('assistant.total') }}</dt><dd>{{ money(action.total, action.currency) }}</dd>
        </template>
        <dt class="hp-confirm-pay">{{ t('assistant.payNow') }}</dt><dd class="hp-confirm-pay">{{ money(action.pay_now, action.currency) }}</dd>
      </dl>
      <p v-if="action.kind === 'add_to_order'" class="hp-confirm-note">{{ action.mode === 'paid' ? t('assistant.payDifference') : t('assistant.unpaidChange') }}</p>
      <p v-if="action.shipping" class="hp-confirm-note">
        <b>{{ t('assistant.deliverTo') }}:</b> {{ action.shipping.name }}, {{ action.shipping.phone }}<br>{{ action.shipping.address }}, {{ action.shipping.city }}
      </p>
      <div v-if="message.actionState === 'pending' || message.actionState === 'working'" class="hp-confirm-buttons">
        <button type="button" class="hp-btn hp-btn--primary" :disabled="message.actionState === 'working'" @click="emit('confirm')">
          <HomepickLoader v-if="message.actionState === 'working'" size="inline" :label="t('assistant.thinking')" />
          <template v-else>{{ t('assistant.confirmAndPay') }}</template>
        </button>
        <button type="button" class="hp-btn" :disabled="message.actionState === 'working'" @click="emit('cancel')">{{ t('assistant.cancel') }}</button>
      </div>
    </section>

    <div v-if="message.payment" class="hp-payment">
      <a v-if="message.payment.url" :href="message.payment.url" class="hp-btn hp-btn--primary">{{ message.payment.text }}</a>
      <small>{{ t('assistant.paymentLater') }}</small>
    </div>

    <NuxtLink v-if="message.loginRequired" :to="signInLink" class="hp-btn hp-btn--primary hp-signin">{{ t('assistant.signIn') }}</NuxtLink>
  </div>
</template>
