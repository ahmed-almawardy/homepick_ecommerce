<script setup lang="ts">
import { Truck, ShieldCheck, Headphones } from '@lucide/vue'
const benefits = [
  ['delivery', Truck],
  ['payment', ShieldCheck],
  ['support', Headphones],
] as const
const { t, localePath } = useLocale()
</script>
<template>
  <footer class="nova-footer">
    <div class="container promises">
      <div v-for="[key, icon] in benefits" :key="key">
        <component :is="icon" />
        <div>
          <b>{{ t('footer.' + key) }}</b
          ><small>{{ t('footer.' + key + 'Text') }}</small>
        </div>
      </div>
    </div>
    <div class="container footer-row">
      <NuxtLink :to="localePath('/')"><HomepickMark /></NuxtLink>
      <NuxtLink :to="localePath('/products')">{{ t('footer.allProducts') }}</NuxtLink>
      <NuxtLink :to="localePath('/account')">{{ t('nav.account') }}</NuxtLink>
      <NuxtLink :to="localePath('/cart')">{{ t('nav.cart') }}</NuxtLink>
      <small>© {{ new Date().getFullYear() }} Homepick</small>
    </div>
  </footer>
</template>
