/// <reference types="node" />
const apiTarget = process.env.API_INTERNAL_URL || 'http://localhost:8000'

export default defineNuxtConfig({
  compatibilityDate: '2026-11-01',
  nitro: { preset: 'bun' },
  devtools: { enabled: false },
  css: [
    '@fontsource-variable/manrope',
    '@fontsource/instrument-serif/latin-400-italic.css',
    '@fontsource-variable/noto-sans-arabic',
    '~/assets/css/main.css',
    '~/assets/css/studio.css',
    '~/assets/css/atelier.css',
  ],
  runtimeConfig: {
    apiInternalBase: process.env.NUXT_API_INTERNAL_BASE || 'http://localhost:8000',
    public: {
      demoCatalog: process.env.NODE_ENV !== 'production',
      brandName: process.env.NUXT_PUBLIC_BRAND_NAME || 'NOVA HOME',
    },
  },
  routeRules: {
    '/api/**': { proxy: `${apiTarget}/api/**` },
    '/media/**': { proxy: `${apiTarget}/media/**` },
  },
  app: {
    head: {
      link: [{ rel: 'icon', href: '/favicon.svg', type: 'image/svg+xml' }],
      title: 'NOVA HOME | Appliances for everyday living',
      meta: [
        {
          name: 'description',
          content:
            'Discover thoughtful home appliances, helpful service and convenient shopping at NOVA HOME.',
        },
        { name: 'theme-color', content: '#203927' },
      ],
    },
  },
})
