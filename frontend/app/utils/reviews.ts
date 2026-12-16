import type { ProductDetail } from './catalog'
export type Rating = { rating_count?: number; rating_average?: number | null }
export type CustomerReview = {
  id: string
  rating: number
  comment: string
  variant_id: string | null
  variant_title: string | null
  created_at: string
}
export type ReviewPage = { items: CustomerReview[]; total: number }

// Examples belong only to offline demo records. Live store ratings always come from the API.
const examples: Record<string, Array<[number | null, number, string]>> = {
  'NH-COFFEE-10': [
    [0, 5, 'Fits on the narrow shelf next to my grinder.'],
    [1, 4, 'القهوة ممتازة، لكن خزان المياه صغير بعض الشيء.'],
  ],
  'NH-COFFEE-11': [
    [0, 5, 'I can steam milk for two cups without stopping.'],
    [2, 5, 'The controls are easy to read even early in the morning.'],
  ],
  'NH-MW-34': [[null, 4, 'My largest dinner plate spins freely inside.']],
  'NH-MICROWAVE-27': [[0, 5, 'Just the right size for my studio kitchen.']],
  'NH-MICROWAVE-28': [[1, 4, 'التسخين سريع، واحتجت لبعض الوقت لفهم البرامج.']],
  'NH-AF-6L': [[null, 5, 'The basket is easy to rinse after roasting vegetables.']],
  'NH-TWIN-29': [[0, 4, 'The two baskets are useful, though they take up a lot of counter space.']],
  'NH-TWIN-30': [[0, 5, 'I cook chicken and potatoes at different temperatures at the same time.']],
  'NH-BLENDER-31': [[1, 4, 'The glass jug feels sturdy but heavy when full.']],
  'NH-BLENDER-32': [[0, 5, 'بيكفي لتحضير العصير لكل العائلة مرة واحدة.']],
  'NH-FRIDGE-12': [[0, 4, 'I can fit wide dishes across the top shelf.']],
  'NH-FRIDGE-13': [[1, 5, 'The drawers keep fruit and greens separated.']],
  'NH-FRIDGE-14': [[0, 4, 'Plenty of room for the weekly shop. Check the door width before ordering.']],
  'NH-WASHER-15': [[0, 4, 'The short cycle is convenient for gym clothes.']],
  'NH-WASHER-16': [[1, 5, 'صوتها هادئ حتى أثناء العصر.']],
  'NH-WASHER-17': [[1, 5, 'A full set of bedding fits in one load.']],
  'NH-TV-55': [[null, 4, 'Football looks clear even from the side of the sofa.']],
  'NH-TV-20': [[0, 4, 'The picture is sharp in a smaller room.']],
  'NH-TV-21': [[1, 5, 'Good contrast for movies with the lights down.']],
  'NH-TV-22': [[1, 4, 'I like the picture. The stand needs a very wide table.']],
  'NH-AC-18': [[0, 4, 'Cools the living room evenly.']],
  'NH-AC-19': [[0, 5, 'التبريد سريع في الصالة الكبيرة.']],
  'NH-HEATER-23': [[0, 4, 'Compact enough for our small bathroom.']],
  'NH-HEATER-24': [[1, 5, 'Enough hot water for the whole family.']],
  'NH-WH-50': [[null, 4, 'The temperature control is easy to use.']],
  'NH-COOKER-25': [[0, 5, 'The grates lift off for cleaning.']],
  'NH-COOKER-26': [[1, 4, 'Room for two large pots side by side.']],
  'NH-VACUUM-33': [[null, 4, 'Easy to move between rooms, but a bit loud.']],
  'NH-COFFEE-9': [
    [
      1,
      5,
      'The sage finish matches my shelves. I can grind the beans and make a flat white before leaving for work.',
    ],
    [0, 4, 'The orange looks great in daylight. I needed a little practice to get the milk texture right.'],
    [2, 5, 'اللون الكريمي جميل جدًا، وتنظيف صينية التقطير سهل.'],
    [0, 5, 'The steam wand has enough room for my larger milk jug.'],
    [1, 4, 'Easy to adjust the grind. Leave some space above it to refill the beans.'],
  ],
  'NH-AC-18K': [
    [null, 4, 'The bedroom stays cool overnight. The timer is easy to set.'],
    [null, 5, 'التبريد سريع وصوت المروحة هادي.'],
  ],
  'NH-CK-5B': [
    [0, 5, 'Plenty of space for two large pots side by side.'],
    [1, 4, 'The oven heats evenly. The pan supports take a little effort to clean.'],
  ],
  'NH-WM-8KG': [[null, 5, 'The quick cycle works well for small loads.']],
  'NH-FR-420': [[null, 4, 'I like the deep drawers and the adjustable shelves.']],
}
export function demoReviews(p: ProductDetail): CustomerReview[] {
  if (!p.id.startsWith('demo-')) return []
  return (examples[p.sku] || []).map(([index, rating, comment], i) => {
    const v = index === null ? undefined : p.variants?.[index]
    return {
      id: 'example-' + i,
      rating,
      comment,
      variant_id: v?.id ?? null,
      variant_title: v?.title ?? null,
      created_at: new Date(Date.UTC(2026, 10, 27 - 3 * i)).toISOString(),
    }
  })
}
export function score(items: CustomerReview[]): Rating {
  return {
    rating_count: items.length,
    rating_average: items.length ? items.reduce((n, r) => n + r.rating, 0) / items.length : null,
  }
}
