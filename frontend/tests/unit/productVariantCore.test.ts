import { describe, expect, it } from 'vitest'
import {
  buildProductGallery,
  clampOrderQuantity,
  maximumOrderQuantity,
  resolveSelectedVariant,
} from '../../app/composables/productVariantCore'

const variants = [
  { id: 'silver', title: 'Silver / LPG', is_active: true, is_default: true, price: 13999, stock_qty: 5 },
  { id: 'black', title: 'Black / Natural Gas', is_active: true, is_default: false, price: 15499, stock_qty: 2 },
  { id: 'archived', title: 'Archived option', is_active: false, is_default: false, price: 1, stock_qty: 100 },
]

describe('product variant selection and media', () => {
  it('uses the requested active variant and falls back to the active default', () => {
    expect(resolveSelectedVariant(variants, 'black')?.price).toBe(15499)
    expect(resolveSelectedVariant(variants, 'archived')?.id).toBe('silver')
    expect(resolveSelectedVariant(variants)?.id).toBe('silver')
    expect(resolveSelectedVariant([])).toBeNull()
  })

  it('changes option-specific gallery while retaining shared product photos', () => {
    const gallery = buildProductGallery(
      [
        { type: 'image', url: '/media/black-front.webp', sort_order: 1 },
        { type: 'video', url: '/media/black-demo.mp4', sort_order: 2 },
      ],
      [
        { type: 'image', url: '/media/product-detail.webp', sort_order: 1 },
        { type: 'image', url: '/media/product-detail.webp', sort_order: 3 },
        { type: 'image', url: '/media/product-box.webp', sort_order: 2 },
      ],
      '/media/black-front.webp',
      'Gas cooker',
    )
    expect(gallery.map(item => item.url)).toEqual([
      '/media/black-front.webp',
      '/media/black-demo.mp4',
      '/media/product-detail.webp',
      '/media/product-box.webp',
    ])
  })

  it('limits purchase quantity to available selected-variant stock and max twenty', () => {
    expect(maximumOrderQuantity(3)).toBe(3)
    expect(maximumOrderQuantity(90)).toBe(20)
    expect(clampOrderQuantity(8, 3)).toBe(3)
    expect(clampOrderQuantity(0, 8)).toBe(1)
  })
})
