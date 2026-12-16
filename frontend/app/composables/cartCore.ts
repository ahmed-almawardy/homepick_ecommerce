export interface CartProduct {
  id: string
  slug: string
  name: string
  price: number | string
  image_url?: string
  category?: string
  stock_qty?: number
  variant_id?: string | null
  variant_title?: string | null
  variant_sku?: string | null
  color_name?: string | null
  color_hex?: string | null
  attributes?: Record<string, string>
}

export interface CartLine {
  product: CartProduct
  quantity: number
}

const MAX_LINE_QUANTITY = 20

export function cartProductKey(product: CartProduct): string {
  return `${product.id}::${product.variant_id || 'base'}`
}

export function addCartProduct(
  lines: CartLine[],
  product: CartProduct,
  quantity = 1,
): CartLine[] {
  if (product.stock_qty !== undefined && product.stock_qty <= 0) return lines
  const requested = Number.isFinite(quantity) ? Math.floor(quantity) : 1
  const safeQuantity = Math.max(1, Math.min(requested, MAX_LINE_QUANTITY, product.stock_qty ?? MAX_LINE_QUANTITY))
  const key = cartProductKey(product)
  const existing = lines.find((line) => cartProductKey(line.product) === key)
  if (existing) {
    const nextQuantity = Math.min(existing.quantity + safeQuantity, MAX_LINE_QUANTITY, product.stock_qty ?? MAX_LINE_QUANTITY)
    if (nextQuantity === existing.quantity) return lines
    return lines.map((line) => cartProductKey(line.product) === key
      ? { ...line, product, quantity: nextQuantity }
      : line)
  }
  return [...lines, { product, quantity: safeQuantity }]
}

export function updateCartProduct(lines: CartLine[], productKey: string, quantity: number): CartLine[] {
  if (!Number.isFinite(quantity)) return lines
  const matches = (line: CartLine) => cartProductKey(line.product) === productKey || (line.product.id === productKey && !line.product.variant_id)
  if (quantity <= 0) return lines.filter((line) => !matches(line))
  const safeQuantity = Math.min(Math.floor(quantity), MAX_LINE_QUANTITY)
  let changed = false
  const next = lines.map((line) => {
    if (!matches(line)) return line
    const nextQuantity = Math.min(safeQuantity, line.product.stock_qty ?? MAX_LINE_QUANTITY)
    if (nextQuantity === line.quantity) return line
    changed = true
    return { ...line, quantity: nextQuantity }
  })
  return changed ? next : lines
}

export function removeCartProduct(lines: CartLine[], productKey: string): CartLine[] {
  const next = lines.filter((line) => cartProductKey(line.product) !== productKey && !(line.product.id === productKey && !line.product.variant_id))
  return next.length === lines.length ? lines : next
}

export function cartCount(lines: CartLine[]): number {
  return lines.reduce((sum, line) => sum + line.quantity, 0)
}

export function cartSubtotal(lines: CartLine[]): number {
  return lines.reduce((sum, line) => sum + Number(line.product.price) * line.quantity, 0)
}
