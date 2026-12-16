import { samples, type ProductDetail } from './catalog'

export type Suggestion = Pick<
  ProductDetail,
  | 'id'
  | 'slug'
  | 'name'
  | 'category'
  | 'price'
  | 'compare_at_price'
  | 'image_url'
  | 'rating_count'
  | 'rating_average'
  | 'stock_qty'
  | 'badge'
> & { has_variants?: boolean }

export type Recommendations = {
  related: Suggestion[]
  also_viewed: Suggestion[]
  fallback: boolean
}

// Demo-only example baskets of viewed items, using the numbered offline catalog IDs.
const visits = [
  [9, 10, 11, 31, 32, 6, 29, 8, 28, 3, 25, 26, 4, 12, 13, 14],
  [9, 10, 11, 31, 32, 6, 29, 30, 27, 28, 8, 4, 33],
  [9, 11, 10, 32, 31, 6],
  [9, 6, 31, 32, 4, 2],
  [9, 31, 6, 3, 8],
  [6, 29, 30, 3, 25, 26, 8, 27, 28, 12, 13, 14, 4, 31, 32, 33],
  [3, 25, 26, 4, 12, 13, 14, 2, 15, 16, 17, 7, 23, 24, 33],
  [2, 15, 16, 17, 7, 23, 24, 33, 1, 18, 19, 4, 12, 14, 13],
  [5, 20, 21, 22, 18, 19, 1, 2, 15, 16, 17, 4, 12, 13, 14, 33],
  [1, 18, 19, 5, 20, 21, 22, 7, 23, 24, 33, 31, 6, 9, 10, 11],
  [5, 20, 21, 22, 1, 18, 19],
]
export function exampleRows(product: Suggestion, recent: string[]): Recommendations {
  const others = samples.filter((p) => p.id !== product.id)
  const interests = [
    ...new Set([...recent.map((id) => samples.find((p) => p.id === id)?.category), product.category]),
  ]
  function rank(p: Suggestion) {
    const index = interests.indexOf(p.category)
    return index === -1 ? interests.length : index
  }
  const distance = (p: Suggestion) => Math.abs(Number(p.price) - Number(product.price))
  const related = [...others]
    .sort(
      (a, b) =>
        rank(a) - rank(b) ||
        Number(recent.includes(a.id)) - Number(recent.includes(b.id)) ||
        distance(a) - distance(b),
    )
    .slice(0, 14)
  const counts = new Map<string, number>()
  for (const visit of visits) {
    if (!visit.some((n) => 'demo-' + n === product.id)) continue
    for (const n of visit) {
      const id = 'demo-' + n
      counts.set(id, (counts.get(id) ?? 0) + 1)
    }
  }
  const also_viewed = others
    .filter((p) => counts.has(p.id))
    .sort(
      (a, b) =>
        counts.get(b.id)! - counts.get(a.id)! ||
        Number(related.includes(a)) - Number(related.includes(b)) ||
        distance(a) - distance(b),
    )
    .slice(0, 14)
  return { related, also_viewed, fallback: false }
}
