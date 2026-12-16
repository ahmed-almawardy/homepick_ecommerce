import { demoReviews, score, type Rating } from './reviews'
type ProductMedia = { type: 'image' | 'video'; url: string; alt?: string; sort_order?: number }
export type ProductVariant = Rating & {
  id: string
  sku: string
  title: string
  color_name?: string | null
  color_hex?: string | null
  price: string | number
  compare_at_price?: string | number | null
  stock_qty: number
  description?: string
  attributes?: Record<string, string>
  media?: ProductMedia[]
  image_url?: string
  position?: number
  is_default?: boolean
  is_active?: boolean
}
export type ProductDetail = Rating & {
  id: string
  sku: string
  slug: string
  name: string
  brand?: string | null
  category: string
  description: string
  price: string | number
  compare_at_price?: string | number | null
  stock_qty: number
  image_url: string
  images?: ProductMedia[]
  variants?: ProductVariant[]
  featured?: boolean
  badge?: string | null
  specifications?: Record<string, string>
}

import fixture from './catalog.json'
export const fallbackProducts: Record<string, ProductDetail> = Object.fromEntries(
  fixture.map((p, i) => [
    p.slug,
    {
      ...p,
      id: 'demo-' + (i + 1),
      variants: p.variants.map((v) => ({
        ...v,
        id:
          v.sku === 'NH-CK-5B-LPG'
            ? 'demo-cooker-lpg'
            : v.sku === 'NH-CK-5B-NG'
              ? 'demo-cooker-natural-gas'
              : 'demo-' + v.sku,
      })),
    },
  ]),
) as unknown as Record<string, ProductDetail>
for (const p of Object.values(fallbackProducts)) {
  const rows = demoReviews(p)
  Object.assign(p, score(rows))
  for (const option of p.variants || [])
    Object.assign(option, score(rows.filter((row) => row.variant_id === option.id)))
}
export const samples = Object.values(fallbackProducts).map((p) => ({
  ...p,
  has_variants: !!p.variants?.length,
}))
export const demoSpecs = (product: ProductDetail) => {
  const sample = fallbackProducts[product.slug]
  return sample?.sku === product.sku ? sample.specifications : undefined
}
