import { addCartProduct, cartCount, cartProductKey, cartSubtotal, removeCartProduct, updateCartProduct } from './cartCore'
import type { CartLine, CartProduct } from './cartCore'


export function useCart() {
  const lines = useState<CartLine[]>('nova-cart-lines', () => [])
  const ready = useState<boolean>('nova-cart-ready', () => false)
  const pulse = useState<number>('nova-cart-pulse', () => 0)

  onMounted(() => {
    if (ready.value) return
    try {
      const stored = localStorage.getItem('nova-home-cart')
      if (stored) {
        const parsed = JSON.parse(stored) as CartLine[]
        // Existing carts created before variant support remain compatible.
        lines.value = Array.isArray(parsed) ? parsed : []
      }
    } catch {
      lines.value = []
    }
    ready.value = true
  })

  const persist = () => {
    if (import.meta.client) localStorage.setItem('nova-home-cart', JSON.stringify(lines.value))
  }
  const count = computed(() => cartCount(lines.value))
  const subtotal = computed(() => cartSubtotal(lines.value))

  function add(product: CartProduct, quantity = 1): boolean {
    const next = addCartProduct(lines.value, product, quantity)
    if (next === lines.value) return false
    lines.value = next
    pulse.value += 1
    persist()
    return true
  }
  function key(product: CartProduct) { return cartProductKey(product) }
  function update(productKey: string, quantity: number) {
    const next = updateCartProduct(lines.value, productKey, quantity)
    if (next === lines.value) return
    lines.value = next
    pulse.value += 1
    persist()
  }
  function remove(productKey: string) {
    const next = removeCartProduct(lines.value, productKey)
    if (next === lines.value) return
    lines.value = next
    pulse.value += 1
    persist()
  }
  function clear() {
    if (!lines.value.length) return
    lines.value = []
    pulse.value += 1
    persist()
  }
  return { lines, count, subtotal, pulse, add, key, update, remove, clear }
}
