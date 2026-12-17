import { describe, expect, it } from 'vitest'
import en from '../../app/locales/en.json'
import ar from '../../app/locales/ar.json'
import {
  cardKey, createSilenceDetector, fitWithin, formatMoney, returnPath, rmsLevel, speakableText, speechLanguage,
} from '../../app/utils/assistantCore'

describe('assistant photo sizing', () => {
  it('shrinks the longest side to the limit and never enlarges', () => {
    expect(fitWithin(4000, 3000, 1024)).toEqual({ width: 1024, height: 768 })
    expect(fitWithin(900, 1800, 1024)).toEqual({ width: 512, height: 1024 })
    expect(fitWithin(300, 200, 1024)).toEqual({ width: 300, height: 200 })
  })
})

describe('assistant speech', () => {
  it('reads Arabic replies in Arabic and English replies in English, whatever the page language', () => {
    expect(speechLanguage('عندنا ماكينة اسبريسو', 'en')).toBe('ar-EG')
    expect(speechLanguage('We have an espresso machine', 'ar')).toBe('en-US')
    expect(speechLanguage('1200', 'ar')).toBe('ar-EG')
  })

  it('strips markdown, links and list markers before reading aloud', () => {
    expect(speakableText('**Forma** espresso\n- 1200 EGP\n- [see it](https://x.test/a) https://x.test/b'))
      .toBe('Forma espresso 1200 EGP see it')
  })
})

describe('voice call silence detection', () => {
  it('waits for speech, then ends after a pause', () => {
    const detector = createSilenceDetector({ threshold: 0.05, minSpeechMs: 200, silenceMs: 1000 })
    expect(detector.update(0.01, 0)).toBe('waiting')
    expect(detector.update(0.2, 100)).toBe('waiting')     // too short to count yet
    expect(detector.update(0.2, 350)).toBe('speaking')
    expect(detector.update(0.01, 500)).toBe('speaking')   // a short pause keeps the turn open
    expect(detector.update(0.2, 900)).toBe('speaking')
    expect(detector.update(0.01, 1000)).toBe('speaking')
    expect(detector.update(0.01, 2100)).toBe('done')
    expect(detector.heardSpeech).toBe(true)
  })

  it('gives up when nobody speaks, and caps very long turns', () => {
    const idle = createSilenceDetector({ idleMs: 5000 })
    expect(idle.update(0, 0)).toBe('waiting')
    expect(idle.update(0, 5000)).toBe('idle-timeout')
    expect(idle.heardSpeech).toBe(false)
    const long = createSilenceDetector({ threshold: 0.05, minSpeechMs: 0, maxMs: 3000 })
    long.update(0.3, 0)
    expect(long.update(0.3, 3000)).toBe('done')
  })

  it('measures loudness from analyser bytes', () => {
    expect(rmsLevel(new Uint8Array([128, 128, 128]))).toBe(0)
    expect(rmsLevel(new Uint8Array([255, 1]))).toBeCloseTo(0.99, 2)
    expect(rmsLevel([])).toBe(0)
  })
})

describe('assistant formatting and links', () => {
  it('formats money for each language', () => {
    expect(formatMoney('2050.00', 'en')).toBe('EGP 2,050')
    expect(formatMoney('1250.5', 'ar')).toContain('ج.م')
  })

  it('returns to the same page after signing in', () => {
    expect(returnPath('/ar/products/kettle?x=1')).toBe('/products/kettle?x=1')
    expect(returnPath('/en')).toBe('/')
    expect(returnPath('/account')).toBe('/account')
  })

  it('gives every card a stable key', () => {
    expect(cardKey({ type: 'product', slug: 'k', name: '', price: '1', compare_at_price: null, image_url: '', in_stock: true, badge: null })).toBe('p:k')
  })

  it('has every assistant text in both languages', () => {
    expect(Object.keys(ar.assistant).sort()).toEqual(Object.keys(en.assistant).sort())
    expect(Object.keys(ar.assistant.suggestions)).toEqual(['find', 'offers', 'track', 'add'])
    expect(en.assistant.placed).toContain('{order}')
  })
})
