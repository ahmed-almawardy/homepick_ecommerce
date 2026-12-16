import { describe, expect, it } from 'vitest'
import { addCartProduct, cartCount, cartSubtotal, removeCartProduct, updateCartProduct } from '../../app/composables/cartCore'
import type { CartProduct } from '../../app/composables/cartCore'

const kettle: CartProduct = {
  id: 'p-1', slug: 'test-kettle', name: 'Test Kettle', price: '1250.50', stock_qty: 5,
}
const fan: CartProduct = {
  id: 'p-2', slug: 'test-fan', name: 'Test Fan', price: 2000, stock_qty: 3,
}

describe('cartCore', () => {
  it('adds a product and calculates count and subtotal', () => {
    const lines = addCartProduct([], kettle, 2)
    expect(cartCount(lines)).toBe(2)
    expect(cartSubtotal(lines)).toBe(2501)
  })

  it('merges duplicate products and caps quantity at 20', () => {
    const highStockKettle = { ...kettle, stock_qty: 50 }
    const once = addCartProduct([], highStockKettle, 12)
    const twice = addCartProduct(once, highStockKettle, 12)
    expect(twice).toHaveLength(1)
    expect(twice[0]?.quantity).toBe(20)
  })

  it('never lets the cart quantity exceed available stock', () => {
    const once = addCartProduct([], kettle, 20)
    expect(once[0]?.quantity).toBe(5)
    expect(updateCartProduct(once, kettle.id, 8)[0]?.quantity).toBe(5)
  })

  it('updates or removes a line when its quantity reaches zero', () => {
    const lines = addCartProduct([], kettle)
    expect(updateCartProduct(lines, kettle.id, 4)[0]?.quantity).toBe(4)
    expect(updateCartProduct(lines, kettle.id, 0)).toEqual([])
    expect(updateCartProduct(lines, kettle.id, Number.NaN)).toEqual(lines)
  })

  it('removes only the selected product and retains other lines', () => {
    const lines = addCartProduct(addCartProduct([], kettle), fan)
    const next = removeCartProduct(lines, kettle.id)
    expect(next).toHaveLength(1)
    expect(next[0]?.product.id).toBe(fan.id)
  })
})

it('keeps different variants of the same product as separate cart lines', async () => {
  const { cartProductKey } = await import('../../app/composables/cartCore')
  const silver = { ...kettle, variant_id: 'variant-silver', variant_title: 'Silver', price: 1200 }
  const black = { ...kettle, variant_id: 'variant-black', variant_title: 'Black', price: 1300 }
  const lines = addCartProduct(addCartProduct([], silver), black, 2)
  expect(lines).toHaveLength(2)
  expect(cartSubtotal(lines)).toBe(3800)
  const updated = updateCartProduct(lines, cartProductKey(silver), 3)
  expect(updated.find(line => line.product.variant_id === 'variant-silver')?.quantity).toBe(3)
  expect(updated.find(line => line.product.variant_id === 'variant-black')?.quantity).toBe(2)
})


it('supports repeated add, plus, minus and explicit removal for one cart line', () => {
  let lines = addCartProduct([], kettle)
  lines = addCartProduct(lines, kettle)
  expect(lines[0]?.quantity).toBe(2)
  lines = updateCartProduct(lines, kettle.id, (lines[0]?.quantity || 0) + 1)
  expect(lines[0]?.quantity).toBe(3)
  lines = updateCartProduct(lines, kettle.id, (lines[0]?.quantity || 0) - 1)
  expect(lines[0]?.quantity).toBe(2)
  lines = removeCartProduct(lines, kettle.id)
  expect(lines).toEqual([])
})
