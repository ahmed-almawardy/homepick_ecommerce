export interface ProductMediaAsset {
  type: 'image' | 'video'
  url: string
  alt?: string
  sort_order?: number
}

export interface SelectableVariant {
  id: string
  is_active?: boolean
  is_default?: boolean
}

/** Select requested active option, otherwise the active default, otherwise first active. */
export function resolveSelectedVariant<T extends SelectableVariant>(
  variants: readonly T[],
  requestedId?: string | null,
): T | null {
  const active = variants.filter(variant => variant.is_active !== false)
  if (!active.length) return null
  return active.find(variant => variant.id === requestedId)
    || active.find(variant => variant.is_default)
    || active[0]
    || null
}

/**
 * Build a gallery for the currently selected option.
 * Variant assets are first, shared product photos follow, and duplicate URLs
 * are removed. The selected option's hero image is promoted to the first slot.
 */
export function buildProductGallery(
  variantMedia: readonly ProductMediaAsset[],
  productMedia: readonly ProductMediaAsset[],
  heroImage: string | null | undefined,
  productName: string,
): ProductMediaAsset[] {
  const ordered = (assets: readonly ProductMediaAsset[]) => [...assets].sort((a, b) => (a.sort_order ?? 0) - (b.sort_order ?? 0))
  const seen = new Set<string>()
  const combined = [...ordered(variantMedia), ...ordered(productMedia)].filter(asset => {
    if (!asset.url || seen.has(asset.url)) return false
    seen.add(asset.url)
    return true
  })

  if (heroImage) {
    const heroIndex = combined.findIndex(asset => asset.url === heroImage)
    if (heroIndex > 0) combined.unshift(...combined.splice(heroIndex, 1))
    else if (heroIndex === -1) combined.unshift({ type: 'image', url: heroImage, alt: productName, sort_order: -1 })
  }
  return combined
}

export function maximumOrderQuantity(stock: number | string | null | undefined): number {
  return Math.max(1, Math.min(Number(stock || 0), 20))
}

export function clampOrderQuantity(quantity: number, stock: number | string | null | undefined): number {
  return Math.min(Math.max(1, Math.floor(Number.isFinite(quantity) ? quantity : 1)), maximumOrderQuantity(stock))
}
