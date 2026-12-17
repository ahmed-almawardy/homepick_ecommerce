/** Pure helpers for the AI assistant widget (no DOM, so they are unit-tested). */

export type AssistantCard =
  | { type: 'product'; slug: string; name: string; price: string; compare_at_price: string | null; image_url: string; in_stock: boolean; badge: string | null }
  | { type: 'offer'; id: string; title: string; subtitle: string; title_ar: string | null; subtitle_ar: string | null; image_url: string; link_url: string; badge: string | null }
  | { type: 'order'; order_number: string; status: string; status_text: string; payment_status: string; total: string; currency: string; can_add_products: boolean; items: { name: string; variant: string | null; quantity: number }[]; additions: { reference: string; amount: string; status: string }[] }

export interface AssistantLine { product_name: string; variant_title: string | null; quantity: number; unit_price: string; line_total: string }

export interface AssistantAction {
  id: string
  kind: 'new_order' | 'add_to_order'
  currency: string
  lines: AssistantLine[]
  total: string
  pay_now: string
  subtotal?: string
  shipping_fee?: string
  shipping?: { name: string; phone: string; address: string; city: string }
  order_number?: string
  mode?: 'paid' | 'unpaid'
  added?: string
  previous_total?: string
}

const ARABIC = /[\u0600-\u06FF]/

/** Scale (width, height) to fit within `max` on the longest side, never enlarging. */
export function fitWithin(width: number, height: number, max = 1024): { width: number; height: number } {
  const scale = Math.min(1, max / Math.max(width, height, 1))
  return { width: Math.max(1, Math.round(width * scale)), height: Math.max(1, Math.round(height * scale)) }
}

/** Language for reading a reply aloud: follow the reply's script, falling back to the page language. */
export function speechLanguage(text: string, locale: string): string {
  if (ARABIC.test(text)) return 'ar-EG'
  if (/[A-Za-z]/.test(text)) return 'en-US'
  return locale === 'ar' ? 'ar-EG' : 'en-US'
}

/** Text that sounds right when read aloud: no markdown, links or list markers. */
export function speakableText(text: string): string {
  return text
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
    .replace(/https?:\/\/\S+/g, '')
    .replace(/[*_`#>]+/g, '')
    .replace(/^\s*[-•]\s+/gm, '')
    .replace(/\s+/g, ' ')
    .trim()
}

export function formatMoney(amount: string | number, locale: string, currency = 'EGP'): string {
  const value = Number(amount)
  const number = Number.isFinite(value)
    ? value.toLocaleString(locale === 'ar' ? 'ar-EG' : 'en-EG', { minimumFractionDigits: 0, maximumFractionDigits: 2 })
    : String(amount)
  return locale === 'ar' ? `${number} ج.م` : `${currency} ${number}`
}

/** Root-mean-square level (0..1) of time-domain samples centred on 128 (AnalyserNode byte data). */
export function rmsLevel(samples: ArrayLike<number>): number {
  if (!samples.length) return 0
  let sum = 0
  for (let i = 0; i < samples.length; i++) {
    const v = (samples[i]! - 128) / 128
    sum += v * v
  }
  return Math.sqrt(sum / samples.length)
}

export type SilenceState = 'waiting' | 'speaking' | 'done' | 'idle-timeout'

/**
 * Decides when someone has finished speaking during a voice call:
 * "speaking" once the level stays above `threshold` for `minSpeechMs`, then "done" after
 * `silenceMs` of quiet (or `maxMs` in total). "idle-timeout" if nobody speaks for `idleMs`.
 */
export function createSilenceDetector(options: { threshold?: number; minSpeechMs?: number; silenceMs?: number; maxMs?: number; idleMs?: number } = {}) {
  const { threshold = 0.035, minSpeechMs = 250, silenceMs = 1200, maxMs = 20000, idleMs = 12000 } = options
  let start = -1
  let loudSince = -1
  let quietSince = -1
  let speaking = false
  return {
    update(level: number, now: number): SilenceState {
      if (start < 0) start = now
      const loud = level >= threshold
      if (!speaking) {
        if (loud) {
          if (loudSince < 0) loudSince = now
          if (now - loudSince >= minSpeechMs) speaking = true
        } else {
          loudSince = -1
          if (now - start >= idleMs) return 'idle-timeout'
        }
        return speaking ? 'speaking' : 'waiting'
      }
      if (now - start >= maxMs) return 'done'
      if (loud) {
        quietSince = -1
        return 'speaking'
      }
      if (quietSince < 0) quietSince = now
      return now - quietSince >= silenceMs ? 'done' : 'speaking'
    },
    get heardSpeech() {
      return speaking
    },
  }
}

/** Path to come back to after signing in (without the /en or /ar prefix). */
export function returnPath(fullPath: string): string {
  return fullPath.replace(/^\/(en|ar)(?=\/|$|\?)/, '') || '/'
}

export function cardKey(card: AssistantCard): string {
  if (card.type === 'product') return `p:${card.slug}`
  if (card.type === 'offer') return `f:${card.id}`
  return `o:${card.order_number}`
}
